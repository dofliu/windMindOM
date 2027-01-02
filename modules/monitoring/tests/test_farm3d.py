"""3D 入口的後端（WMOM-20261229-01，``server/routers/farm3d.py``）。

鎖住：

1. 畫面上的狀態只由 PLC 看得到的東西決定：同一組碼、同一個停機原因，不管背後是故障還是干擾都一樣；每個角色
   拿到的都一樣，而且不帶故障情境、內部停機原因、讀值的 ``status``。
2. 沒有即時的風場時（沒選來源、正在產生情境、只調閱情境）不給機組資料。
3. 頁面檔案：只給 ``page.json`` 列出來的；強制登入時要用登入的 token 換的通行證；掛了前端也不會被蓋掉。
4. 場址和風場對不對得上。
"""

from __future__ import annotations

import json
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterator, List

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from modules.auth.accounts import AccountError, AccountUnavailable  # noqa: E402
from modules.auth.tokens import create_access_token  # noqa: E402
from server.data_broker import DataBroker  # noqa: E402
from server.farm3d_page import MANIFEST_NAME, PAGE_FORMAT, manifest  # noqa: E402
from server.farm_layout import SAME_PLACE_M, parse_layout, same_layout  # noqa: E402
from server.farm_registry import FarmRegistry  # noqa: E402
from server.routers import farm3d as ep  # noqa: E402
from simulator.engine import WindFarmSimulator  # noqa: E402

T0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
SITE = [{"lat": 20.0, "lon": 125.0}, {"lat": 20.005, "lon": 125.001}]
ROLES = ("employee", "leader", "treasury", "supervisor", "admin")


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("FARM3D_DIR", str(tmp_path / "farm3d_page"))
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    ep._passes.clear()
    yield
    ep._passes.clear()


@pytest.fixture
def broker(tmp_path: Path) -> DataBroker:
    b = DataBroker(farm_registry=FarmRegistry(data_dir=tmp_path))
    b.simulator = WindFarmSimulator(turbine_count=2)
    b._source_active = True
    b._source_kind = "simulation"
    b.simulator._running = True   # 視同即時模擬在跑（測試自己推）
    return b


@pytest.fixture
def client(broker: DataBroker, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(ep, "get_broker", lambda: broker)
    app = FastAPI()
    app.include_router(ep.router)
    return TestClient(app)


def _step(broker: DataBroker, seconds: int = 1) -> None:
    sim = broker.simulator
    assert sim is not None
    for i in range(seconds):
        moment = T0 + timedelta(seconds=i)
        for output in sim._run_one_step(moment, 1.0):
            sim.latest_data[output["turbine_id"]] = output
        sim._sim_clock = moment


def _auth(role: str) -> Dict[str, str]:
    return {"Authorization": "Bearer " + create_access_token(subject=f"u-{role}", role=role, name=role)}


def _write_page(folder: Path, positions: object = None, page_format: int = PAGE_FORMAT) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lib").mkdir(exist_ok=True)
    files = {"index.html": "<html>3d</html>", "site.txt": "pack", "lib/three.min.js": "three"}
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    (folder / "secret.txt").write_text("not listed", encoding="utf-8")
    info = manifest("site.txt", SITE if positions is None else positions,  # type: ignore[arg-type]
                    {name: f"hash-{name}" for name in files}, "2026-12-29T00:00:00+00:00", "x", [])
    info["format"] = page_format
    (folder / MANIFEST_NAME).write_text(json.dumps(info), encoding="utf-8")


# ── 1. 狀態 ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("tur_state, service, reason, trips, alarms, shown", [
    (6, False, None, [], [], "run"),
    (6, False, None, [], [262], "alarm"),
    (6, True, None, [], [], "service"),                  # 維修模式優先
    (1, True, "plc_trip", [439], [39], "service"),
    (9, False, "plc_trip", [439, 21], [], "trip"),
    (1, False, None, [439], [], "trip"),                 # 原因是模擬器內部的（不給），鎖存的碼還在
    (1, False, None, [], [39], "trip"),                  # 自動重啟被封鎖，等人處理
    (1, False, "plc_trip", [], [], "trip"),              # 鎖存已自動解除，還沒重啟
    (7, False, "overspeed", [320], [], "trip"),
    (9, False, "grid", [481, 21], [], "grid"),
    (1, False, None, [489], [], "grid"),
    (1, False, "grid", [21], [], "grid"),
    (1, False, None, [21], [], "trip"),
    (9, False, "grid", [481, 439], [], "trip"),          # 電網異常時機組自己也跳了
    (1, False, "high_wind", [], [], "storm"),
    (9, False, "operator", [], [], "operator"),
    (1, False, "low_wind", [], [], "wait"),
    (1, False, None, [], [], "wait"),
    (2, False, "plc_trip", [], [], "wait"),              # 已經在待機、起動：上一次停機的原因不算
    (5, False, "grid", [], [], "wait"),
])
def test_scene_state(tur_state: int, service: bool, reason: str, trips: List[int], alarms: List[int],
                     shown: str) -> None:
    assert ep.scene_state(tur_state, service, reason, trips, alarms) == shown


def test_live_describes_every_turbine(client: TestClient, broker: DataBroker) -> None:
    _step(broker, 5)
    body = client.get("/api/farm3d/live").json()
    assert body["live"] is True and body["source"] == "simulation"
    assert body["time"] == "2026-01-01T00:00:04.000000+00:00"
    assert body["local_time"] == "2026-01-01T08:00:04", "風場當地時刻（預設 Asia/Taipei），沒有時區"
    assert [t["turbine_id"] for t in body["turbines"]] == ["WT001", "WT002"]
    readings = broker.get_all_turbines()
    for shown, reading in zip(body["turbines"], readings):
        assert shown["wind_m_s"] == reading.windSpeed and shown["rotor_rpm"] == reading.rotorSpeed
        assert shown["heading_deg"] == pytest.approx((reading.windDirection - reading.yawError) % 360, abs=0.01)
        assert shown["codes"] == []


def test_heading_follows_the_nacelle(client: TestClient, broker: DataBroker) -> None:
    """風向 − 風向標的夾角＝機艙真正的方向（讀值沒有直接給機艙方向）。"""
    _step(broker, 20)
    sim = broker.simulator
    assert sim is not None
    for shown in client.get("/api/farm3d/live").json()["turbines"]:
        nacelle = sim.turbines[shown["turbine_id"]].yaw.yaw_angle % 360
        apart = abs((shown["heading_deg"] - nacelle + 180) % 360 - 180)
        assert apart < 12, "風向標有雜訊、5 秒平均，差幾度正常"


def test_the_latched_codes_reach_the_picture_without_the_reason(client: TestClient, broker: DataBroker) -> None:
    """故障與干擾送出同一個碼時，畫面資料一字不差；內部的停機原因不出現。"""
    _step(broker, 2)
    sim = broker.simulator
    assert sim is not None
    answers = []
    for cause in ("maintenance_lock", "fault:bearing_overheat", None):
        model = sim.turbines["WT001"]
        model.plc.active_lists.apply("trip", 262, "T1")
        model._shutdown_cause = cause
        sim.latest_data["WT001"]["scada"]["WTUR_TurSt"] = 1
        response = client.get("/api/farm3d/live")
        for word in ("maintenance_lock", "bearing_overheat", "\"status\"", "cause"):
            assert word not in response.text
        answers.append(response.json()["turbines"][0])
    assert answers[0] == answers[1] == answers[2]
    assert answers[0]["state"] == "trip"
    assert [(c["code"], c["level"]) for c in answers[0]["codes"]] == [(262, "T1")]
    assert answers[0]["codes"][0]["text"]


def _shown_after(client: TestClient, broker: DataBroker, wind: float, seconds: int, start: int) -> str:
    """固定風速跑一段，回 WT001 在畫面上的狀態。"""
    sim = broker.simulator
    assert sim is not None
    sim.wind_model.set_override(wind_speed=wind)
    for i in range(seconds):
        moment = T0 + timedelta(seconds=start + i)
        for output in sim._run_one_step(moment, 1.0):
            sim.latest_data[output["turbine_id"]] = output
        sim._sim_clock = moment
    return str(client.get("/api/farm3d/live").json()["turbines"][0]["state"])


def test_a_storm_stop_does_not_outlive_the_storm(client: TestClient, broker: DataBroker) -> None:
    """強風過後接著沒有風：機組還停著，但已經是在等風，不是強風停機。"""
    assert _shown_after(client, broker, 32.0, 900, 0) == "storm"
    assert _shown_after(client, broker, 1.0, 1200, 900) == "wait"


@pytest.mark.parametrize("cause, trips, held, shown", [
    ("plc:240", [], False, "wait"),          # 跳機的鎖存解除了，只是沒有風
    ("plc:240", [240], False, "trip"),
    ("grid_trip", [], False, "wait"),        # 電網恢復了
    ("grid_trip", [], True, "grid"),
    ("operator", [], False, "wait"),         # 操作員已經放行
    ("operator", [], True, "operator"),
    ("cut_out", [], True, "storm"),
])
def test_why_a_turbine_stands_still(client: TestClient, broker: DataBroker, monkeypatch: pytest.MonkeyPatch,
                                    cause: str, trips: List[int], held: bool, shown: str) -> None:
    """停好的機組：停機原因要現在還成立才算。"""
    _step(broker, 2)
    sim = broker.simulator
    assert sim is not None
    model = sim.turbines["WT001"]
    model.tur_state, model._shutdown_cause = 1, cause
    sim.latest_data["WT001"]["scada"]["WTUR_TurSt"] = 1
    for code in trips:
        model.plc.active_lists.apply("trip", code, "T2")
    model.operator_stop = held and cause == "operator"
    model._storm_stop = held and cause == "cut_out"
    monkeypatch.setattr(type(model.relays), "grid_abnormal", property(lambda self: held and cause == "grid_trip"))
    assert client.get("/api/farm3d/live").json()["turbines"][0]["state"] == shown


def test_a_farm_switch_in_the_middle_of_a_read_shows_nothing(client: TestClient, broker: DataBroker,
                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    """讀到一半換了風場：不能把舊風場的讀值標成新風場的。"""
    _step(broker, 2)
    real = broker.get_all_turbines

    def switching() -> object:
        readings = real()
        broker._active_farm_id = "other"
        return readings

    monkeypatch.setattr(broker, "get_all_turbines", switching)
    body = client.get("/api/farm3d/live").json()
    assert body["live"] is False and body["turbines"] == []


def test_every_role_sees_the_same_picture(client: TestClient, broker: DataBroker,
                                          monkeypatch: pytest.MonkeyPatch) -> None:
    _step(broker, 2)
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert client.get("/api/farm3d/live").status_code == 401
    assert client.get("/api/farm3d/status").status_code == 401
    bodies = [client.get("/api/farm3d/live", headers=_auth(role)).json() for role in ROLES]
    assert all(body == bodies[0] for body in bodies) and bodies[0]["live"] is True
    assert set(bodies[0]["turbines"][0]) == {
        "turbine_id", "state", "wind_m_s", "wind_from_deg", "power_mw", "rotor_rpm", "pitch_deg", "heading_deg",
        "codes"}, "加欄位之前先想它帶不帶答案"


def test_nothing_is_shown_when_there_is_no_live_farm(client: TestClient, broker: DataBroker) -> None:
    _step(broker, 2)
    sim = broker.simulator
    assert sim is not None

    def shown() -> bool:
        body = client.get("/api/farm3d/live").json()
        assert body["live"] is bool(body["turbines"])
        return bool(body["live"])

    assert shown()
    sim._bulk_running = True          # 正在產生情境
    assert not shown()
    sim._bulk_running = False
    for kind in ("scenario", "view", "live", None):
        broker._source_kind = kind
        assert not shown(), kind


# ── 2. 頁面檔案 ───────────────────────────────────────────────────────────────


def test_no_page_yet(client: TestClient) -> None:
    assert client.get("/api/farm3d/status").json() == {
        "imported": False, "outdated": False, "imported_at": None, "site_pack": None, "turbine_count": 0,
        "positions": [], "positions_m": [], "same_place_m": SAME_PLACE_M, "farm_matches": False}
    assert client.get("/farm3d/index.html").status_code == 404


def test_only_listed_files_are_served(client: TestClient, tmp_path: Path) -> None:
    folder = tmp_path / "farm3d_page"
    _write_page(folder)
    (tmp_path / "outside.txt").write_text("x")
    page = client.get("/farm3d/index.html")
    assert page.status_code == 200 and page.text == "<html>3d</html>"
    assert page.headers["content-type"].startswith("text/html")
    policy = page.headers["content-security-policy"]
    assert "http" not in policy and "frame-ancestors 'self'" in policy, "頁面連不到外網、別的網站嵌不進去"
    assert client.get("/farm3d/lib/three.min.js").headers["content-type"].startswith("text/javascript")
    for name in ("secret.txt", "page.json", "../outside.txt", "%2e%2e/outside.txt", "lib", ""):
        assert client.get(f"/farm3d/{name}").status_code == 404, name


def test_unchanged_files_are_not_sent_again(client: TestClient, tmp_path: Path) -> None:
    _write_page(tmp_path / "farm3d_page")
    first = client.get("/farm3d/index.html")
    again = client.get("/farm3d/index.html", headers={"If-None-Match": first.headers["etag"]})
    assert again.status_code == 304 and again.content == b""
    assert "no-cache" in first.headers["cache-control"], "重新匯入之後，重新整理就是新的"


def test_the_page_needs_a_pass_when_login_is_enforced(client: TestClient, tmp_path: Path,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    _write_page(tmp_path / "farm3d_page")
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert client.get("/farm3d/index.html").status_code == 401
    assert client.post("/farm3d/pass").status_code == 401
    assert client.get("/farm3d/index.html", cookies={ep.PASS_COOKIE: "guess"}).status_code == 401
    client.cookies.clear()
    given = client.post("/farm3d/pass", headers=_auth("employee"))
    assert given.status_code == 204
    cookie = given.headers["set-cookie"].lower()
    for part in ("httponly", "samesite=strict", "path=/farm3d", f"max-age={ep.PASS_TTL_S}"):
        assert part in cookie
    assert "bearer" not in cookie and "secure" not in cookie   # 內部網路多半是 http；https 時才加
    assert client.get("/farm3d/index.html").status_code == 200
    for token, (_, login) in list(ep._passes.items()):
        ep._passes[token] = (0.0, login)                       # 過期
    assert client.get("/farm3d/index.html").status_code == 401


def test_a_pass_ends_with_the_login(client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """帳號停用、重設密碼或登入到期之後，還沒到期的通行證也不能用；帳號資料庫讀不到是 503。"""
    _write_page(tmp_path / "farm3d_page")
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert client.post("/farm3d/pass", headers=_auth("employee")).status_code == 204
    assert client.get("/farm3d/index.html").status_code == 200

    def refuse(error: Exception) -> None:
        def check(payload: object) -> None:
            raise error
        monkeypatch.setattr(ep, "check_token_payload", check)

    refuse(AccountError("帳號已停用"))
    assert client.get("/farm3d/index.html").status_code == 401
    refuse(AccountUnavailable("讀不到"))
    assert client.get("/farm3d/index.html").status_code == 503
    monkeypatch.setattr(ep, "check_token_payload", lambda payload: None)
    assert client.get("/farm3d/index.html").status_code == 200
    expired = create_access_token(subject="u", role="employee", name="n", now=1.0)
    ep._passes[client.cookies[ep.PASS_COOKIE]] = (float("inf"), expired)
    assert client.get("/farm3d/index.html").status_code == 401


def test_passes_do_not_pile_up() -> None:
    first = ep._issue_pass()
    for _ in range(ep._MAX_PASSES + 5):
        last = ep._issue_pass()
    assert len(ep._passes) <= ep._MAX_PASSES
    assert ep._pass_is_valid(last) and not ep._pass_is_valid(first)


def test_an_open_server_needs_no_pass(client: TestClient, tmp_path: Path) -> None:
    _write_page(tmp_path / "farm3d_page")
    response = client.post("/farm3d/pass")
    assert response.status_code == 204 and "set-cookie" not in response.headers
    assert client.get("/farm3d/index.html").status_code == 200


def test_the_frontend_mount_does_not_hide_the_page(client: TestClient, tmp_path: Path) -> None:
    """前端掛在 ``/`` 時（長期運轉的部署）3D 頁的路由照樣先接到。"""
    from server.app import mount_frontend

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>app</html>")
    _write_page(tmp_path / "farm3d_page")
    assert mount_frontend(client.app, str(dist))  # type: ignore[arg-type]
    assert client.get("/").text == "<html>app</html>"
    assert client.get("/farm3d/index.html").text == "<html>3d</html>"
    assert client.get("/farm3d/nothing.html").status_code == 404


@pytest.mark.parametrize("damage", ["manifest", "file", "page"])
def test_a_damaged_import_counts_as_no_page(client: TestClient, tmp_path: Path, damage: str) -> None:
    folder = tmp_path / "farm3d_page"
    _write_page(folder)
    if damage == "manifest":
        (folder / MANIFEST_NAME).write_text("{")
    elif damage == "file":
        (folder / "site.txt").unlink()
    else:
        (folder / MANIFEST_NAME).write_text(json.dumps({"format": 1}))
    assert client.get("/api/farm3d/status").json()["imported"] is False


# ── 3. 場址 ───────────────────────────────────────────────────────────────────


def test_status_compares_the_site_with_the_farm(client: TestClient, broker: DataBroker, tmp_path: Path) -> None:
    _write_page(tmp_path / "farm3d_page", page_format=PAGE_FORMAT - 1)
    body = client.get("/api/farm3d/status").json()
    assert body["imported"] and body["outdated"] and body["positions"] == SITE and body["turbine_count"] == 2
    assert body["site_pack"] == "site.txt"
    assert body["farm_matches"] is False, "預設風場沒有座標"
    layout = parse_layout({"positions": SITE})
    assert layout is not None
    assert body["positions_m"] == [[round(p.x, 1), round(p.y, 1)] for p in layout.positions], "研究台用公尺座標比對"
    assert body["same_place_m"] == SAME_PLACE_M
    broker.farm_registry.create_farm(farm_id="site", name="site", turbine_count=2, layout=layout.stored)
    broker.farm_registry.set_active_farm("site")
    broker._active_farm_id = "site"
    assert client.get("/api/farm3d/status").json()["farm_matches"] is True
    assert client.get("/api/farm3d/live").json()["farm_matches"] is True, "切換風場時，和讀值一起才對得上"


def test_same_layout() -> None:
    site = parse_layout({"positions": SITE})
    metres = parse_layout({"positions": [{"x_m": 500_000, "y_m": 0}, {"x_m": 500_104.6, "y_m": 553.6}]})
    swapped = parse_layout({"positions": SITE[::-1]})
    assert same_layout(site, site) and same_layout(site, metres), "公尺座標的原點在哪裡都一樣"
    assert not same_layout(site, swapped), "機組的順序不同就不是同一台"
    assert not same_layout(site, None) and not same_layout(None, None)
    assert not same_layout(site, parse_layout({"positions": SITE + [{"lat": 20.01, "lon": 125.0}]}))
