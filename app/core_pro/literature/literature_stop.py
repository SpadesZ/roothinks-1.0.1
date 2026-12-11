# Roothinks source maintenance contract
# 檔案路徑: app/core_pro/literature/literature_stop.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U5「長任務要能取消」）
# 模組定位: 論文解析（run_batch）與翻譯（run_translation）的「停止」旗標。
# 主要責任:
#   1. request_stop(pid)：在 LOCK_ROOT 下寫一個帶時間的旗標檔（多個 worker 程序都看得到，和既有的
#      literature_active_<pid>.lock 同一個位置）。
#   2. stop_requested(pid, since)：工作排入佇列的時間 since 之後有人按停止 → True。
#      用時間比較而不是「讀完就刪」，所以不會和下一次排入的工作互搶旗標。
# 維護邊界: 這是「合作式」停止：正在跑的那一步（OCR、單篇翻譯）會做完，之後的步驟與還沒開始的篇不做。
#           不殺執行緒、不中斷寫檔，避免留下半寫的產物。
# 驗證: python -m pytest test/unit/test_literature_stop.py -q
import os
import re
import time

_SAFE = re.compile(r"[^A-Za-z0-9_-]")


def _lock_root() -> str:
    root = os.environ.get("LOCK_ROOT", "/tmp/roothinks-locks")
    os.makedirs(root, exist_ok=True)
    return root


def _flag_path(pid: str) -> str:
    return os.path.join(_lock_root(), f"literature_stop_{_SAFE.sub('_', str(pid or ''))[:80]}.flag")


def request_stop(pid: str) -> float:
    """記下「現在要求停止」；回傳記錄的時間。"""
    now = time.time()
    path = _flag_path(pid)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(repr(now))
    os.utime(path, (now, now))
    return now


def stop_requested(pid: str, since: float) -> bool:
    try:
        return os.path.getmtime(_flag_path(pid)) >= float(since)
    except (OSError, TypeError, ValueError):
        return False


def batch_running(pid: str) -> bool:
    """解析批次是否在跑（沿用 run_batch 的 literature_active_<pid>.lock 目錄）。"""
    return os.path.isdir(os.path.join(_lock_root(), f"literature_active_{pid}.lock"))
