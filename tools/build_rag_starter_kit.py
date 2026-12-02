"""產生 RAG 學生專題 starter kit 的範例資料包（WMOM-20261021-09，EPIC-DS Phase 3d）。

每個範例是一個固定的批次情境：固定起點（UTC）、固定風況、固定故障排程，從全新的模擬器生成。
生成走與 ``POST /api/config/simulation/generate-bulk`` 相同的路徑（事件、標準答案都一樣），每個範例各用
一個新的暫存 DB（情境 session id 固定、與建置順序無關），不碰伺服器的 DB。

可重產：同一份程式碼、同版 numpy / pyarrow 重跑，資料檔逐位元相同（manifest 的 ``exported_at`` 與答案的
``generated_at`` 除外；Parquet 檔尾記有 pyarrow 版本，換版本只會差在那裡）。模擬器讀「現在時間」而且會影響
輸出的地方只有 ``simulator.engine``（批次起點），在 ``_sim_clock`` 釘住；風況模型只用模擬時間、不必釘
（WMOM-20261126-03）；``fault_engine`` 的 ``started_at`` 與 ``grid_model`` 的 profile 起點目前不影響輸出
（測試會擋；``grid_model`` 見 WMOM-20261126-04）。

輸出（預設 ``examples/rag_starter_kit/``）：

```
packs/{pack_id}/                    盲測版資料包（同 GET /api/scenarios/{id}/pack）
answers/{pack_id}.ground_truth.json 標準答案（資料包之外；學生跑完自己的助手再拿來評分）
```

用法：
  python tools/build_rag_starter_kit.py              # 重建全部範例
  python tools/build_rag_starter_kit.py --probe      # 只生成、列出事件與答案摘要（挑情境用）
  python tools/build_rag_starter_kit.py --only z72-starter-02
"""

from __future__ import annotations

import argparse
import asyncio
import shutil
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
MONITORING_ROOT = REPO_ROOT / "modules" / "monitoring"
for _path in (REPO_ROOT, MONITORING_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import simulator.engine as engine_mod  # noqa: E402
from server.data_broker import DataBroker  # noqa: E402
from server.routers import config as config_ep  # noqa: E402
from server.scenario_pack import export_ground_truth, export_scenario_pack  # noqa: E402
from server.storage import Storage  # noqa: E402
from simulator.engine import WindFarmSimulator  # noqa: E402

DEFAULT_OUT = REPO_ROOT / "examples" / "rag_starter_kit"
VOCABULARY_SOURCE = REPO_ROOT / "shared" / "data" / "rag_assistant_vocabulary.json"
# 手冊 QA 答案檔（事件題目第 1 層的答案）：kit 帶一份副本給學生自我檢查（DEC-20261202-03）
MANUAL_QA_SOURCE = REPO_ROOT / "shared" / "data" / "z72_manual_qa.json"


@dataclass(frozen=True)
class StarterPack:
    """一個範例資料包的情境設定。

    Attributes:
        pack_id: 資料包 ID。
        title: 簡述（只寫進答案的 ``scenario_name``，不進資料包）。
        start: 模擬起點（UTC）。
        turbines: 機組數（WT001 起）。
        hours: 情境長度。
        wind_profile: 風況 profile（``wind_model.set_profile``）。
        faults: 故障排程（``generate-bulk`` 的 ``fault_schedule``）。
        farm_events: 風場事件排程（``generate-bulk`` 的 ``farm_events``，WMOM-20261021-08-b）。
    """

    pack_id: str
    title: str
    start: datetime
    turbines: int
    hours: float
    wind_profile: str
    faults: Sequence[Dict[str, object]] = field(default_factory=tuple)
    farm_events: Sequence[Dict[str, object]] = field(default_factory=tuple)


STARTER_PACKS: List[StarterPack] = [
    StarterPack(
        pack_id="z72-starter-01",
        title="入門：一台機組主軸承磨耗，額定風速",
        start=datetime(2026, 3, 2, 1, 0, tzinfo=timezone.utc),
        turbines=3, hours=4.0, wind_profile="rated",
        faults=(
            {"scenario_id": "bearing_wear", "turbine_id": "WT002", "offset_seconds": 1200, "severity_rate": 0.0004},
        ),
    ),
    StarterPack(
        pack_id="z72-starter-02",
        title="中等：偏航煞車液壓洩漏 + 變頻器冷卻故障（手冊只寫 See [ABB]），強風",
        start=datetime(2026, 3, 9, 4, 0, tzinfo=timezone.utc),
        turbines=4, hours=6.0, wind_profile="strong",
        faults=(
            {"scenario_id": "hydraulic_leak", "turbine_id": "WT001", "offset_seconds": 1800, "severity_rate": 0.001},
            {"scenario_id": "converter_cooling_fault", "turbine_id": "WT004", "offset_seconds": 3600,
             "severity_rate": 0.001},
        ),
    ),
    StarterPack(
        pack_id="z72-starter-03",
        title="干擾：風向標漂移（感測器故障）+ 葉片角不平衡，陣風、健康機組也有事件",
        start=datetime(2026, 3, 16, 7, 0, tzinfo=timezone.utc),
        turbines=5, hours=6.0, wind_profile="gusty",
        faults=(
            {"scenario_id": "yaw_sensor_drift", "turbine_id": "WT003", "offset_seconds": 900, "severity_rate": 0.001},
            {"scenario_id": "pitch_imbalance", "turbine_id": "WT005", "offset_seconds": 5400, "severity_rate": 0.001},
        ),
    ),
    StarterPack(
        pack_id="z72-starter-04",
        title="感測器故障 vs 真故障：主軸承磨耗與主軸承溫度量測回路劣化同時發生（同樣的 262 / 240），另一台偏航壓力感測器斷線",
        start=datetime(2026, 3, 23, 2, 0, tzinfo=timezone.utc),
        turbines=4, hours=5.0, wind_profile="rated",
        faults=(
            {"scenario_id": "bearing_wear", "turbine_id": "WT001", "offset_seconds": 1200, "severity_rate": 0.0004},
            {"scenario_id": "main_bearing_temp_sensor_drift", "turbine_id": "WT003", "offset_seconds": 1500,
             "severity_rate": 0.0004},
            {"scenario_id": "yaw_brake_pressure_sensor_fault", "turbine_id": "WT004", "offset_seconds": 7200,
             "severity_rate": 0.001},
        ),
    ),
    StarterPack(
        pack_id="z72-starter-05",
        title="健康負樣本：沒有故障——電網電壓驟降、電網頻率越界、風向快速變化（偏航逾時）、一台主軸承 Pt100 接點鬆動",
        start=datetime(2026, 7, 20, 3, 0, tzinfo=timezone.utc),
        turbines=4, hours=6.0, wind_profile="rated",
        faults=(
            {"scenario_id": "main_bearing_temp_loose_contact", "turbine_id": "WT003", "offset_seconds": 1800,
             "severity_rate": 0.001},
        ),
        farm_events=(
            {"kind": "grid_voltage_dip", "offset_seconds": 3600, "duration_s": 20, "magnitude": 0.70},
            {"kind": "grid_frequency_excursion", "offset_seconds": 9000, "duration_s": 40, "magnitude": -1.8},
            {"kind": "rapid_wind_direction_change", "offset_seconds": 14400, "duration_s": 1500, "magnitude": 60.0},
        ),
    ),
    StarterPack(
        pack_id="z72-starter-06",
        title="故障庫擴充：變槳驅動過載、冷卻水泵磨耗、冷卻水導電度、轉速 / 風速計 / 風向標感測器故障、沒有警報的偏航失準",
        start=datetime(2026, 4, 6, 5, 0, tzinfo=timezone.utc),
        turbines=8, hours=5.0, wind_profile="rated",
        faults=(
            {"scenario_id": "yaw_misalignment", "turbine_id": "WT007", "offset_seconds": 900, "severity_rate": 0.0002},
            {"scenario_id": "pitch_motor_fault", "turbine_id": "WT001", "offset_seconds": 1200, "severity_rate": 0.0002},
            {"scenario_id": "converter_cooling_pump_wear", "turbine_id": "WT002", "offset_seconds": 1800,
             "severity_rate": 0.0002},
            {"scenario_id": "cooling_water_deionizer_exhausted", "turbine_id": "WT003", "offset_seconds": 2400,
             "severity_rate": 0.0002},
            {"scenario_id": "rotor_speed_sensor_fault", "turbine_id": "WT004", "offset_seconds": 3600,
             "severity_rate": 0.0002},
            {"scenario_id": "anemometer_fault", "turbine_id": "WT005", "offset_seconds": 4800, "severity_rate": 0.0002},
            {"scenario_id": "wind_vane1_stuck", "turbine_id": "WT006", "offset_seconds": 6000, "severity_rate": 0.0002},
        ),
    ),
    # 多重故障＋早期徵兆（WMOM-20261021-08-d）：max_severity 壓在警報門檻之下（額定風速：主軸承 262 約 0.88、
    # 定子 264 / 265 約 0.91、導電度 423 約 0.45、Pt100 漂移 262 約 0.69），情境結束前不會出警報；
    # 同一台機組的兩個故障預期碼不重疊（tests 擋）
    StarterPack(
        pack_id="z72-starter-07",
        title="多重故障與早期徵兆：三台各有兩個問題（一個會出警報、一個停在門檻下或沒有警報）、兩台只有早期徵兆、一台健康",
        start=datetime(2026, 4, 20, 2, 0, tzinfo=timezone.utc),
        turbines=6, hours=6.0, wind_profile="rated",
        faults=(
            {"scenario_id": "bearing_wear", "turbine_id": "WT001", "offset_seconds": 600, "severity_rate": 0.0002,
             "max_severity": 0.5},
            {"scenario_id": "converter_cooling_pump_wear", "turbine_id": "WT001", "offset_seconds": 5400,
             "severity_rate": 0.0002},
            {"scenario_id": "yaw_misalignment", "turbine_id": "WT002", "offset_seconds": 1200, "severity_rate": 0.0002},
            {"scenario_id": "hydraulic_leak", "turbine_id": "WT002", "offset_seconds": 7200, "severity_rate": 0.0002},
            {"scenario_id": "stator_winding_degradation", "turbine_id": "WT003", "offset_seconds": 1800,
             "severity_rate": 0.0002, "max_severity": 0.6},
            {"scenario_id": "pitch_motor_fault", "turbine_id": "WT004", "offset_seconds": 2400, "severity_rate": 0.0002},
            {"scenario_id": "cooling_water_deionizer_exhausted", "turbine_id": "WT004", "offset_seconds": 3000,
             "severity_rate": 0.0002, "max_severity": 0.3},
            {"scenario_id": "main_bearing_temp_sensor_drift", "turbine_id": "WT005", "offset_seconds": 3600,
             "severity_rate": 0.0002, "max_severity": 0.5},
        ),
    ),
]


def check_pack(pack: StarterPack) -> None:
    """同一台機組的故障預期碼不可重疊（WMOM-20261021-08-d）：標準答案把共用碼歸給每個 case，範例要避免歧義。

    Raises:
        ValueError: 同機組兩個故障有共用的預期事件碼。
    """
    from simulator.physics.fault_engine import FAULT_SCENARIOS

    by_turbine: Dict[str, List[Dict[str, object]]] = {}
    for fault in pack.faults:
        by_turbine.setdefault(str(fault["turbine_id"]), []).append(fault)
    for turbine_id, faults in by_turbine.items():
        for i, a in enumerate(faults):
            codes_a = {c["code"] for c in FAULT_SCENARIOS[str(a["scenario_id"])].alarm_codes}
            for b in faults[i + 1:]:
                shared = codes_a & {c["code"] for c in FAULT_SCENARIOS[str(b["scenario_id"])].alarm_codes}
                if shared:
                    raise ValueError(f"{pack.pack_id} {turbine_id}：{a['scenario_id']} 與 {b['scenario_id']} 共用預期碼 {sorted(shared)}")


class _HeadlessBroker:
    """``generate_bulk`` 端點用到的 broker 表面：不起 Live、不開預設 DB（事件寫入沿用 DataBroker 的實作）。"""

    _PLC_EVENT_TITLES = DataBroker._PLC_EVENT_TITLES
    _plc_event_fields = DataBroker._plc_event_fields
    _state_transition_fields = DataBroker._state_transition_fields
    _state_name = DataBroker._state_name
    record_bulk_events = DataBroker.record_bulk_events

    def __init__(self, storage: Storage, simulator: WindFarmSimulator) -> None:
        self.storage = storage
        self.simulator = simulator
        self._session_id = storage.create_session(data_source="simulation", turbine_count=len(simulator.turbines))

    @contextmanager
    def pause_live_for_batch(self) -> Iterator[bool]:
        yield False

    def record_event(self, session_id: Optional[int] = None, **kwargs: object) -> None:
        self.storage.record_event(session_id=session_id if session_id is not None else self._session_id,
                                  **kwargs)  # type: ignore[arg-type]  # 轉交 record_event 的關鍵字參數


@contextmanager
def _sim_clock(start: datetime) -> Iterator[None]:
    """把批次的起點釘在 ``start``：``generate_bulk`` 以 ``utc_now()`` 為起點，釘住它資料才能重產。

    風況模型不讀時鐘（``set_profile`` / ``set_override`` 的漸變起點用批次的模擬時間，WMOM-20261126-03），
    不必另外釘。"""
    original = engine_mod.utc_now
    engine_mod.utc_now = lambda: start
    try:
        yield
    finally:
        engine_mod.utc_now = original


def generate(storage: Storage, spec: StarterPack) -> int:
    """生成一個範例情境。

    Args:
        storage: 暫存 DB。
        spec: 情境設定。

    Returns:
        情境 session id。
    """
    check_pack(spec)
    sim = WindFarmSimulator(turbine_count=spec.turbines)
    with _sim_clock(spec.start):
        sim.wind_model.set_profile(spec.wind_profile)
        broker = _HeadlessBroker(storage, sim)
        original = config_ep.get_broker
        config_ep.get_broker = lambda: broker
        try:
            result = asyncio.run(config_ep.generate_bulk({
                "duration_hours": spec.hours, "time_step": 10.0, "name": spec.title,
                "wind_profile": spec.wind_profile, "fault_schedule": [dict(f) for f in spec.faults],
                "farm_events": [dict(e) for e in spec.farm_events],
            }))
        finally:
            config_ep.get_broker = original
    return int(result["scenario_id"])


def _probe(storage: Storage, scenario_id: int, spec: StarterPack) -> None:
    gt = storage.get_ground_truth(scenario_id) or {}
    events = storage.session_events(scenario_id)
    plc = [e for e in events if e.get("source") == "plc"]
    print(f"== {spec.pack_id}: {spec.title}")
    print(f"   events: {len(events)} total, {len(plc)} PLC, healthy={gt.get('healthy_turbines')}")
    for case in gt.get("cases", []):
        print(f"   {case['case_id']} {case['turbine_id']} {case['category']} {case['fault_id']}: "
              f"first_alarm={case['first_alarm_ts']} "
              f"({case['first_alarm_code']}) trip={case['trip_ts']} ({case['trip_code']}) "
              f"observed={case['observed_alarm_codes']} other={case['other_observed_codes']}")
    for item in gt.get("unattributed_events", []):
        print(f"   unattributed {item['ts']} {item['turbine_id']} {item['kind']} {item['code']} {item['text']}")


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點。

    Args:
        argv: 命令列參數（測試用）；None＝``sys.argv``。

    Returns:
        exit code。
    """
    parser = argparse.ArgumentParser(description="產生 RAG starter kit 範例資料包")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="starter kit 目錄")
    parser.add_argument("--only", action="append", help="只建指定 pack_id（可重複）")
    parser.add_argument("--probe", action="store_true", help="只生成並列出事件 / 答案摘要，不寫檔")
    args = parser.parse_args(argv)

    known = {s.pack_id for s in STARTER_PACKS}
    unknown = sorted(set(args.only or []) - known)
    if unknown:
        parser.error(f"不認得的 pack_id：{unknown}（可用：{sorted(known)}）")
    specs = [s for s in STARTER_PACKS if not args.only or s.pack_id in args.only]
    if not args.probe:
        # 詞彙的唯一來源在 shared/data（伺服器檢查預測用、會進 Docker 映像）；kit 帶一份副本給受測端
        args.out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(VOCABULARY_SOURCE, args.out / "vocabulary.json")
        shutil.copyfile(MANUAL_QA_SOURCE, args.out / MANUAL_QA_SOURCE.name)
    workdir = Path(tempfile.mkdtemp(prefix="wmom-starter-"))
    try:
        for spec in specs:
            storage = Storage(db_path=str(workdir / f"{spec.pack_id}.db"))
            scenario_id = generate(storage, spec)
            if args.probe:
                _probe(storage, scenario_id, spec)
                continue
            pack_dir = args.out / "packs" / spec.pack_id
            manifest = export_scenario_pack(storage, scenario_id, pack_dir, pack_id=spec.pack_id)
            export_ground_truth(storage, scenario_id, args.out / "answers" / f"{spec.pack_id}.ground_truth.json",
                                pack_id=spec.pack_id)
            counts = manifest["counts"]
            print(f"{spec.pack_id}: raw {counts['raw_rows']} 列、事件 {counts['events']} 筆 → {pack_dir}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
