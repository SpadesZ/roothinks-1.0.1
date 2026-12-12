# Roothinks source maintenance contract
# 檔案路徑: app/core_pro/paper_parse_state.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 6／審查 r3c M2）
# 模組定位: 一篇已上傳 PDF「解析到哪裡」的單一對外說法，給 Study 側欄與文獻庫共用。
# 主要責任:
#   回傳 not_parsed（已上傳、還沒有人按「文獻解析」）、processing（真的在跑）、failed（失敗或停住，要重跑）、
#   ready（全文可以閱讀與比較）。舊版 Study 把 not_parsed 也說成「處理中」，文獻庫把它說成「全文」，
#   和步驟 4 的「待處理」三個地方三種說法（r3c M2）。
# 判定依據（和 literature_processing_ops.get_status_impl 同一套）:
#   - 05_interprets/fusion/full_text.json 存在 → ready（Study 閱讀器與比較矩陣讀的就是這份）。
#   - Paper.interpretation_status 是 failed → failed。
#   - analyzing 但超過 LITERATURE_ANALYZING_STALE_SEC（預設 600 秒）沒更新、而且專案沒有執行中的鎖 → failed
#     （步驟 4 也會把它標成失敗並提示重跑；不能一直說「解析中」）。
#   - analyzing／t5_queued／t5_running，或已有 03_recognizes 的中間結果 → processing。
#   - 其他（pending、沒有資料庫紀錄）→ not_parsed。
# 維護邊界: 只讀檔案系統與傳入的狀態，不寫入、不呼叫 LLM。
import os
import time
from datetime import datetime, timezone

NOT_PARSED = "not_parsed"
PROCESSING = "processing"
FAILED = "failed"
READY = "ready"

_RUNNING = {"analyzing", "t5_queued", "t5_running", "processing_b"}


def _has_intermediate(paper_dir):
    rec_dir = os.path.join(paper_dir, "03_recognizes")
    try:
        return any(name.endswith(("_raw.json", "_fixed.json")) for name in os.listdir(rec_dir))
    except OSError:
        return False


def _stale(updated_at, pid):
    stale_sec = max(60, int(os.environ.get("LITERATURE_ANALYZING_STALE_SEC", "600")))
    if not isinstance(updated_at, datetime):
        return False
    if updated_at.tzinfo is not None:
        updated_at = updated_at.astimezone(timezone.utc).replace(tzinfo=None)
    if (datetime.utcnow() - updated_at).total_seconds() < stale_sec:
        return False
    lock_path = os.path.join(os.environ.get("LOCK_ROOT", "/tmp/roothinks-locks"), f"literature_active_{pid}.lock")
    try:
        lock_timeout = float(os.environ.get("LITERATURE_LOCK_TIMEOUT_SEC", "3600"))
        if time.time() - os.path.getmtime(lock_path) <= lock_timeout:
            return False  # 專案還有執行中的解析：不算停住
    except OSError:
        pass
    return True


def paper_parse_state(paper_dir, interpretation_status=None, updated_at=None, pid=""):
    """回傳 not_parsed／processing／failed／ready（見檔頭）。"""
    if paper_dir and os.path.exists(os.path.join(paper_dir, "05_interprets", "fusion", "full_text.json")):
        return READY
    status = str(interpretation_status or "").strip().lower()
    if status in {"failed", "need_retry"}:
        return FAILED
    if status == "analyzing" and _stale(updated_at, pid):
        return FAILED
    if status in _RUNNING or (paper_dir and _has_intermediate(paper_dir)):
        return PROCESSING
    return NOT_PARSED
