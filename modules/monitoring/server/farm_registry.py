"""
Wind Farm Registry — manages multiple independent wind farm projects.

Each farm has its own SQLite database file under data/farms/{farm_id}/.
A global metadata DB (data/farms.db) tracks all farms and the active farm.
"""

import json
import logging
import os
import re
import shutil
import sqlite3
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from typing import Dict, List, Literal, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    from .sqlite_utils import open_sqlite
except ImportError:
    from sqlite_utils import open_sqlite  # type: ignore[no-redef]


DATA_DIR = Path(os.environ.get(
    "FARM_DATA_DIR",
    str(Path(__file__).parent.parent / "data"),
))
FARMS_DB = DATA_DIR / "farms.db"
FARMS_DIR = DATA_DIR / "farms"

LEGACY_DB_NAME = "wind_farm_data.db"

logger = logging.getLogger(__name__)

# 新風場的 ID（WMOM-20261210-03）：和 farms router 的 ``_sanitize_id`` 產生的同一組字元——文字（含中文）、數字、
# 底線、連字號。``farm_id`` 會直接當成 ``farms/`` 底下的資料夾名稱，不能有路徑分隔或 ``..``。
FARM_ID_PATTERN = re.compile(r"[\w-]{1,64}")

# Windows 的裝置名稱（不分大小寫）：當成資料夾名稱時指到的是裝置，不是資料夾。部署文件第一個範本就是 Windows。
_WINDOWS_DEVICE_NAMES = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"{port}{digit}" for port in ("com", "lpt") for digit in "0123456789¹²³"}
)


# 舊資料庫裡「有列也不算風場資料」的表（WMOM-20261210-11）：``technicians`` 一建立就有種子資料；``sessions``
# 是一次啟動的紀錄，沒有讀值、事件、工單跟著的話沒有東西可升級。**其他任何表只要有一列就算有資料**——
# 寧可把說不準的當成有資料（照舊遷移），也不要把人的資料留在原地、開一座空的風場：遷移只在登錄裡還沒有
# 風場時做，這一次跳過就不會再有下一次。
_LEGACY_NOT_FARM_DATA = frozenset({"technicians", "sessions"})

# 舊資料庫的狀態：有資料 / 空的 / 被別的程式鎖住看不出來 / 讀不出來（不是 SQLite 檔、壞掉）
LegacyDbState = Literal["data", "empty", "busy", "unreadable"]


class FarmIdConflict(ValueError):
    """新風場的 ID 和已有的風場只差大小寫（或完全相同）。

    Windows 與 macOS 預設的檔案系統不分大小寫：``Alpha`` 和 ``alpha`` 是同一個資料夾，兩座風場會共用一個 DB。

    Attributes:
        existing_farm_id: 已有的那座風場的 ID。
    """

    def __init__(self, farm_id: str, existing_farm_id: str) -> None:
        super().__init__(f"Farm already exists: {existing_farm_id}"
                         + ("" if existing_farm_id == farm_id else f"（和 {farm_id} 只差大小寫）"))
        self.existing_farm_id = existing_farm_id


def farm_id_key(farm_id: str) -> str:
    """比對風場 ID 用的鍵：不分大小寫（NFC 正規化後 casefold），和不分大小寫的檔案系統一樣看待。

    Args:
        farm_id: 風場 ID。

    Returns:
        比對用的鍵。
    """
    return unicodedata.normalize("NFC", farm_id).casefold()


def farm_id_problem(farm_id: object) -> Optional[str]:
    """新風場的 ID 哪裡不能用（建立、複製時檢查）；可以用回 None。

    Args:
        farm_id: 要檢查的值。

    Returns:
        不能用的原因，或 None。
    """
    if not isinstance(farm_id, str) or FARM_ID_PATTERN.fullmatch(farm_id) is None:
        return f"farm_id must be 1–64 letters, digits, '_' or '-', got {farm_id!r}"
    if farm_id_key(farm_id) in _WINDOWS_DEVICE_NAMES:
        return f"farm_id {farm_id!r} is a reserved device name on Windows"
    return None


def is_valid_farm_id(farm_id: object) -> bool:
    """新風場可以用的 ID（建立、複製時檢查）。

    Args:
        farm_id: 要檢查的值。

    Returns:
        是 1–64 個文字、數字、底線或連字號組成的字串，而且不是 Windows 的裝置名稱（``CON``、``COM1``…）。
    """
    return farm_id_problem(farm_id) is None


def is_safe_farm_dir_name(farm_id: object) -> bool:
    """``farm_id`` 能不能直接當成 ``farms/`` 底下的一層資料夾名稱。

    比 :func:`is_valid_farm_id` 寬：這個檢查之前建的風場 ID 可能有句點或空白，照樣找得到；擋的是會跑到
    ``farms/`` 外面或下一層的寫法——空字串、``.`` / ``..``、``/``、``\\``（Windows 的分隔）、``:``（Windows
    的磁碟代號，``farms / "C:x"`` 會變成 ``C:x``）與 NUL。

    Args:
        farm_id: 要檢查的值。

    Returns:
        可以當成一層資料夾名稱。
    """
    if not isinstance(farm_id, str) or farm_id in ("", ".", ".."):
        return False
    return not any(ch in farm_id for ch in ("/", "\\", ":", "\x00"))



# 本檔不匯入 simulator/time_utils.py——farm_registry 也會以套件模式（modules.monitoring.server.
# farm_registry）被 cost / shared 匯入，那時 simulator 不在 sys.path 上；下列時間 / 時區 helper 與
# time_utils 同格式、同預設值。

# 風場時區預設值，同 simulator/time_utils.py 的 DEFAULT_SITE_TIMEZONE（WMOM-20261021-11）
DEFAULT_FARM_TIMEZONE = "Asia/Taipei"


def _validate_timezone(name: object) -> str:
    """確認是有效的 IANA 時區名稱（風場時區，WMOM-20261021-11）。

    Args:
        name: 時區名稱。

    Returns:
        原名稱。

    Raises:
        ValueError: 不是非空字串、是 ``localtime``（等於伺服器時區，失去可重現性）或不是有效的時區名稱。
    """
    if not isinstance(name, str) or not name:
        raise ValueError(f"timezone must be a non-empty IANA name, got {name!r}")
    if name == "localtime":
        raise ValueError("timezone 'localtime' is the server's zone; use an IANA name such as Asia/Taipei")
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown timezone: {name!r}") from exc
    return name


# 時間戳（WMOM-20261021-03-c）：與 simulator/time_utils.py 的 iso_utc 同格式
def _utc_now_text() -> str:
    """現在時刻的 UTC ISO 字串（``...ffffff+00:00``）。

    Returns:
        ISO 字串。
    """
    return datetime.now(dt_timezone.utc).isoformat(timespec="microseconds")


def _to_utc_text(value: Optional[str]) -> Optional[str]:
    """舊版時間戳字串 → UTC ISO 字串；naive 視為伺服器本地時間，無法解析者原樣回傳。

    Args:
        value: ISO 字串或 None。

    Returns:
        UTC ISO 字串（``...ffffff+00:00``）；None / 空字串 / 無法解析時原樣回傳。
    """
    if not value:
        return value
    text = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        return datetime.fromisoformat(text).astimezone(dt_timezone.utc).isoformat(timespec="microseconds")
    except ValueError:
        return value

@dataclass
class FarmConfig:
    """Serializable wind farm project definition.

    ``is_offshore`` 標示風場是否為離岸（WMOM-20260510-01 Part C）；driving 工單
    ``start_work`` 是否要求 ``weather_window_id``。預設 False（陸上）— 既有 farm
    migration 視為陸上。
    """
    farm_id: str
    name: str
    turbine_count: int = 14
    turbine_spec: Dict = field(default_factory=dict)
    wind_profile: Dict = field(default_factory=dict)
    grid_profile: Dict = field(default_factory=dict)
    layout: Dict = field(default_factory=dict)
    location: str = ""
    description: str = ""
    is_offshore: bool = False
    created_at: str = ""
    last_active_at: str = ""
    # 風場時區（IANA 名稱）：模擬的日夜 / 季節循環依此當地時刻（WMOM-20261021-11）
    timezone: str = DEFAULT_FARM_TIMEZONE

    def to_dict(self) -> dict:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "FarmConfig":
        # sqlite3.Row 不支援 `.get` — 用 keys() 判斷欄位是否存在（向後相容舊 DB）
        row_keys = row.keys()
        is_offshore_val = bool(row["is_offshore"]) if "is_offshore" in row_keys else False
        return cls(
            farm_id=row["farm_id"],
            name=row["name"],
            turbine_count=row["turbine_count"],
            turbine_spec=json.loads(row["turbine_spec_json"] or "{}"),
            wind_profile=json.loads(row["wind_profile_json"] or "{}"),
            grid_profile=json.loads(row["grid_profile_json"] or "{}"),
            layout=json.loads(row["layout_json"] or "{}"),
            location=row["location"] or "",
            description=row["description"] or "",
            is_offshore=is_offshore_val,
            created_at=row["created_at"] or "",
            last_active_at=row["last_active_at"] or "",
            timezone=(row["timezone"] if "timezone" in row_keys else None) or DEFAULT_FARM_TIMEZONE,
        )


class FarmRegistry:
    """Manages the global farm list and provides paths to per-farm databases."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self._data_dir = data_dir
        self._farms_dir = data_dir / "farms"
        self._farms_db = data_dir / "farms.db"
        self._farms_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        # WAL + busy_timeout=5s — see sqlite_utils.open_sqlite for rationale.
        # 修 #WMOM-20260504-09: 並發 lock 防護
        return open_sqlite(self._farms_db)

    def _init_db(self):
        conn = self._get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS farms (
                farm_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                turbine_count INTEGER NOT NULL DEFAULT 14,
                turbine_spec_json TEXT,
                wind_profile_json TEXT,
                grid_profile_json TEXT,
                layout_json TEXT,
                location TEXT,
                description TEXT,
                is_offshore INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                last_active_at TEXT,
                is_active INTEGER NOT NULL DEFAULT 0
            )
        """)
        # WMOM-20260510-01 Part C：idempotent migration — 既有 DB 加 is_offshore 欄。
        # code review fix（MUST-FIX #2）：避免 PRAGMA + ALTER 兩步驟 TOCTOU race
        # （兩個 process 同時啟動可能都見「無此欄」然後重複 ALTER 拋
        # ``duplicate column name``）；改 try/except 標準 SQLite idempotent migration pattern。
        try:
            conn.execute(
                "ALTER TABLE farms ADD COLUMN is_offshore INTEGER NOT NULL DEFAULT 0"
            )
        except sqlite3.OperationalError:
            # 欄位已存在（另一 process 先 ALTER 過 / 重啟）— 視為 already-migrated
            pass
        # WMOM-20261021-11：風場時區欄（既有 farm 取預設 Asia/Taipei——Z72 參考風場在台灣海峽）
        try:
            conn.execute(
                f"ALTER TABLE farms ADD COLUMN timezone TEXT NOT NULL DEFAULT '{DEFAULT_FARM_TIMEZONE}'"
            )
        except sqlite3.OperationalError as exc:
            if "duplicate column name" not in str(exc):  # 只吞「欄位已存在」，鎖定 / 唯讀等錯誤照拋
                raise
        # WMOM-20261021-03-c：舊版 created_at / last_active_at 是 naive 本地時間，一次性轉 UTC，
        # 否則 list_farms 的 ORDER BY last_active_at（字串排序）會把新舊兩種格式混排錯
        if conn.execute("PRAGMA user_version").fetchone()[0] < 1:
            for farm_id, created_at, last_active_at in conn.execute(
                "SELECT farm_id, created_at, last_active_at FROM farms"
            ).fetchall():
                conn.execute(
                    "UPDATE farms SET created_at = ?, last_active_at = ? WHERE farm_id = ?",
                    (_to_utc_text(created_at), _to_utc_text(last_active_at), farm_id),
                )
            conn.execute("PRAGMA user_version = 1")
        conn.commit()
        conn.close()

    # ── CRUD ────────────────────────────────────────────────────────────

    def create_farm(self, farm_id: str, name: str,
                    turbine_count: int = 14,
                    turbine_spec: Optional[Dict] = None,
                    wind_profile: Optional[Dict] = None,
                    grid_profile: Optional[Dict] = None,
                    layout: Optional[Dict] = None,
                    location: str = "",
                    description: str = "",
                    is_offshore: bool = False,
                    timezone: Optional[str] = None) -> FarmConfig:
        """Create a new wind farm project with its own database directory.

        ``timezone``：風場 IANA 時區（None / 空字串＝預設 Asia/Taipei）；無效名稱 raise ``ValueError``。
        ``layout``：機組座標（格式見 :mod:`server.farm_layout`，由呼叫端先檢查）；None / 空的＝沒有座標。
        ``farm_id`` 要符合 :data:`FARM_ID_PATTERN`、不是 Windows 的裝置名稱，否則 raise ``ValueError``
        （WMOM-20261210-03：它是 ``farms/`` 底下的資料夾名稱）；和已有的風場只差大小寫（或相同）raise
        :class:`FarmIdConflict`——不分大小寫的檔案系統上兩座風場會是同一個資料夾。
        """
        problem = farm_id_problem(farm_id)
        if problem is not None:
            raise ValueError(problem)
        existing = self.find_farm_id(farm_id)
        if existing is not None:
            raise FarmIdConflict(farm_id, existing)
        timezone = _validate_timezone(DEFAULT_FARM_TIMEZONE if timezone in (None, "") else timezone)
        farm_dir = self.get_farm_dir(farm_id)
        farm_dir.mkdir(parents=True, exist_ok=True)

        now = _utc_now_text()
        conn = self._get_conn()
        conn.execute("""
            INSERT INTO farms (farm_id, name, turbine_count,
                               turbine_spec_json, wind_profile_json,
                               grid_profile_json, layout_json,
                               location, description, is_offshore, created_at, timezone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            farm_id, name, turbine_count,
            json.dumps(turbine_spec or {}),
            json.dumps(wind_profile or {}),
            json.dumps(grid_profile or {}),
            json.dumps(layout or {}),
            location, description, 1 if is_offshore else 0, now, timezone,
        ))
        conn.commit()
        conn.close()

        config_path = farm_dir / "config.json"
        cfg = FarmConfig(
            farm_id=farm_id, name=name, turbine_count=turbine_count,
            turbine_spec=turbine_spec or {}, wind_profile=wind_profile or {},
            grid_profile=grid_profile or {}, layout=layout or {},
            location=location, description=description,
            is_offshore=is_offshore, created_at=now, timezone=timezone,
        )
        config_path.write_text(json.dumps(cfg.to_dict(), indent=2, ensure_ascii=False))
        return cfg

    def find_farm_id(self, farm_id: str) -> Optional[str]:
        """已有的風場裡，ID 和 ``farm_id`` 只差大小寫（或相同）的那一座的 ID。

        Args:
            farm_id: 要找的 ID。

        Returns:
            找到的風場 ID（照登錄裡的寫法），沒有回 None。
        """
        key = farm_id_key(farm_id)
        conn = self._get_conn()
        rows = conn.execute("SELECT farm_id FROM farms").fetchall()
        conn.close()
        for (existing,) in rows:
            if farm_id_key(existing) == key:
                return str(existing)
        return None

    def get_farm(self, farm_id: str) -> Optional[FarmConfig]:
        conn = self._get_conn()
        row = conn.execute("SELECT * FROM farms WHERE farm_id = ?", (farm_id,)).fetchone()
        conn.close()
        return FarmConfig.from_row(row) if row else None

    def list_farms(self) -> List[FarmConfig]:
        conn = self._get_conn()
        rows = conn.execute("SELECT * FROM farms ORDER BY last_active_at DESC").fetchall()
        conn.close()
        return [FarmConfig.from_row(r) for r in rows]

    def update_farm(self, farm_id: str, **kwargs) -> Optional[FarmConfig]:
        """Update farm metadata. Accepts: name, location, description, turbine_spec, wind_profile, grid_profile, layout, is_offshore, timezone."""
        farm = self.get_farm(farm_id)
        if not farm:
            return None

        # 先驗證全部欄位再開連線：中途 raise 不會留下未提交的交易與未關閉的連線
        if kwargs.get("is_offshore") is not None and not isinstance(kwargs["is_offshore"], bool):
            # code review fix（MUST-FIX #3）：嚴格 bool 型別 — 拒絕字串 / 數字等
            # ambiguous 值，避免 ``bool("DROP TABLE") == True`` 之類 silent corruption。
            # caller（router）負責把 JSON 的 true/false 轉成 Python bool。
            raise ValueError(f"is_offshore must be bool, got {type(kwargs['is_offshore']).__name__}")
        if kwargs.get("timezone") is not None:
            _validate_timezone(kwargs["timezone"])

        field_map = {
            "name": "name",
            "location": "location",
            "description": "description",
            "turbine_spec": "turbine_spec_json",
            "wind_profile": "wind_profile_json",
            "grid_profile": "grid_profile_json",
            "layout": "layout_json",
            "is_offshore": "is_offshore",
            "timezone": "timezone",
        }
        conn = self._get_conn()
        try:
            for key, val in kwargs.items():
                col = field_map.get(key)
                if col and val is not None:
                    if col.endswith("_json"):
                        db_val: object = json.dumps(val)
                    elif col == "is_offshore":
                        db_val = 1 if val else 0
                    else:
                        db_val = val
                    conn.execute(f"UPDATE farms SET {col} = ? WHERE farm_id = ?", (db_val, farm_id))
            conn.commit()
        finally:
            conn.close()

        self._save_config_json(farm_id)
        return self.get_farm(farm_id)

    def delete_farm(self, farm_id: str) -> bool:
        """Delete a farm and its data directory."""
        farm = self.get_farm(farm_id)
        if not farm:
            return False
        conn = self._get_conn()
        conn.execute("DELETE FROM farms WHERE farm_id = ?", (farm_id,))
        conn.commit()
        conn.close()

        if not is_safe_farm_dir_name(farm_id):
            # 檢查之前登錄的怪 ID：登錄拿掉，資料夾不碰——它指到的不是 farms/ 底下的一層
            logger.warning("Farm %r removed from the registry; its folder was left alone", farm_id)
            return True
        farm_dir = self.get_farm_dir(farm_id)
        if farm_dir.exists():
            shutil.rmtree(farm_dir)
        return True

    # ── Active farm ─────────────────────────────────────────────────────

    def get_active_farm_id(self) -> Optional[str]:
        conn = self._get_conn()
        row = conn.execute("SELECT farm_id FROM farms WHERE is_active = 1").fetchone()
        conn.close()
        return row["farm_id"] if row else None

    def set_active_farm(self, farm_id: str) -> bool:
        farm = self.get_farm(farm_id)
        if not farm:
            return False
        now = _utc_now_text()
        conn = self._get_conn()
        conn.execute("UPDATE farms SET is_active = 0 WHERE is_active = 1")
        conn.execute(
            "UPDATE farms SET is_active = 1, last_active_at = ? WHERE farm_id = ?",
            (now, farm_id),
        )
        conn.commit()
        conn.close()
        return True

    # ── Paths ───────────────────────────────────────────────────────────

    def get_farm_db_path(self, farm_id: str) -> Path:
        """Return the SQLite database path for a specific farm.

        只組路徑、不查登錄（風場在不在要另外 ``get_farm``；給外面的請求用的是
        ``shared.farm_registry_provider.resolve_farm_db_path``，它先查登錄）。``farm_id`` 不能當成一層資料夾
        名稱時 raise ``ValueError``（:func:`is_safe_farm_dir_name`）。
        """
        return self.get_farm_dir(farm_id) / "wind_farm.db"

    def get_farm_dir(self, farm_id: str) -> Path:
        """風場的資料夾（``farms/<farm_id>``）。

        Raises:
            ValueError: ``farm_id`` 會指到 ``farms/`` 外面或下一層（WMOM-20261210-03）。
        """
        if not is_safe_farm_dir_name(farm_id):
            raise ValueError(f"Not a farm folder name: {farm_id!r}")
        return self._farms_dir / farm_id

    # ── Clone ───────────────────────────────────────────────────────────

    def clone_farm(self, source_farm_id: str, new_farm_id: str,
                   new_name: str, include_data: bool = False) -> Optional[FarmConfig]:
        """Clone a farm config (and optionally its data) to a new farm."""
        source = self.get_farm(source_farm_id)
        if not source:
            return None

        new_farm = self.create_farm(
            farm_id=new_farm_id, name=new_name,
            turbine_count=source.turbine_count,
            turbine_spec=source.turbine_spec,
            wind_profile=source.wind_profile,
            grid_profile=source.grid_profile,
            layout=source.layout,
            location=source.location,
            description=f"Cloned from {source_farm_id}",
            is_offshore=source.is_offshore,
            timezone=source.timezone,
        )

        if include_data:
            src_db = self.get_farm_db_path(source_farm_id)
            dst_db = self.get_farm_db_path(new_farm_id)
            if src_db.exists():
                shutil.copy2(str(src_db), str(dst_db))

        return new_farm

    # ── Migration ───────────────────────────────────────────────────────

    # 舊資料庫被鎖住時等多久（秒）。交易中的鎖只有一瞬間；等這麼久還鎖著，是別的程式一直佔著它
    LEGACY_BUSY_TIMEOUT_S = 5.0

    @classmethod
    def legacy_db_state(cls, legacy_db_path: Path) -> LegacyDbState:
        """舊資料庫是哪一種：有風場累積的資料、空的、被鎖住看不出來、讀不出來。

        「空的」＝除了一建立就有的種子資料（``_LEGACY_NOT_FARM_DATA``）以外，沒有任何一張表有列。只讀、不改
        那個檔（還在 ``-wal`` 裡的資料也看得到）。被別的程式鎖住和「空的」要分開：審查指出原本兩種都回
        「沒有資料」，鎖住的舊資料庫會被悄悄跳過、從此不再遷移。

        Args:
            legacy_db_path: 舊資料庫的路徑。

        Returns:
            ``"data"`` / ``"empty"`` / ``"busy"`` / ``"unreadable"``。
        """
        try:
            conn = sqlite3.connect(f"{legacy_db_path.resolve().as_uri()}?mode=ro", uri=True,
                                   timeout=cls.LEGACY_BUSY_TIMEOUT_S)
        except sqlite3.Error:
            return "unreadable"
        try:
            tables = [row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
            for table in tables:
                if table in _LEGACY_NOT_FARM_DATA:
                    continue
                quoted = table.replace('"', '""')   # 表名來自那個檔自己的 sqlite_master
                if conn.execute(f'SELECT 1 FROM "{quoted}" LIMIT 1').fetchone():
                    return "data"
            return "empty"
        except sqlite3.OperationalError as exc:
            busy = getattr(exc, "sqlite_errorcode", None) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
            return "busy" if busy or "locked" in str(exc).lower() else "unreadable"
        except sqlite3.Error:
            return "unreadable"
        finally:
            conn.close()

    @classmethod
    def legacy_db_has_data(cls, legacy_db_path: Path) -> bool:
        """舊資料庫裡確定有一座風場累積下來的資料（讀值、事件、工單、設定……種子資料不算）。"""
        return cls.legacy_db_state(legacy_db_path) == "data"

    def migrate_legacy_db(self, legacy_db_path: Path) -> Optional[str]:
        """Wrap an existing wind_farm_data.db as the 'legacy' farm.

        只在登錄裡還沒有任何風場時做（從還沒有風場登錄的舊版升級）。已經有風場時不動那個檔、回 None：
        那時出現在預設位置的 ``wind_farm_data.db`` 不是要升級的舊資料，而是沒設 ``DB_PATH`` 的程序（在程式
        目錄跑的測試或工具——``DataBroker`` 一建立就開預設路徑的 ``Storage``）順手建的 DB。以前照樣遷移、還把
        它設成啟用中的風場：伺服器重啟後換到一座新的空風場，原本的即時模擬不接著跑（WMOM-20261207-01 長跑
        測試的 24 小時重啟碰到）。

        也只在那個檔裡真的有資料時做（WMOM-20261210-11）：沒設 ``DB_PATH`` 的測試或工具建的是一個空的 DB
        （有表格、沒有讀值）。以前在全新的資料夾第一次開機時照樣把它搬成 ``legacy`` 風場並啟用——新部署的
        電腦只要先跑過一次測試，第一次開機看到的就不是預設的 Z72 風場，而是一座機組規格是空的風場。
        讀不出來的檔（不是 SQLite、壞掉）留在原地。被別的程式鎖住、看不出有沒有資料的，和以前一樣當成要
        升級的舊資料遷移——這次跳過的話登錄裡就有風場了，以後不會再遷移。

        ``-wal`` / ``-shm`` 跟著主檔一起搬：沒有正常關閉的舊伺服器留下的最後一段資料在 ``-wal`` 裡，只搬主檔
        那一段就丟了。

        Returns the farm_id if migration occurred, None if already done, farms already exist, the legacy DB
        holds no data or cannot be read, or there is no legacy DB.
        """
        if not legacy_db_path.exists():
            return None
        if self.list_farms():
            return None
        state = self.legacy_db_state(legacy_db_path)
        if state in ("empty", "unreadable"):
            return None
        if state == "busy":
            print(f"[FarmRegistry] Warning: {legacy_db_path} 被別的程式鎖住，看不出裡面有沒有資料；"
                  "照舊當成要升級的舊資料遷移")

        farm_id = "legacy"

        farm_dir = self._farms_dir / farm_id
        farm_dir.mkdir(parents=True, exist_ok=True)

        dst = farm_dir / "wind_farm.db"
        shutil.move(str(legacy_db_path), str(dst))
        for suffix in ("-wal", "-shm"):
            sidecar = legacy_db_path.with_name(legacy_db_path.name + suffix)
            if sidecar.exists():
                shutil.move(str(sidecar), str(dst.with_name(dst.name + suffix)))

        self.create_farm(
            farm_id=farm_id,
            name="既有資料（Legacy）",
            turbine_count=14,
            turbine_spec={},
            description="自動遷移自原始 wind_farm_data.db",
        )
        self.set_active_farm(farm_id)
        return farm_id

    # ── Helpers ──────────────────────────────────────────────────────────

    def _save_config_json(self, farm_id: str):
        farm = self.get_farm(farm_id)
        if not farm:
            return
        config_path = self.get_farm_dir(farm_id) / "config.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(farm.to_dict(), indent=2, ensure_ascii=False))

    def ensure_default_farm(self) -> str:
        """Ensure at least one farm exists. Returns the active farm_id."""
        active = self.get_active_farm_id()
        if active:
            return active

        farms = self.list_farms()
        if farms:
            self.set_active_farm(farms[0].farm_id)
            return farms[0].farm_id

        from simulator.physics.turbine_physics import TurbineSpec
        default_spec = TurbineSpec()
        farm = self.create_farm(
            farm_id="default_z72_2mw",
            name="Z72-2000-MV 預設風場",
            turbine_count=14,
            turbine_spec=default_spec.to_dict(),
            description="預設 14 台 Z72 直驅 2MW 風機",
        )
        self.set_active_farm(farm.farm_id)
        return farm.farm_id
