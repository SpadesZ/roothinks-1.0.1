# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/signals.py
# 建立時間: 2026-12-11 +08:00；版本: v0.1
# 模組定位: Track 1 控制訊號（Quarantine／Conflict／Early-Abort／Update）。
# 主要責任: 定義訊號種類與不可變的訊號資料；訊號只是「待判定的建議」。
# 上下游: 驗證器／反證模組產生 ControlSignal -> Track1Controller.submit() -> 待判定佇列。
# 維護邊界（研究文件 §2.1）:
#   - 沒有任何欄位能把訊號標成「已核准」或「不可逆命令」；advisory 恆為 True。
#   - corrects 指向被更正的訊號；retract=True 代表撤回而非替換。
#   - 時效以 expires_at（絕對時間）表示；None 代表不會因時間過期，但仍受 state_version 約束。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
import enum
import itertools
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

_seq = itertools.count(1)


class SignalKind(str, enum.Enum):
    QUARANTINE = "quarantine"      # 建議隔離某個子假說／來源，暫不讓下游採用
    CONFLICT = "conflict"          # 兩個模組結論衝突，需要判定
    EARLY_ABORT = "early_abort"    # 建議提早終止目前片段（只能建議）
    UPDATE = "update"              # 提供新證據／反證，建議下一片段納入


# 這些種類即使被採納，也只能產生「需要確認」的建議，絕不自動執行。
HIGH_STAKES_KINDS = frozenset({SignalKind.QUARANTINE, SignalKind.EARLY_ABORT})


@dataclass(frozen=True)
class ControlSignal:
    kind: SignalKind
    checkpoint_id: str
    state_version: int
    source: str
    issued_at: float
    payload: Dict[str, Any] = field(default_factory=dict)
    confidence: Optional[float] = None
    expires_at: Optional[float] = None
    corrects: Optional[str] = None
    retract: bool = False
    signal_id: str = field(default_factory=lambda: f"sig-{next(_seq)}")

    @property
    def advisory(self) -> bool:
        """恆為 True：學習式模組的建議不得自動升級為不可逆命令。"""
        return True

    def is_expired(self, now: float) -> bool:
        return self.expires_at is not None and float(now) >= float(self.expires_at)
