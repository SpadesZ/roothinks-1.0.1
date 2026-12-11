# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/checkpoint.py
# 建立時間: 2026-12-11 +08:00；版本: v0.1
# 模組定位: Track 1 語意檢查點（checkpoint_id + state_version）。
# 主要責任:
#   1. Checkpoint：某一工作片段結束時的部分狀態快照識別；state_version 單調遞增。
#   2. CheckpointLog：發出新 checkpoint、回答「目前版本是多少」、查詢歷史 checkpoint。
# 上下游: Track1Controller 持有一份 CheckpointLog；訊號以 (checkpoint_id, state_version) 指向它。
# 維護邊界: 不保存 prompt 或模型輸出全文，只存 digest（sha256 前 16 碼）與呼叫端給的小型 meta；
#   state_version 只增不減，不提供回捲——回捲等於讓過期訊號重新有效。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _digest(payload: Any) -> str:
    try:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    except Exception:
        raw = repr(payload)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Checkpoint:
    checkpoint_id: str
    state_version: int
    segment_index: int
    digest: str
    created_at: float
    meta: Dict[str, Any] = field(default_factory=dict)


class CheckpointLog:
    """單一 run（一個 trial 的一個組別）的 checkpoint 序列。"""

    def __init__(self, run_key: str = "run"):
        self.run_key = str(run_key or "run")
        self._items: List[Checkpoint] = []

    @property
    def current(self) -> Optional[Checkpoint]:
        return self._items[-1] if self._items else None

    @property
    def current_version(self) -> int:
        """尚未發出任何 checkpoint 時為 0。"""
        return self._items[-1].state_version if self._items else 0

    def emit(self, segment_index: int, payload: Any, now: float,
             meta: Optional[Dict[str, Any]] = None) -> Checkpoint:
        version = self.current_version + 1
        cp = Checkpoint(
            checkpoint_id=f"{self.run_key}:cp{version}",
            state_version=version,
            segment_index=int(segment_index),
            digest=_digest(payload),
            created_at=float(now),
            meta=dict(meta or {}),
        )
        self._items.append(cp)
        return cp

    def get(self, checkpoint_id: str) -> Optional[Checkpoint]:
        for cp in self._items:
            if cp.checkpoint_id == checkpoint_id:
                return cp
        return None

    def __len__(self) -> int:
        return len(self._items)
