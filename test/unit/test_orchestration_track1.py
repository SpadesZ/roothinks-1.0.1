# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_orchestration_track1.py
# 建立時間: 2026-12-11 +08:00；版本: v1.1（F12：上限／冷卻改為延後）
# 模組定位: Phase 1 R1-5 的護欄：app/orchestration Track 1 控制層的語義。
# 主要責任:
#   1. checkpoint_id／state_version 單調；過期版本訊號丟棄並記錄。
#   2. 訊號只是建議（不自動升級），max_interventions 預設每片段 1 次、冷卻、信心門檻。
#   3. 總預算硬停；成本帳本含 cancelled_billed_tokens、restart、prefill。
#   4. 研究文件 §6「遲到／更正／過期的反證」：遲到 → 丟棄；更正 → 取代或撤回；過期 → 丟棄；
#      delayed 交付時狀態已前進 → 作廢；重啟震盪受介入上限與冷卻約束。
#   5. 套件本身不 import Flask 或任何網路模組。
# 上下游: pytest -> app.orchestration；不碰 DB、檔案或網路。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
import ast
from pathlib import Path

import pytest

from app.orchestration import (
    DELIVERY_DELAYED,
    DELIVERY_IMMEDIATE,
    Budget,
    BudgetExceeded,
    ControlSignal,
    CostLedger,
    InterventionPolicy,
    SignalKind,
    Track1Controller,
)


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, dt):
        self.t += dt


def _ctl(**kw):
    clock = kw.pop("clock", None) or Clock()
    return Track1Controller(run_key=kw.pop("run_key", "t1/B+"), clock=clock, **kw), clock


def _sig(ctl, kind=SignalKind.UPDATE, **kw):
    cp = ctl.checkpoints.current
    base = dict(kind=kind, checkpoint_id=cp.checkpoint_id, state_version=cp.state_version,
                source="verifier", issued_at=ctl.clock())
    base.update(kw)
    return ControlSignal(**base)


# ---------------------------------------------------------------------------
# checkpoint / state_version
# ---------------------------------------------------------------------------
def test_checkpoint_versions_are_monotonic_and_ids_unique():
    ctl, _ = _ctl()
    ctl.begin_segment()
    a = ctl.checkpoint({"hyp": "h1"})
    b = ctl.checkpoint({"hyp": "h1"})
    assert (a.state_version, b.state_version) == (1, 2)
    assert a.checkpoint_id != b.checkpoint_id
    assert a.digest == b.digest  # 同樣內容、不同版本
    assert ctl.state_version == 2 and len(ctl.checkpoints) == 2


def test_signal_for_old_state_version_is_dropped_and_logged():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({"v": 1})
    old = _sig(ctl)
    ctl.checkpoint({"v": 2})

    assert ctl.submit(old) is False
    assert ctl.pending == []
    dropped = ctl.events_named("signal_dropped", "stale_state_version")
    assert [e.signal_id for e in dropped] == [old.signal_id]
    assert ctl.adjudicate() == []


def test_advancing_state_drops_pending_signals_of_older_version():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({"v": 1})
    sig = _sig(ctl)
    assert ctl.submit(sig) is True
    ctl.checkpoint({"v": 2})
    assert ctl.pending == []
    assert ctl.events_named("signal_dropped", "stale_state_version")[0].signal_id == sig.signal_id


def test_signal_before_any_checkpoint_is_stale():
    ctl, clock = _ctl()
    sig = ControlSignal(kind=SignalKind.UPDATE, checkpoint_id="x:cp1", state_version=1,
                        source="v", issued_at=clock())
    assert ctl.submit(sig) is False


def test_mismatched_checkpoint_id_with_same_version_is_rejected():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({"v": 1})
    forged = _sig(ctl, checkpoint_id="other-run:cp1")
    assert ctl.submit(forged) is False


# ---------------------------------------------------------------------------
# 建議而非命令
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("kind,needs_confirm", [
    (SignalKind.QUARANTINE, True), (SignalKind.EARLY_ABORT, True),
    (SignalKind.CONFLICT, False), (SignalKind.UPDATE, False),
])
def test_signals_only_produce_advisory_interventions(kind, needs_confirm):
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    ctl.submit(_sig(ctl, kind=kind, confidence=0.99))
    (iv,) = ctl.adjudicate()
    assert iv.advisory is True
    assert iv.requires_confirmation is needs_confirm
    assert iv.action.startswith(("propose_", "flag_", "incorporate_"))
    # 控制器沒有任何「執行」入口：建議由呼叫端或人決定。
    for name in ("execute", "apply", "abort", "quarantine", "commit"):
        assert not hasattr(ctl, name)


def test_high_confidence_early_abort_is_still_only_a_proposal():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    ctl.submit(_sig(ctl, kind=SignalKind.EARLY_ABORT, confidence=1.0, payload={"why": "x"}))
    (iv,) = ctl.adjudicate()
    assert iv.action == "propose_early_abort" and iv.requires_confirmation
    assert ctl.segment_index == 0  # 片段沒有被控制器自行終止


# ---------------------------------------------------------------------------
# 介入上限、冷卻、信心
# ---------------------------------------------------------------------------
def test_default_max_one_intervention_per_segment():
    ctl, _ = _ctl()
    assert ctl.policy.max_interventions_per_segment == 1
    ctl.begin_segment()
    ctl.checkpoint({})
    s1, s2 = _sig(ctl), _sig(ctl, kind=SignalKind.CONFLICT)
    ctl.submit(s1)
    ctl.submit(s2)
    out = ctl.adjudicate()
    assert [i.signal_id for i in out] == [s1.signal_id]
    # F12（Round 2）：超過額度的有效訊號是「延後」，不是丟棄（原本這裡斷言 signal_dropped，鎖住了錯誤行為）。
    assert ctl.events_named("signal_deferred", "max_interventions")[0].signal_id == s2.signal_id
    assert not ctl.events_named("signal_dropped", "max_interventions")

    ctl.begin_segment()
    ctl.checkpoint({})
    assert [c.signal_id for c in ctl.take_carried()] == [s2.signal_id]
    ctl.submit(_sig(ctl))
    assert len(ctl.adjudicate()) == 1, "下一片段應重新給一次額度（cooldown 預設 0）"


def test_cooldown_segments_blocks_restart_oscillation():
    ctl, _ = _ctl(policy=InterventionPolicy(max_interventions_per_segment=1, cooldown_segments=1))
    outcomes = []
    for _ in range(4):
        ctl.begin_segment()
        ctl.checkpoint({})
        ctl.submit(_sig(ctl, kind=SignalKind.EARLY_ABORT))
        outcomes.append(len(ctl.adjudicate()))
    assert outcomes == [1, 0, 1, 0]
    # F12（Round 2）：冷卻中的訊號延後（signal_deferred），狀態前進後交還呼叫端（signal_carried）。
    assert len(ctl.events_named("signal_deferred", "cooldown")) == 2
    assert not ctl.events_named("signal_dropped", "cooldown")
    assert len(ctl.events_named("signal_carried", "cooldown")) == 1


def test_cooldown_seconds():
    clock = Clock()
    ctl, _ = _ctl(clock=clock, policy=InterventionPolicy(cooldown_seconds=30.0))
    ctl.begin_segment()
    ctl.checkpoint({})
    ctl.submit(_sig(ctl))
    assert len(ctl.adjudicate()) == 1
    clock.advance(10)
    ctl.begin_segment()
    ctl.checkpoint({})
    ctl.submit(_sig(ctl))
    assert ctl.adjudicate() == []
    clock.advance(25)
    ctl.submit(_sig(ctl))
    assert len(ctl.adjudicate()) == 1


def test_min_confidence_rejects_low_confidence_signals():
    ctl, _ = _ctl(policy=InterventionPolicy(min_confidence=0.7))
    ctl.begin_segment()
    ctl.checkpoint({})
    ctl.submit(_sig(ctl, confidence=0.4))
    ctl.submit(_sig(ctl, confidence=None))
    assert ctl.adjudicate() == []
    assert len(ctl.events_named("signal_rejected", "below_confidence")) == 2


def test_accept_rule_rejection_is_logged_and_does_not_consume_quota():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    bad, good = _sig(ctl, payload={"valid": False}), _sig(ctl, payload={"valid": True})
    ctl.submit(bad)
    ctl.submit(good)
    out = ctl.adjudicate(accept=lambda s: s.payload["valid"])
    assert [i.signal_id for i in out] == [good.signal_id]
    assert ctl.events_named("signal_rejected", "rejected_by_rule")[0].signal_id == bad.signal_id


def test_invalid_policy_and_delivery_mode():
    with pytest.raises(ValueError):
        InterventionPolicy(max_interventions_per_segment=-1)
    with pytest.raises(ValueError):
        InterventionPolicy(cooldown_segments=-1)
    with pytest.raises(ValueError):
        Track1Controller(delivery="sometime")
    with pytest.raises(TypeError):
        _ctl()[0].submit({"kind": "update"})


# ---------------------------------------------------------------------------
# 研究文件 §6：遲到／更正／過期的反證
# ---------------------------------------------------------------------------
def test_late_counterevidence_after_state_advanced_is_not_injected():
    ctl, clock = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({"hyp": "H1"})
    late = _sig(ctl, payload={"counterexample": "C1"})  # 針對 v1 計算的反證
    clock.advance(5)
    ctl.checkpoint({"hyp": "H1'"})                      # 生成端已前進到 v2
    clock.advance(1)
    assert ctl.submit(late) is False                    # 反證到得太晚
    assert ctl.adjudicate() == [] and ctl.delivered == []
    assert ctl.events_named("signal_dropped", "stale_state_version")


def test_corrected_counterevidence_replaces_pending_one():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    first = _sig(ctl, payload={"counterexample": "wrong table row"})
    ctl.submit(first)
    fixed = _sig(ctl, payload={"counterexample": "corrected row"}, corrects=first.signal_id)
    ctl.submit(fixed)
    (iv,) = ctl.adjudicate()
    assert iv.signal_id == fixed.signal_id
    assert iv.payload["counterexample"] == "corrected row"
    assert ctl.events_named("signal_corrected", "replaced")[0].signal_id == first.signal_id


def test_retracted_counterevidence_produces_no_intervention():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    first = _sig(ctl)
    ctl.submit(first)
    ctl.submit(_sig(ctl, corrects=first.signal_id, retract=True))
    assert ctl.adjudicate() == []
    assert ctl.events_named("signal_corrected", "retracted")


def test_correction_of_already_applied_signal_is_surfaced_not_silently_rewritten():
    ctl, _ = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    first = _sig(ctl)
    ctl.submit(first)
    assert len(ctl.adjudicate()) == 1
    ctl.submit(_sig(ctl, corrects=first.signal_id, retract=True))
    ev = ctl.events_named("applied_signal_corrected", "retracted")
    assert ev and ev[0].signal_id == first.signal_id
    assert [i.signal_id for i in ctl.delivered] == [first.signal_id]  # 已交付的不會消失


def test_retraction_cancels_a_held_delayed_intervention():
    ctl, _ = _ctl(delivery=DELIVERY_DELAYED)
    ctl.begin_segment()
    ctl.checkpoint({})
    first = _sig(ctl)
    ctl.submit(first)
    assert ctl.adjudicate() == []
    ctl.submit(_sig(ctl, corrects=first.signal_id, retract=True))
    assert ctl.end_segment() == []


def test_expired_counterevidence_is_dropped_at_submit_and_at_adjudication():
    ctl, clock = _ctl()
    ctl.begin_segment()
    ctl.checkpoint({})
    assert ctl.submit(_sig(ctl, expires_at=clock() - 1)) is False
    soon = _sig(ctl, expires_at=clock() + 5)
    assert ctl.submit(soon) is True
    clock.advance(10)
    assert ctl.adjudicate() == []
    reasons = [e.reason for e in ctl.events_named("signal_dropped")]
    assert reasons == ["expired", "expired"]


def test_delayed_delivery_is_voided_if_state_advanced_before_segment_end():
    ctl, _ = _ctl(delivery=DELIVERY_DELAYED)
    ctl.begin_segment()
    ctl.checkpoint({"v": 1})
    ctl.submit(_sig(ctl))
    assert ctl.adjudicate() == []
    ctl.checkpoint({"v": 2})
    assert ctl.end_segment() == []
    assert ctl.events_named("intervention_dropped", "stale_on_delivery")


def test_immediate_and_delayed_take_same_decisions_only_timing_differs():
    def run(mode):
        clock = Clock()
        ctl = Track1Controller(run_key="t", delivery=mode, clock=clock)
        ctl.begin_segment()
        ctl.checkpoint({"hyp": "H"})
        sigs = [_sig(ctl, kind=SignalKind.QUARANTINE, confidence=0.9),
                _sig(ctl, kind=SignalKind.UPDATE, confidence=0.8)]
        for s in sigs:
            ctl.submit(s)
        clock.advance(2)
        at_check = ctl.adjudicate()
        clock.advance(30)
        at_end = ctl.end_segment()
        return at_check, at_end

    imm_check, imm_end = run(DELIVERY_IMMEDIATE)
    del_check, del_end = run(DELIVERY_DELAYED)
    assert len(imm_check) == 1 and imm_end == []
    assert del_check == [] and len(del_end) == 1
    assert (imm_check[0].kind, imm_check[0].action) == (del_end[0].kind, del_end[0].action)
    assert imm_check[0].delivered_at == 1002.0 and del_end[0].delivered_at == 1032.0


# ---------------------------------------------------------------------------
# 預算與成本帳本
# ---------------------------------------------------------------------------
def test_ledger_counts_cancelled_billed_restart_and_prefill_tokens():
    led = CostLedger()
    led.record("inference", 1000, 0.01)
    led.record("cancelled_billed", 400, 0.004, label="aborted after checkpoint")
    led.record("restart", 900, 0.009)
    led.record("prefill", 300, 0.001, cached_tokens=200)
    led.record("verification", 100, 0.0005)
    s = led.summary()
    assert s["total_tokens"] == 2700, "取消已計費的 token 不得視為零"
    assert s["cancelled_billed_tokens"] == 400
    assert s["prefill_tokens"] == 300 and s["cached_tokens"] == 200
    assert s["restart_count"] == 1
    assert s["cost_complete"] is True and s["total_usd"] == pytest.approx(0.0245)
    with pytest.raises(ValueError):
        led.record("free_lunch", 1)


def test_unknown_price_marks_cost_incomplete():
    led = CostLedger()
    led.record("inference", 10, None)
    assert led.cost_complete is False and led.total_usd == 0.0


def test_token_budget_hard_stop_is_sticky():
    b = Budget(max_tokens=1000)
    assert b.authorize(600)
    b.record("inference", 600, 0.0)
    assert b.authorize(400)
    assert not b.authorize(401)
    assert b.halted and b.halt_reason == "token_budget"
    assert not b.authorize(0), "硬停後不得自動解除"
    with pytest.raises(BudgetExceeded):
        b.require(1)
    # 已發生的花費照記（例如取消前已計費），不會被拒絕。
    b.record("cancelled_billed", 50, 0.0)
    assert b.ledger.total_tokens == 650


def test_usd_budget_and_unknown_cost():
    b = Budget(max_usd=0.05)
    assert b.authorize(est_usd=0.05)
    b.record("inference", 100, 0.05)
    assert not b.authorize(est_usd=0.0001)

    unknown = Budget(max_usd=1.0)
    unknown.record("inference", 100, None)
    assert unknown.halted and unknown.halt_reason == "usd_budget_unknown_cost"


def test_spend_that_crosses_the_limit_halts_future_calls():
    b = Budget(max_tokens=100)
    b.record("inference", 150, 0.0)  # 估計失準，實際超過
    assert b.halted and b.remaining_tokens == 0
    assert not b.authorize(1)


def test_budget_requires_a_limit():
    with pytest.raises(ValueError):
        Budget()
    with pytest.raises(ValueError):
        Budget(max_tokens=-1)


def test_controller_stops_intervening_when_budget_halted():
    budget = Budget(max_tokens=10)
    ctl, _ = _ctl(budget=budget)
    ctl.begin_segment()
    ctl.checkpoint({})
    budget.record("inference", 50, 0.0)
    ctl.submit(_sig(ctl))
    assert ctl.adjudicate() == []
    assert ctl.events_named("signal_dropped", "budget_halted")


# ---------------------------------------------------------------------------
# 純 Python 邊界
# ---------------------------------------------------------------------------
def test_orchestration_package_imports_no_web_or_network_modules():
    forbidden = {"flask", "requests", "httpx", "socket", "urllib", "openai", "google",
                 "sqlite3", "subprocess", "app.llm_service"}
    root = Path(__file__).resolve().parents[2] / "app" / "orchestration"
    files = sorted(root.glob("*.py"))
    assert files
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            for name in names:
                assert not any(name == f or name.startswith(f + ".") for f in forbidden), \
                    f"{path.name} imports {name}"
