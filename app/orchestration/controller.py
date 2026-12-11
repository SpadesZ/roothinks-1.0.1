# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/controller.py
# 建立時間: 2026-12-11 +08:00；版本: v0.2（F12：超過上限／冷卻的訊號延後，不再丟棄）
# 模組定位: Track 1 控制器：checkpoint、待判定訊號佇列、介入裁決與交付時機。
# 主要責任:
#   1. begin_segment()/checkpoint()/end_segment()：維護片段與 state_version。
#   2. submit(signal)：過期版本（state_version != 目前）→ 丟棄並記錄；已過時效 → 丟棄並記錄；
#      更正（corrects）→ 取代或撤回仍在佇列中的原訊號；已採用者則留下 correction 事件。
#   3. adjudicate()：從佇列挑出可採用的訊號，套用 max_interventions／冷卻／信心門檻／預算，
#      產生 Intervention「建議」。delivery=immediate 立即交付；delivery=delayed 同樣在此刻
#      做完相同檢查，但把建議扣到 end_segment() 才交付（B+ vs B+Delayed 只差時機，§3.1）。
#   4. events：全部決策（含丟棄）留在可稽核的事件列。
#   5. (v0.2, F12) 因 max_interventions／cooldown 被擋的有效訊號不丟：留在佇列並記 signal_deferred，
#      下一次 adjudicate() 再判；若在那之前 checkpoint 前進，改記 signal_carried（帶 payload）並放進
#      carried 清單，呼叫端用 take_carried() 取回、對新狀態重新檢查後再 submit()。被丟棄的訊號
#      一律有明確原因（expired／stale_state_version／below_confidence／rejected_by_rule／budget_halted）。
# 上下游: EXP-PTSC-T1-001 harness 驅動本控制器；控制器本身不呼叫模型、不做任何外部動作。
# 維護邊界（研究文件 §2.1、§6）:
#   - 建議永遠是建議：Intervention 只有 action 字串與 requires_confirmation；高風險種類
#     （Quarantine、Early-Abort）恆為 requires_confirmation=True，本模組沒有執行它們的程式路徑。
#   - 交付當下再驗一次 state_version：delayed 期間狀態若已前進，扣住的建議一律作廢（stale_on_delivery）。
#   - 時間由 clock 注入，測試與實驗可重現；不得在此讀 wall clock 以外的隱性狀態。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from app.orchestration.budget import Budget
from app.orchestration.checkpoint import Checkpoint, CheckpointLog
from app.orchestration.policy import InterventionPolicy
from app.orchestration.signals import HIGH_STAKES_KINDS, ControlSignal, SignalKind

DELIVERY_IMMEDIATE = "immediate"
DELIVERY_DELAYED = "delayed"

# 訊號種類 -> 建議動作（全部是「建議」，由呼叫端或人決定是否照做）。
_ACTION_FOR_KIND = {
    SignalKind.UPDATE: "incorporate_in_next_segment",
    SignalKind.CONFLICT: "flag_conflict_for_review",
    SignalKind.QUARANTINE: "propose_quarantine",
    SignalKind.EARLY_ABORT: "propose_early_abort",
}


@dataclass(frozen=True)
class Intervention:
    signal_id: str
    kind: SignalKind
    action: str
    checkpoint_id: str
    state_version: int
    segment_index: int
    decided_at: float
    requires_confirmation: bool
    payload: Dict[str, Any] = field(default_factory=dict)
    delivered_at: Optional[float] = None

    @property
    def advisory(self) -> bool:
        return True


@dataclass(frozen=True)
class ControllerEvent:
    at: float
    event: str
    reason: str = ""
    signal_id: str = ""
    state_version: Optional[int] = None
    detail: Dict[str, Any] = field(default_factory=dict)


class Track1Controller:
    def __init__(
        self,
        run_key: str = "run",
        policy: Optional[InterventionPolicy] = None,
        budget: Optional[Budget] = None,
        delivery: str = DELIVERY_IMMEDIATE,
        clock: Optional[Callable[[], float]] = None,
    ):
        if delivery not in (DELIVERY_IMMEDIATE, DELIVERY_DELAYED):
            raise ValueError(f"unknown delivery mode: {delivery}")
        self.policy = policy or InterventionPolicy()
        self.budget = budget
        self.delivery = delivery
        self.clock = clock or time.monotonic
        self.checkpoints = CheckpointLog(run_key)
        self.events: List[ControllerEvent] = []
        self.segment_index = -1
        self._pending: Dict[str, ControlSignal] = {}
        self._deferred: Dict[str, str] = {}          # signal_id -> 延後原因（max_interventions／cooldown）
        self._carried: List[ControlSignal] = []      # 延後到狀態前進的訊號，等呼叫端重新檢查後重送
        self._applied: Dict[str, Intervention] = {}
        self._held: List[Intervention] = []
        self._delivered: List[Intervention] = []
        self._count_in_segment = 0
        self._last_segment: Optional[int] = None
        self._last_time: Optional[float] = None

    # --- 片段與 checkpoint ----------------------------------------------------
    @property
    def state_version(self) -> int:
        return self.checkpoints.current_version

    def begin_segment(self) -> int:
        self.segment_index += 1
        self._count_in_segment = 0
        self._log("segment_begin", detail={"segment_index": self.segment_index})
        return self.segment_index

    def checkpoint(self, payload: Any, meta: Optional[Dict[str, Any]] = None) -> Checkpoint:
        if self.segment_index < 0:
            self.begin_segment()
        cp = self.checkpoints.emit(self.segment_index, payload, self.clock(), meta)
        self._log("checkpoint", state_version=cp.state_version,
                  detail={"checkpoint_id": cp.checkpoint_id, "digest": cp.digest})
        # 狀態前進後，佇列裡指向舊版本的訊號全部失效（研究文件 §2.1）。
        for sid in list(self._pending):
            sig = self._pending[sid]
            if sig.state_version != cp.state_version:
                del self._pending[sid]
                deferred_reason = self._deferred.pop(sid, None)
                if deferred_reason:
                    # F12：被延後的有效訊號不默默消失；交還呼叫端對新狀態重新檢查後重送。
                    self._carried.append(sig)
                    self._log("signal_carried", deferred_reason, sid, sig.state_version,
                              {"current_version": cp.state_version, "payload": dict(sig.payload)})
                else:
                    self._log("signal_dropped", "stale_state_version", sid, sig.state_version,
                              {"current_version": cp.state_version})
        return cp

    def take_carried(self) -> List[ControlSignal]:
        """取回因上限／冷卻延後、又遇到狀態前進的訊號（取回後清空）。呼叫端必須對新 checkpoint 重新檢查再 submit。"""
        out, self._carried = self._carried, []
        return out

    def end_segment(self) -> List[Intervention]:
        """片段結束：delayed 模式在此交付扣住的建議（交付前再驗一次 state_version）。"""
        delivered = self._release_held()
        self._log("segment_end", detail={"segment_index": self.segment_index,
                                         "delivered": [i.signal_id for i in delivered]})
        return delivered

    # --- 訊號 -----------------------------------------------------------------
    def submit(self, signal: ControlSignal) -> bool:
        """放進待判定佇列；回傳是否被接受。被拒的訊號一律留下 signal_dropped 事件。"""
        now = self.clock()
        if not isinstance(signal, ControlSignal):
            raise TypeError("signal must be a ControlSignal")
        current = self.checkpoints.current
        if current is None or signal.state_version != current.state_version \
                or signal.checkpoint_id != current.checkpoint_id:
            self._log("signal_dropped", "stale_state_version", signal.signal_id, signal.state_version,
                      {"current_version": self.state_version,
                       "checkpoint_id": signal.checkpoint_id})
            return False
        if signal.is_expired(now):
            self._log("signal_dropped", "expired", signal.signal_id, signal.state_version)
            return False

        if signal.corrects:
            target = signal.corrects
            if target in self._pending:
                del self._pending[target]
                self._deferred.pop(target, None)
                self._log("signal_corrected", "retracted" if signal.retract else "replaced",
                          target, signal.state_version, {"by": signal.signal_id})
            elif target in self._applied:
                # 已採用的建議不會被默默改掉：留下 correction 事件，讓下游決定是否回收。
                self._log("applied_signal_corrected", "retracted" if signal.retract else "replaced",
                          target, signal.state_version, {"by": signal.signal_id})
                self._held = [i for i in self._held if i.signal_id != target] \
                    if signal.retract else self._held
            else:
                self._log("signal_corrected", "target_unknown", target, signal.state_version,
                          {"by": signal.signal_id})
            if signal.retract:
                return True

        self._pending[signal.signal_id] = signal
        self._log("signal_queued", signal_id=signal.signal_id, state_version=signal.state_version,
                  detail={"kind": signal.kind.value, "source": signal.source})
        return True

    @property
    def pending(self) -> List[ControlSignal]:
        return list(self._pending.values())

    # --- 裁決 -----------------------------------------------------------------
    def adjudicate(self, accept: Optional[Callable[[ControlSignal], bool]] = None) -> List[Intervention]:
        """
        依序檢查佇列：時效 → 版本 → 信心 → 介入上限 → 冷卻 → 預算。
        accept：呼叫端的判定規則（例如驗證器確認反例有效）；回傳 False 的訊號被拒且記錄。
        immediate 模式回傳本次交付的建議；delayed 模式回傳 []（建議扣到 end_segment）。
        """
        now = self.clock()
        decided: List[Intervention] = []
        for sid in list(self._pending):
            sig = self._pending.pop(sid)
            reason = self._reject_reason(sig, now)
            if not reason and accept is not None and not accept(sig):
                reason = "rejected_by_rule"
            if reason in ("max_interventions", "cooldown"):
                # F12：額度或冷卻只是「現在不行」，不是訊號無效 → 延後，不丟。
                self._pending[sid] = sig
                first = sid not in self._deferred
                self._deferred[sid] = reason
                if first:
                    self._log("signal_deferred", reason, sid, sig.state_version)
                continue
            self._deferred.pop(sid, None)
            if reason:
                event = "signal_rejected" if reason in ("rejected_by_rule", "below_confidence") \
                    else "signal_dropped"
                self._log(event, reason, sid, sig.state_version)
                continue
            iv = Intervention(
                signal_id=sid, kind=sig.kind, action=_ACTION_FOR_KIND[sig.kind],
                checkpoint_id=sig.checkpoint_id, state_version=sig.state_version,
                segment_index=self.segment_index, decided_at=now,
                requires_confirmation=sig.kind in HIGH_STAKES_KINDS,
                payload=dict(sig.payload),
            )
            self._applied[sid] = iv
            self._count_in_segment += 1
            self._last_segment = self.segment_index
            self._last_time = now
            decided.append(iv)
            self._log("intervention_decided", signal_id=sid, state_version=sig.state_version,
                      detail={"action": iv.action, "delivery": self.delivery})

        if self.delivery == DELIVERY_DELAYED:
            self._held.extend(decided)
            return []
        return self._deliver(decided, now)

    def _reject_reason(self, sig: ControlSignal, now: float) -> str:
        if sig.is_expired(now):
            return "expired"
        if sig.state_version != self.state_version:
            return "stale_state_version"
        if self.policy.min_confidence is not None and \
                (sig.confidence is None or sig.confidence < self.policy.min_confidence):
            return "below_confidence"
        if self._count_in_segment >= self.policy.max_interventions_per_segment:
            return "max_interventions"
        if self.policy.in_cooldown(self.segment_index, now, self._last_segment, self._last_time):
            return "cooldown"
        if self.budget is not None and self.budget.halted:
            return "budget_halted"
        return ""

    def _release_held(self) -> List[Intervention]:
        now = self.clock()
        out: List[Intervention] = []
        for iv in self._held:
            if iv.state_version != self.state_version:
                self._log("intervention_dropped", "stale_on_delivery", iv.signal_id, iv.state_version,
                          {"current_version": self.state_version})
                continue
            out.append(iv)
        self._held = []
        return self._deliver(out, now)

    def _deliver(self, items: List[Intervention], now: float) -> List[Intervention]:
        out = []
        for iv in items:
            done = Intervention(**{**iv.__dict__, "delivered_at": now})
            self._delivered.append(done)
            self._log("intervention_delivered", signal_id=iv.signal_id, state_version=iv.state_version,
                      detail={"action": iv.action, "requires_confirmation": iv.requires_confirmation})
            out.append(done)
        return out

    @property
    def delivered(self) -> List[Intervention]:
        return list(self._delivered)

    # --- 稽核 -----------------------------------------------------------------
    def _log(self, event: str, reason: str = "", signal_id: str = "",
             state_version: Optional[int] = None, detail: Optional[Dict[str, Any]] = None) -> None:
        self.events.append(ControllerEvent(
            at=self.clock(), event=event, reason=reason, signal_id=signal_id,
            state_version=state_version, detail=dict(detail or {}),
        ))

    def events_named(self, event: str, reason: Optional[str] = None) -> List[ControllerEvent]:
        return [e for e in self.events if e.event == event and (reason is None or e.reason == reason)]
