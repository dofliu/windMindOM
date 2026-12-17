"""保留期之後把 glibc 留著沒用的空閒記憶體還給系統（WMOM-20261210-15）。

每個資料日的保留期把一天的讀值從 SQLite 讀出來寫成日檔，配置的峰值過了之後 glibc 把空出來的記憶體留在自己的
free list 裡、不還給系統，伺服器的 RSS 看起來就一階一階往上。2026-12-17 的長跑（3 台機組、16 個資料日、不重啟）：
glibc 實際在用的一直是 91–93 MB，留著沒用的 80–108 MB；最後呼叫一次 ``malloc_trim(0)`` 兩台都從 466 / 468 MB
降到 389 MB。``MALLOC_ARENA_MAX=2`` 沒有幫助（兩台最後差不到 2 MB），所以不放進部署範本。

只有 glibc（Linux 上一般的 Python 映像檔）有 ``malloc_trim``；Windows、macOS、musl（Alpine）沒有，就什麼都不做。
"""
import ctypes
import sys
from typing import Callable, Optional

_trim: Optional[Callable[[int], int]] = None
_looked_up = False


def _malloc_trim() -> Optional[Callable[[int], int]]:
    """找 glibc 的 ``malloc_trim``，只找一次；沒有回 None。"""
    global _trim, _looked_up
    if not _looked_up:
        _looked_up = True
        if sys.platform.startswith("linux"):
            try:
                fn = ctypes.CDLL("libc.so.6").malloc_trim
            except (OSError, AttributeError):  # 不是 glibc（musl 沒有這個函式）
                fn = None
            if fn is not None:
                fn.argtypes = [ctypes.c_size_t]
                fn.restype = ctypes.c_int
            _trim = fn
    return _trim


def release_free_memory() -> bool:
    """請 glibc 把留著沒用的空閒記憶體還給系統。

    只動 glibc 自己的 free list，不碰任何物件，不影響 Python 或 SQLite 的狀態；鎖住 arena 的時間是毫秒級，
    一天一次（保留期之後）。

    Returns:
        有還回記憶體時 True；沒有可還的、或這個平台沒有 ``malloc_trim`` 時 False。
    """
    fn = _malloc_trim()
    if fn is None:
        return False
    return bool(fn(0))
