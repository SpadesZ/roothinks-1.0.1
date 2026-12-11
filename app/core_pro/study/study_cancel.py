# Roothinks source maintenance contract
# 檔案路徑: app/core_pro/study/study_cancel.py
# 模組定位: Study 核心層；把「使用者按停止」接到 provider 呼叫用的 cancel_event（R2-5，審查 F5）。
# 主要責任:
#   1. 每個進行中的 Study 模型請求（tutor 對話、選段解釋／批判、多篇比較）用前端給的 request_id 登記一個
#      threading.Event；route 把同一個 event 傳給 TutorEngine／MatrixEngine，一路到 adapter 的可取消路徑。
#   2. POST /api/study/cancel 只能取消「同一個登入者、同一個專案」登記的請求；別人的 request_id 猜中也沒用。
#   3. 請求結束（成功、失敗、取消）一律移除登記，不留殘骸。
# 上下游: study_routes（chat／compare／cancel）→ 本模組 → llm_bus／llm_dispatcher 的 cancel_event。
# 維護邊界: 只存在單一 process 記憶體（多 worker 時取消請求要打到同一個 worker；目前部署是 1 worker）。
#           request_id 不合格式就不登記（仍給一個本地 event，讓逾時等內部取消照樣能用）。
# 驗證: python -m pytest test/unit/test_study_cancel_e2e.py -q
#路徑(./app/core_pro/study/study_cancel.py) #版本 v1.0 #更版時間 20261211
from __future__ import annotations

import hashlib
import re
import threading
from contextlib import contextmanager

REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
MAX_TRACKED = 512

_lock = threading.Lock()
_events: dict[tuple[str, str, str], threading.Event] = {}


def _owner_key() -> str:
    """登入者身分；沒有 session 時用 Bearer token 的雜湊，兩者都沒有時是單機匿名。"""
    try:
        from flask_login import current_user
        if current_user.is_authenticated:
            return f"user:{current_user.id}"
    except Exception:
        pass
    try:
        from app.security import get_request_token
        token = get_request_token() or ""
    except Exception:
        token = ""
    if token:
        return "token:" + hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]
    return "anonymous"


def valid_request_id(request_id) -> str:
    if not isinstance(request_id, str):
        return ""
    value = request_id.strip()
    return value if REQUEST_ID_RE.match(value) else ""


@contextmanager
def track(pid: str, request_id):
    """登記 request_id 並回傳它的 cancel_event；離開時移除登記。"""
    event = threading.Event()
    rid = valid_request_id(request_id)
    key = (_owner_key(), str(pid or ""), rid) if rid else None
    if key:
        with _lock:
            if len(_events) >= MAX_TRACKED:
                # 理論上不會發生（離開時都會移除）；保險起見丟掉最舊的登記，不讓字典無限長大。
                _events.pop(next(iter(_events)))
            _events[key] = event
    try:
        yield event
    finally:
        if key:
            with _lock:
                if _events.get(key) is event:
                    _events.pop(key, None)


def cancel(pid: str, request_id) -> bool:
    """取消同一登入者、同一專案的請求；找到並設下 event 才回 True。"""
    rid = valid_request_id(request_id)
    if not rid:
        return False
    key = (_owner_key(), str(pid or ""), rid)
    with _lock:
        event = _events.get(key)
    if event is None:
        return False
    event.set()
    return True


def tracked_count() -> int:
    with _lock:
        return len(_events)
