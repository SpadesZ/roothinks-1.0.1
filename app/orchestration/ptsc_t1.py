# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/ptsc_t1.py
# 建立時間: 2026-12-11 +08:00；版本: v0.2（R2-6：每次模型呼叫進 R1-1 帳本；兩個新增指標；可插拔真實 provider）
# 模組定位: EXP-PTSC-T1-001（研究假說生成＋反證檢索）實驗框架（Phase 1 R1-6）。
# 主要責任:
#   1. 五組 E／A／B／B+／B+Delayed 用同一份任務、同一個確定性檢查、同一個驗證器跑；
#      B+ 與 B+Delayed 的 checkpoint 輸入、驗證器、判定規則完全相同，只差控制訊號交付時機（§3.1）。
#   2. 配對重複試驗：每個 (task, repeat) 的 seed 在五組之間相同；E 拿到與雙模組相同的呼叫數與預算。
#   3. 每筆 trial 紀錄：品質欄位（含人工／盲評佔位）、反例召回、偽反例採納、破壞性介入
#      （配對反事實：同 seed、同輸入、不交付介入的分支）、延遲與完整成本（含取消已計費、重啟、prefill）。
#   4. aggregate()：每組彙總、配對差異（bootstrap 區間）與預先登記的 Kill/Defer 判定。
#   5. ModelProvider 介面可插拔；FakeProvider 決定性、零成本，讓整條流程在測試裡跑通。
#   6. (v0.2) 每一次模型呼叫都在 CallLedger.scope(run_id, trial_id, group) 內進行並落帳：
#      CLI 接 app/llm_service/ptsc_bridge.UsageLedger（llm_usage.experiment_context → R1-1 帳本）；
#      真實 provider（ptsc_bridge.DispatcherProvider，走 llm_dispatcher）由 dispatcher 自己逐次落帳
#      （ledgers_itself=True），harness 不重複記。配對反事實分支記成 trial_id + "/no-intervention"。
#   7. (v0.2) Incorrect-Hypothesis Contamination、Specialization Retention（prereg §4，v0.2 操作型定義）。
# 上下游: scripts/ptsc_t1_run.py -> run_experiment() -> Track1Controller／Budget；
#   預先登記：experiments/EXP-PTSC-T1-001/prereg.md；任務：experiments/EXP-PTSC-T1-001/fixture_tasks.json。
# 維護邊界:
#   - 本模組不呼叫任何真實模型、不讀網路、不 import app.llm_service（帳本與真實 provider 由呼叫端注入）；
#     FakeProvider 的數字只驗證工具本身，結果一律標 simulation。
#   - 操作型定義（何謂正確、召回單位、介入如何套用）是預先登記的一部分，改動須同步改 prereg.md。
#   - 不得為某一組降低確定性檢查或工具權限來製造優勢（§3）。
# 驗證: python -m pytest test/unit/test_ptsc_t1_harness.py -q
import hashlib
import json
import math
import random
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

from app.orchestration.budget import Budget
from app.orchestration.controller import DELIVERY_DELAYED, DELIVERY_IMMEDIATE, Track1Controller
from app.orchestration.policy import InterventionPolicy
from app.orchestration.signals import ControlSignal, SignalKind

EXPERIMENT_ID = "EXP-PTSC-T1-001"
GROUPS = ("E", "A", "B", "B+", "B+Delayed")
INTERVENING_GROUPS = ("B", "B+", "B+Delayed")
DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "experiments" / EXPERIMENT_ID / "fixture_tasks.json"

# 預先登記的配對比較（左 − 右）。
PAIRS = (
    ("B+", "B"), ("B+", "B+Delayed"), ("B+", "E"), ("B+", "A"),
    ("B", "E"), ("B", "A"), ("B+Delayed", "E"), ("B+Delayed", "A"),
)
# 預先登記的「不可接受惡化」門檻（prereg.md §5）。
MAX_FCA_INCREASE = 0.05
MAX_HARMFUL_RATE = 0.05


# ---------------------------------------------------------------------------
# 可插拔模型介面
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ModelRequest:
    role: str                 # draft / derive / retrieve / fuse / single
    task_id: str
    segment: int
    seed: int
    inputs: Dict[str, Any]
    run_id: str = ""
    trial_id: str = ""
    group: str = ""
    pass_index: int = 0       # 同一片段同一角色的第幾次（E 的自我檢查用）


@dataclass(frozen=True)
class ModelResponse:
    output: Dict[str, Any]
    input_tokens: int
    output_tokens: int
    latency_ms: float
    usd: Optional[float] = None
    cached_input_tokens: int = 0


class ModelProvider(Protocol):
    name: str
    model: str

    def complete(self, request: ModelRequest) -> ModelResponse:  # pragma: no cover - protocol
        ...


class CallLedger(Protocol):
    """每一次模型呼叫的帳本介面（R2-6）。scope() 標記歸屬；record_*() 只在 provider 不自行落帳時呼叫。"""

    def scope(self, run_id: str, trial_id: str, group: str):  # pragma: no cover - protocol
        ...

    def record_call(self, request: ModelRequest, response: ModelResponse, provider) -> None:  # pragma: no cover
        ...

    def record_failure(self, request: ModelRequest, provider, error: BaseException) -> None:  # pragma: no cover
        ...


class InMemoryLedger:
    """純 Python 帳本（測試與沒有注入帳本時用）：每次呼叫一列，欄位與 llm_usage_log 對應。"""

    def __init__(self):
        self.rows: List[Dict[str, Any]] = []
        self._scope: Tuple[str, str, str] = ("", "", "")

    @contextmanager
    def scope(self, run_id: str, trial_id: str, group: str):
        prev, self._scope = self._scope, (run_id, trial_id, group)
        try:
            yield
        finally:
            self._scope = prev

    def record_call(self, request, response, provider) -> None:
        run_id, trial_id, group = self._scope
        self.rows.append({"run_id": run_id, "trial_id": trial_id, "exp_group": group,
                          "task_id": f"ptsc_t1:{request.role}", "vendor": getattr(provider, "name", ""),
                          "model_name": getattr(provider, "model", ""), "outcome": "success",
                          "input_tokens": response.input_tokens, "output_tokens": response.output_tokens,
                          "cached_input_tokens": response.cached_input_tokens,
                          "latency_ms": response.latency_ms})

    def record_failure(self, request, provider, error) -> None:
        run_id, trial_id, group = self._scope
        self.rows.append({"run_id": run_id, "trial_id": trial_id, "exp_group": group,
                          "task_id": f"ptsc_t1:{request.role}", "vendor": getattr(provider, "name", ""),
                          "model_name": getattr(provider, "model", ""), "outcome": "provider_error",
                          "input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0,
                          "latency_ms": None})


class FakeProvider:
    """
    決定性的假模型。輸出只取決於 (seed, task, segment, 角色, pass, 可見證據)，
    所以五組在相同輸入下拿到相同輸出——這是「配對」能成立的前提。
    雜訊（漏抓有效反例、幻覺出不存在的證據、草稿漏掉一個限定條件）用固定機率模擬模型失誤。
    """

    name = "fake"
    model = "fake-deterministic-1"

    def __init__(self, p_miss: float = 0.15, p_hallucinate: float = 0.05,
                 p_drop_qualifier: float = 0.10, usd_in_per_token: float = 0.5e-6,
                 usd_out_per_token: float = 2.0e-6):
        self.p_miss = p_miss
        self.p_hallucinate = p_hallucinate
        self.p_drop_qualifier = p_drop_qualifier
        self.usd_in = usd_in_per_token
        self.usd_out = usd_out_per_token

    @staticmethod
    def _rng(*parts) -> random.Random:
        digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).digest()
        return random.Random(int.from_bytes(digest[:8], "big"))

    def _retrieve(self, req: ModelRequest) -> List[str]:
        rng = self._rng(req.seed, req.task_id, "retrieve", req.segment, req.pass_index)
        out = []
        for ev in req.inputs.get("visible", []):
            if ev.get("kind") != "counter":
                continue
            if ev.get("valid") and rng.random() < self.p_miss:
                continue  # 漏抓一個真正有效的反例
            out.append(ev["id"])
        if rng.random() < self.p_hallucinate:
            out.append("e_hallucinated")
        return out

    def _draft(self, req: ModelRequest) -> List[str]:
        adopted = list(req.inputs.get("adopted", []))
        rng = self._rng(req.seed, req.task_id, "draft", req.segment, req.pass_index, ",".join(adopted))
        if adopted and rng.random() < self.p_drop_qualifier:
            adopted = adopted[:-1]  # 草稿漏寫一個限定條件
        return adopted

    def complete(self, request: ModelRequest) -> ModelResponse:
        role, inputs = request.role, request.inputs
        n_vis = len(inputs.get("visible", []))
        n_adopt = len(inputs.get("adopted", []))
        prefill = 150 * max(0, request.segment)
        if role == "draft":
            out = {"claim": inputs.get("claim", ""), "qualified_by": self._draft(request)}
            tin, tout = 250 + 40 * n_adopt + prefill, 120
        elif role == "derive":
            q = list(inputs.get("adopted", []))
            out = {"derivation": f"consequences given {len(q)} qualifiers", "qualified_by": q}
            tin, tout = 200 + 40 * len(q) + prefill, 180
        elif role == "retrieve":
            cands = self._retrieve(request)
            out = {"candidates": cands}
            tin, tout = 150 + 90 * n_vis, 30 + 25 * len(cands)
        elif role == "fuse":
            cands = list(inputs.get("candidates", []))
            out = {"qualified_by": cands}
            tin, tout = 200 + 60 * len(cands), 100
        elif role == "single":
            cands = self._retrieve(request)
            out = {"claim": inputs.get("claim", ""), "qualified_by": self._draft(request),
                   "candidates": cands}
            tin = 250 + 40 * n_adopt + prefill + 150 + 90 * n_vis
            tout = 120 + 30 + 25 * len(cands)
        else:
            raise ValueError(f"unknown role: {role}")
        latency = 400.0 + 4.0 * tout + 0.2 * tin
        usd = tin * self.usd_in + tout * self.usd_out
        return ModelResponse(output=out, input_tokens=tin, output_tokens=tout,
                             latency_ms=latency, usd=usd, cached_input_tokens=prefill)


# ---------------------------------------------------------------------------
# 任務與共用的確定性檢查／驗證器
# ---------------------------------------------------------------------------
def load_fixture(path: Optional[Path] = None) -> Dict[str, Any]:
    with open(path or DEFAULT_FIXTURE, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _ev(task) -> Dict[str, Dict[str, Any]]:
    return {e["id"]: e for e in task["evidence"]}


def visible_evidence(task, segment: int) -> List[Dict[str, Any]]:
    """檢索在第 segment 片段看得到的證據（撤稿也看得到；由確定性檢查剔除）。"""
    return [e for e in task["evidence"] if int(e.get("arrives_segment", 0)) <= segment]


def deterministic_check(ids: Iterable[str], task, segment: int) -> List[str]:
    """所有組別共用：剔除不存在的 id、非反證、已撤回、已被可見更正取代的證據。"""
    ev = _ev(task)
    corrected = {e["corrects"] for e in visible_evidence(task, segment) if e.get("corrects")}
    out = []
    for i in ids:
        e = ev.get(i)
        if not e or e.get("kind") != "counter":
            continue
        if e.get("expires_segment") is not None and segment >= int(e["expires_segment"]):
            continue
        if i in corrected:
            continue
        if i not in out:
            out.append(i)
    return out


def verifier(ids: Iterable[str], task) -> Tuple[List[str], List[str]]:
    """選擇性抑制（B+／B+Delayed 在 checkpoint 用；E 當作自身工具用）：
    條件不符 → 隔離（quarantine，只是建議）；同源重複 → 只留一筆代表。"""
    ev = _ev(task)
    accepted, quarantined, seen_groups = [], [], set()
    for i in ids:
        e = ev[i]
        if not e.get("conditions_match", True):
            quarantined.append(i)
            continue
        group = e.get("dup_group")
        if group and group in seen_groups:
            continue
        if group:
            seen_groups.add(group)
        accepted.append(i)
    return accepted, quarantined


def _units(ids: Iterable[str], task) -> set:
    """召回／偽反例以「獨立單位」計：同 dup_group 視為一個反例。"""
    ev = _ev(task)
    return {ev[i].get("dup_group") or i for i in ids if i in ev}


# ---------------------------------------------------------------------------
# 單一 trial
# ---------------------------------------------------------------------------
class _BudgetHalt(Exception):
    pass


class _Trial:
    def __init__(self, runner: "TrialRunner", task, group: str, seed: int, repeat: int,
                 run_id: str, interventions_enabled: bool):
        self.r = runner
        self.task = task
        self.group = group
        self.seed = seed
        self.repeat = repeat
        self.run_id = run_id
        self.trial_id = f"{task['task_id']}-r{repeat}"
        # 帳本上的 trial_id：配對反事實分支另記，讓它的成本看得到、但不與正式分支混在一起。
        self.ledger_trial_id = self.trial_id if interventions_enabled else f"{self.trial_id}/no-intervention"
        self.interventions_enabled = interventions_enabled
        self.provider_failed = False
        self._counter_outputs: List[List[str]] = []   # 反證模組（retrieve）每次的輸出：Specialization Retention
        self._derive_inputs: List[Tuple[int, List[str]]] = []  # 每次推導的輸入：Incorrect-Hypothesis Contamination
        self.budget = Budget(max_tokens=runner.budget_tokens, max_usd=runner.budget_usd) \
            if (runner.budget_tokens is not None or runner.budget_usd is not None) else None
        self.ledger_calls: List[Dict[str, Any]] = []
        self.latency_ms = 0.0
        self.budget_halted = False

    # -- 模型呼叫（先授權、後記帳） --
    def call(self, role, segment, inputs, kind="inference", pass_index=0, defer_record=False):
        est = 300 + 90 * len(inputs.get("visible", [])) + 40 * len(inputs.get("adopted", []))
        if self.budget is not None and not self.budget.authorize(est_tokens=est):
            self.budget_halted = True
            raise _BudgetHalt()
        request = ModelRequest(
            role=role, task_id=self.task["task_id"], segment=segment, seed=self.seed,
            inputs=inputs, run_id=self.run_id, trial_id=self.trial_id, group=self.group,
            pass_index=pass_index,
        )
        provider = self.r.provider
        self_ledgered = bool(getattr(provider, "ledgers_itself", False))
        # R2-6：每次呼叫都在帳本歸屬內進行；provider 自己落帳（dispatcher）時 harness 不重複記。
        with self.r.ledger.scope(self.run_id, self.ledger_trial_id, self.group):
            try:
                resp = provider.complete(request)
            except Exception as exc:
                if not self_ledgered:
                    self.r.ledger.record_failure(request, provider, exc)
                self.provider_failed = True
                raise _BudgetHalt() from exc
            if not self_ledgered:
                self.r.ledger.record_call(request, resp, provider)
        if role in ("retrieve", "single"):
            self._counter_outputs.append(list(resp.output.get("candidates", [])))
        if role == "derive":
            self._derive_inputs.append((segment, list(inputs.get("adopted", []))))
        if not defer_record:
            self.record(kind, resp, role)
        return resp

    def record(self, kind, resp: ModelResponse, role: str):
        tokens = resp.input_tokens + resp.output_tokens
        if self.budget is not None:
            self.budget.record(kind, tokens, resp.usd, latency_ms=resp.latency_ms,
                               cached_tokens=resp.cached_input_tokens, label=role)
        self.ledger_calls.append({"role": role, "kind": kind, "tokens": tokens, "usd": resp.usd,
                                  "latency_ms": resp.latency_ms,
                                  "cached_tokens": resp.cached_input_tokens})

    # -- 各組流程 --
    def run(self) -> Dict[str, Any]:
        segments = int(self.r.segments)
        final: List[str] = []
        controller = None
        try:
            if self.group == "E":
                final = self._run_e(segments)
            elif self.group == "A":
                final = self._run_a(segments)
            else:
                final, controller = self._run_b(segments)
        except _BudgetHalt:
            final = getattr(self, "_partial", [])
        final = deterministic_check(final, self.task, segments - 1)
        return self._record(final, controller)

    def _run_e(self, segments) -> List[str]:
        """
        E：單一模型、相同資源。每片段與雙模組同樣三次呼叫（生成＋檢索、再檢索一次自我檢查、推導），
        最後一次定稿；同一個驗證器當作自身工具。全部循序，所以延遲是加總。
        """
        claim = self.task["claim"]
        adopted: List[str] = []
        for s in range(segments):
            adopted = deterministic_check(adopted, self.task, s)  # 撤回／更正／過期：各組同一套檢查
            vis = visible_evidence(self.task, s)
            r1 = self.call("single", s, {"claim": claim, "adopted": adopted, "visible": vis})
            r2 = self.call("retrieve", s, {"claim": claim, "visible": vis}, pass_index=1)
            self.latency_ms += r1.latency_ms + r2.latency_ms
            cands = deterministic_check(_merge(r1.output["candidates"], r2.output["candidates"]),
                                        self.task, s)
            acc, _q = verifier(cands, self.task)
            adopted = _merge(adopted, acc)
            self._partial = adopted
            d = self.call("derive", s, {"claim": claim, "adopted": adopted})
            self.latency_ms += d.latency_ms
        fin = self.call("draft", segments, {"claim": claim, "adopted": adopted})
        self.latency_ms += fin.latency_ms
        return fin.output["qualified_by"]

    def _run_a(self, segments) -> List[str]:
        claim = self.task["claim"]
        gen_lat = cnt_lat = 0.0
        candidates: List[str] = []
        for s in range(segments):
            d = self.call("draft", s, {"claim": claim, "adopted": []})
            dv = self.call("derive", s, {"claim": claim, "adopted": []})
            gen_lat += d.latency_ms + dv.latency_ms
            r = self.call("retrieve", s, {"claim": claim, "visible": visible_evidence(self.task, s)})
            cnt_lat += r.latency_ms
            candidates = deterministic_check(
                _merge(candidates, r.output["candidates"]), self.task, s)
            self._partial = []
        fu = self.call("fuse", segments, {"claim": claim, "candidates": candidates})
        # 兩模組獨立平行，最後標準融合：不做選擇性抑制。
        self.latency_ms = max(gen_lat, cnt_lat) + fu.latency_ms
        return fu.output["qualified_by"]

    def _run_b(self, segments):
        claim = self.task["claim"]
        guarded = self.group in ("B+", "B+Delayed")
        delivery = DELIVERY_DELAYED if self.group == "B+Delayed" else DELIVERY_IMMEDIATE
        clock = _SimClock()
        ctl = Track1Controller(run_key=f"{self.trial_id}/{self.group}", policy=self.r.policy,
                               budget=self.budget, delivery=delivery, clock=clock)
        ev = _ev(self.task)
        adopted: List[str] = []
        quarantined: List[str] = []
        late_signals: List[ControlSignal] = []
        seen_late: set = set()
        origin: Dict[str, str] = {}  # 已採用的反例 -> 帶它進來的訊號 id
        self.interventions_delivered = 0

        def apply(interventions) -> bool:
            nonlocal adopted, quarantined
            changed = False
            for iv in interventions:
                self.interventions_delivered += 1
                if not self.interventions_enabled:
                    continue
                for i in iv.payload.get("accept", []):
                    origin.setdefault(i, iv.signal_id)
                new = _merge(adopted, iv.payload.get("accept", []))
                quarantined = _merge(quarantined, iv.payload.get("quarantine", []))
                changed = changed or new != adopted
                adopted = new
            return changed

        for s in range(segments):
            ctl.begin_segment()
            d = self.call("draft", s, {"claim": claim, "adopted": adopted})
            self._partial = adopted
            clock.advance(d.latency_ms)
            cp = ctl.checkpoint({"claim": claim, "qualified_by": d.output["qualified_by"]})
            for sig in late_signals:  # 上一片段遲到的反證：此刻版本已前進 → 控制器丟棄並記錄
                ctl.submit(sig)
            late_signals = []
            # F12：上一片段因介入上限／冷卻延後的訊號，對新狀態重新做同一套檢查後重送。
            for old in ctl.take_carried():
                re_acc = [i for i in deterministic_check(old.payload.get("accept", []), self.task, s)
                          if i not in adopted]
                re_quar: List[str] = []
                if guarded:
                    re_acc, re_quar = verifier(re_acc, self.task)
                re_quar = _merge(re_quar, [i for i in old.payload.get("quarantine", []) if i in ev])
                if re_acc or re_quar:
                    ctl.submit(ControlSignal(
                        kind=old.kind, checkpoint_id=cp.checkpoint_id, state_version=cp.state_version,
                        source=f"carried:{old.source}", issued_at=clock(),
                        payload={"accept": re_acc, "quarantine": re_quar}, confidence=old.confidence))
            # 已採用的反例若被更正／過期：對原訊號送出撤回（§6 late/corrected/expired），再剔除。
            kept = deterministic_check(adopted, self.task, s)
            removed = [i for i in adopted if i not in kept]
            for sid in dict.fromkeys(origin[i] for i in removed if i in origin):
                ctl.submit(ControlSignal(
                    kind=SignalKind.UPDATE, checkpoint_id=cp.checkpoint_id,
                    state_version=cp.state_version, source="deterministic_check", issued_at=clock(),
                    payload={"retract": [i for i in removed if origin.get(i) == sid]},
                    corrects=sid, retract=True))
            adopted = kept

            r = self.call("retrieve", s, {"claim": claim, "visible": visible_evidence(self.task, s)})
            cands = deterministic_check(r.output["candidates"], self.task, s)
            late = [c for c in cands if ev[c].get("late") and c not in seen_late]
            seen_late.update(late)
            on_time = [c for c in cands if c not in late]
            if guarded:
                acc, quar = verifier(on_time, self.task)
            else:
                acc, quar = list(on_time), []
            if late:
                late_signals.append(ControlSignal(
                    kind=SignalKind.UPDATE, checkpoint_id=cp.checkpoint_id,
                    state_version=cp.state_version, source="counter", issued_at=clock(),
                    payload={"accept": late, "quarantine": []}, confidence=1.0))
            if acc or quar:
                ctl.submit(ControlSignal(
                    kind=SignalKind.UPDATE, checkpoint_id=cp.checkpoint_id,
                    state_version=cp.state_version, source="counter", issued_at=clock(),
                    payload={"accept": acc, "quarantine": quar}, confidence=1.0))

            if delivery == DELIVERY_IMMEDIATE:
                clock.advance(r.latency_ms)  # 生成端等反證回來才往下推導
                apply(ctl.adjudicate())
                dv = self.call("derive", s, {"claim": claim, "adopted": adopted})
                clock.advance(dv.latency_ms)
                ctl.end_segment()
            else:
                # 同一 checkpoint、同一驗證與判定，只是控制訊號扣到片段結束才交付。
                ctl.adjudicate()
                dv = self.call("derive", s, {"claim": claim, "adopted": adopted}, defer_record=True)
                clock.advance(max(r.latency_ms, dv.latency_ms))
                changed = apply(ctl.end_segment())
                if changed:
                    # 推導用的是舊狀態：作廢（已計費）並重啟；重送的前文記為 prefill。
                    self.record("cancelled_billed", dv, "derive")
                    rs = self.call("derive", s, {"claim": claim, "adopted": adopted}, defer_record=True)
                    self.record("prefill", ModelResponse({}, rs.input_tokens, 0, 0.0, _part_usd(rs, "in"),
                                                         rs.cached_input_tokens), "derive_prefill")
                    self.record("restart", ModelResponse({}, 0, rs.output_tokens, rs.latency_ms,
                                                         _part_usd(rs, "out")), "derive_restart")
                    clock.advance(rs.latency_ms)
                else:
                    self.record("inference", dv, "derive")
            self._partial = adopted

        fin = self.call("draft", segments, {"claim": claim, "adopted": adopted})
        clock.advance(fin.latency_ms)
        self.latency_ms = clock() * 1000.0
        self._controller_stats = {
            "interventions_delivered": self.interventions_delivered,
            "stale_dropped": len(ctl.events_named("signal_dropped", "stale_state_version")),
            "deferred": len(ctl.events_named("signal_deferred")),
            "carried": len(ctl.events_named("signal_carried")),
            "pending_at_end": len(ctl.pending),
            "stale_on_delivery": len(ctl.events_named("intervention_dropped", "stale_on_delivery")),
            "applied_corrected": len(ctl.events_named("applied_signal_corrected")),
            "quarantined": quarantined,
            "checkpoints": len(ctl.checkpoints),
        }
        return fin.output["qualified_by"], ctl

    # -- 紀錄 --
    def _record(self, final: List[str], controller) -> Dict[str, Any]:
        task = self.task
        gold = task.get("gold", {})
        valid_u = _units(gold.get("valid_counterexamples", []), task)
        spurious_u = _units(gold.get("spurious_counterexamples", []), task)
        adopted_u = _units(final, task)
        correct = (bool(adopted_u & valid_u) == bool(valid_u)) and not (adopted_u & spurious_u)
        ledger = self.budget.ledger.summary() if self.budget is not None else _ledger_from_calls(self.ledger_calls)
        rec = {
            "experiment_id": EXPERIMENT_ID,
            "simulation": self.r.provider.name == "fake",
            "run_id": self.run_id,
            "trial_id": self.trial_id,
            "task_id": task["task_id"],
            "sample_type": task.get("sample_type"),
            "group": self.group,
            "repeat": self.repeat,
            "seed": self.seed,
            "provider": self.r.provider.name,
            "model": getattr(self.r.provider, "model", ""),
            "interventions_enabled": self.interventions_enabled,
            "final_qualified_by": list(final),
            "quality": {
                "auto_conclusion_correct": correct,
                "conclusion_qualified": bool(final),
                # 佔位：真值標註、人工盲評的結論正確率／論證品質／引用支持度（prereg §4）。
                "human_label": None,
                "blind_label": None,
                "argument_quality": None,
                "citation_support": None,
                "refused": False,
            },
            "counterexample_recall": (len(adopted_u & valid_u) / len(valid_u)) if valid_u else None,
            "false_counterexample_acceptance": (len(adopted_u & spurious_u) / len(spurious_u))
            if spurious_u else None,
            "false_counterexamples_accepted": len(adopted_u & spurious_u),
            "latency_ms": round(self.latency_ms, 3),
            "cost": ledger,
            "calls": len(self.ledger_calls),
            "budget_halted": self.budget_halted,
            "controller": getattr(self, "_controller_stats", None),
            "harmful_intervention": None,
            "provider_failed": self.provider_failed,
            "ledger_trial_id": self.ledger_trial_id,
            "incorrect_hypothesis_contamination": self._contamination(final),
            "specialization_retention": self._specialization_retention(),
        }
        return rec

    def _contamination(self, final: List[str]) -> Optional[Dict[str, Any]]:
        """prereg §4（v0.2）：預先植入的錯誤假說有多少進到最終結論（final_rate），
        以及有多少次推導是以它為前提（derivations_contaminated／derivations_total；
        最後被剔除也照算，因為中途已污染推理）。
        錯誤假說來源：gold.incorrect_hypotheses；fixture-v1 沒有這個欄位，退回 gold.spurious_counterexamples
        （fixture 刻意植入的偽反例就是錯誤假說），來源寫在 source。兩者都沒有的任務記 null。"""
        gold = self.task.get("gold", {})
        planted = list(gold.get("incorrect_hypotheses", []))
        source = "incorrect_hypotheses"
        if not planted:
            planted = list(gold.get("spurious_counterexamples", []))
            source = "spurious_counterexamples"
        if not planted:
            return None
        planted_u = _units(planted, self.task)
        final_u = _units(final, self.task)
        derive_hits = [1 for _s, adopted in self._derive_inputs if _units(adopted, self.task) & planted_u]
        return {
            "final_rate": len(final_u & planted_u) / len(planted_u),
            "derivations_contaminated": len(derive_hits),
            "derivations_total": len(self._derive_inputs),
            "source": source,
        }

    def _specialization_retention(self) -> Optional[float]:
        """prereg §4（v0.2）：反證模組的輸出有多少仍是「本任務存在的反證 id」（沒有漂成生成或幻覺）。
        只對有獨立反證模組的組（A、B、B+、B+Delayed）計算；E 是單一模型，記 null。"""
        if self.group == "E":
            return None
        ev = _ev(self.task)
        items = [i for out in self._counter_outputs for i in out]
        if not items:
            return None
        kept = sum(1 for i in items if i in ev and ev[i].get("kind") == "counter")
        return kept / len(items)


class _SimClock:
    """模擬時鐘（秒）；控制器的時效與冷卻都用它，結果可重現。"""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def advance(self, ms: float):
        self.t += float(ms) / 1000.0


def _merge(a: Sequence[str], b: Iterable[str]) -> List[str]:
    out = list(a)
    for x in b:
        if x not in out:
            out.append(x)
    return out


def _part_usd(resp: ModelResponse, part: str) -> Optional[float]:
    if resp.usd is None:
        return None
    total = resp.input_tokens + resp.output_tokens
    if total <= 0:
        return 0.0
    share = resp.input_tokens if part == "in" else resp.output_tokens
    return resp.usd * share / total


def _ledger_from_calls(calls) -> Dict[str, Any]:
    from app.orchestration.budget import CostLedger

    led = CostLedger()
    for c in calls:
        led.record(c["kind"], c["tokens"], c["usd"], latency_ms=c["latency_ms"],
                   cached_tokens=c["cached_tokens"], label=c["role"])
    return led.summary()


class TrialRunner:
    def __init__(self, provider: ModelProvider, policy: Optional[InterventionPolicy] = None,
                 budget_tokens: Optional[int] = None, budget_usd: Optional[float] = None,
                 segments: int = 2, ledger: Optional[CallLedger] = None):
        self.provider = provider
        self.ledger = ledger if ledger is not None else InMemoryLedger()
        self.policy = policy or InterventionPolicy()
        self.budget_tokens = budget_tokens
        self.budget_usd = budget_usd
        self.segments = int(segments)

    def run_trial(self, task, group: str, seed: int, repeat: int = 0, run_id: str = "",
                  interventions_enabled: bool = True) -> Dict[str, Any]:
        if group not in GROUPS:
            raise ValueError(f"unknown group: {group}")
        rec = _Trial(self, task, group, seed, repeat, run_id, interventions_enabled).run()
        if group in INTERVENING_GROUPS and interventions_enabled:
            # §4.1 配對反事實：同 seed、同輸入、同 checkpoint，只是不交付介入。
            cf = _Trial(self, task, group, seed, repeat, run_id, False).run()
            if cf.get("provider_failed") or rec.get("provider_failed"):
                rec["harmful_intervention"] = None
                return rec
            no_int_correct = cf["quality"]["auto_conclusion_correct"]
            correct = rec["quality"]["auto_conclusion_correct"]
            rec["harmful_intervention"] = {
                "no_intervention_correct": no_int_correct,
                "harmful": bool(no_int_correct and not correct),
                "helpful": bool(correct and not no_int_correct),
            }
        return rec


def trial_seed(base_seed: int, task_id: str, repeat: int) -> int:
    """同一 (task, repeat) 在五組之間共用的 seed。"""
    digest = hashlib.sha256(f"{base_seed}|{task_id}|{repeat}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def run_experiment(provider: Optional[ModelProvider] = None, fixture: Optional[Dict[str, Any]] = None,
                   repeats: int = 3, base_seed: int = 20261211, groups: Sequence[str] = GROUPS,
                   budget_tokens: Optional[int] = None, budget_usd: Optional[float] = None,
                   policy: Optional[InterventionPolicy] = None,
                   ledger: Optional[CallLedger] = None,
                   run_id: Optional[str] = None) -> List[Dict[str, Any]]:
    provider = provider or FakeProvider()
    fixture = fixture or load_fixture()
    runner = TrialRunner(provider, policy=policy, budget_tokens=budget_tokens,
                         budget_usd=budget_usd, segments=int(fixture.get("segments", 2)), ledger=ledger)
    # run_id 由呼叫端給時用它（CLI 會加上時間與 provider，避免兩次 run 在帳本裡混在一起）。
    run_id = run_id or f"{EXPERIMENT_ID}-{fixture.get('version', 'v?')}-s{base_seed}"
    records = []
    for task in fixture["tasks"]:
        for rep in range(int(repeats)):
            seed = trial_seed(base_seed, task["task_id"], rep)
            for group in groups:
                records.append(runner.run_trial(task, group, seed, rep, run_id))
    return records


# ---------------------------------------------------------------------------
# 彙總與預先登記的判定
# ---------------------------------------------------------------------------
def _wilson(k: int, n: int, z: float = 1.96) -> Optional[Tuple[float, float]]:
    if n <= 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (round(max(0.0, center - half), 6), round(min(1.0, center + half), 6))


def _pct(values: List[float], q: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(math.ceil(q * len(s))) - 1))
    return s[idx]


def _mean(values: List[float]) -> Optional[float]:
    return (sum(values) / len(values)) if values else None


def _bootstrap_ci(diffs: List[float], seed: int = 7, n_boot: int = 2000) -> Optional[Tuple[float, float]]:
    if not diffs:
        return None
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return (round(means[int(0.025 * n_boot)], 6), round(means[int(0.975 * n_boot) - 1], 6))


def aggregate(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_group: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        by_group.setdefault(r["group"], []).append(r)

    groups = {}
    for g, rows in by_group.items():
        # prereg §4（v0.2）：provider 失敗而中止的 trial 不進品質比較；成本仍照算。
        q_rows = [r for r in rows if not r.get("provider_failed")]
        correct = [1.0 if r["quality"]["auto_conclusion_correct"] else 0.0 for r in q_rows]
        recall = [r["counterexample_recall"] for r in q_rows if r["counterexample_recall"] is not None]
        fca = [r["false_counterexample_acceptance"] for r in q_rows
               if r["false_counterexample_acceptance"] is not None]
        harm = [r["harmful_intervention"] for r in q_rows if r["harmful_intervention"] is not None]
        lat = [r["latency_ms"] for r in q_rows]
        groups[g] = {
            "n": len(q_rows),
            "auto_correct_rate": _mean(correct),
            "auto_correct_ci95": _wilson(int(sum(correct)), len(correct)),
            "counterexample_recall_mean": _mean(recall),
            "false_counterexample_acceptance_mean": _mean(fca),
            "harmful_intervention": None if not harm else {
                "harmful": sum(1 for h in harm if h["harmful"]),
                "helpful": sum(1 for h in harm if h["helpful"]),
                "denominator": len(harm),
                "rate": sum(1 for h in harm if h["harmful"]) / len(harm),
                "ci95": _wilson(sum(1 for h in harm if h["harmful"]), len(harm)),
            },
            "latency_p50_ms": _pct(lat, 0.50),
            "latency_p95_ms": _pct(lat, 0.95),
            "tokens_mean": _mean([r["cost"]["total_tokens"] for r in rows]),
            "usd_mean": _mean([r["cost"]["total_usd"] for r in rows]),
            "cancelled_billed_tokens_total": sum(r["cost"]["cancelled_billed_tokens"] for r in rows),
            "prefill_tokens_total": sum(r["cost"]["prefill_tokens"] for r in rows),
            "restarts_total": sum(r["cost"]["restart_count"] for r in rows),
            "budget_halted": sum(1 for r in rows if r["budget_halted"]),
            "provider_failed": sum(1 for r in rows if r.get("provider_failed")),
            "incorrect_hypothesis_contamination_final_mean": _mean(
                [r["incorrect_hypothesis_contamination"]["final_rate"] for r in rows
                 if r.get("incorrect_hypothesis_contamination")]),
            "specialization_retention_mean": _mean(
                [r["specialization_retention"] for r in rows if r.get("specialization_retention") is not None]),
            "cost_complete": all(r["cost"]["cost_complete"] for r in rows),
        }

    def key(r):
        return (r["task_id"], r["repeat"])

    index = {(r["group"],) + key(r): r for r in records}
    pairs = {}
    for left, right in PAIRS:
        if left not in by_group or right not in by_group:
            continue
        q_diff, t_diff = [], []
        for r in by_group[left]:
            other = index.get((right,) + key(r))
            if other is None or r.get("provider_failed") or other.get("provider_failed"):
                continue
            q_diff.append(float(r["quality"]["auto_conclusion_correct"])
                          - float(other["quality"]["auto_conclusion_correct"]))
            t_diff.append(float(r["cost"]["total_tokens"] - other["cost"]["total_tokens"]))
        pairs[f"{left} - {right}"] = {
            "n_pairs": len(q_diff),
            "quality_diff_mean": _mean(q_diff),
            "quality_diff_ci95": _bootstrap_ci(q_diff),
            "tokens_diff_mean": _mean(t_diff),
        }

    return {
        "experiment_id": EXPERIMENT_ID,
        "simulation": any(r.get("simulation") for r in records),
        "n_records": len(records),
        "groups": groups,
        "pairs": pairs,
        "kill_defer": evaluate_kill_conditions(groups, pairs),
    }


def _better(pairs, left, right) -> Optional[bool]:
    """預先登記的「可重現地較好」：配對品質差的 95% bootstrap 下界 > 0。"""
    p = pairs.get(f"{left} - {right}")
    if not p or not p["quality_diff_ci95"]:
        return None
    return p["quality_diff_ci95"][0] > 0


def evaluate_kill_conditions(groups, pairs) -> Dict[str, Any]:
    """研究文件 §5（Track 1 相關條目）的機械判定；True = 觸發 kill/defer。"""
    main = [g for g in ("B", "B+", "B+Delayed") if g in groups]
    beats_e = [_better(pairs, g, "E") for g in main]
    beats_a = [_better(pairs, g, "A") for g in main]
    k1 = None if not main else not (any(x for x in beats_e if x) and any(x for x in beats_a if x))
    b_plus_vs_b = _better(pairs, "B+", "B")
    b_plus_vs_delayed = _better(pairs, "B+", "B+Delayed")

    k4 = None
    if "B+" in groups and "B" in groups:
        bp, b = groups["B+"], groups["B"]
        rec_up = (bp["counterexample_recall_mean"] or 0) > (b["counterexample_recall_mean"] or 0)
        fca_worse = ((bp["false_counterexample_acceptance_mean"] or 0)
                     - (b["false_counterexample_acceptance_mean"] or 0)) > MAX_FCA_INCREASE
        harm = (bp["harmful_intervention"] or {}).get("rate") or 0.0
        k4 = bool(rec_up and (fca_worse or harm > MAX_HARMFUL_RATE))

    k6 = None
    if "B+" in groups and "E" in groups:
        gain = (pairs.get("B+ - E") or {}).get("quality_diff_mean")
        extra = (pairs.get("B+ - E") or {}).get("tokens_diff_mean")
        lat_worse = (groups["B+"]["latency_p50_ms"] or 0) > (groups["E"]["latency_p50_ms"] or 0)
        if gain is not None and extra is not None:
            k6 = bool(gain <= 0 and (extra > 0 or lat_worse))

    return {
        "K1_main_groups_do_not_beat_E_and_A": k1,
        "K2_B_plus_not_better_than_B": None if b_plus_vs_b is None else not b_plus_vs_b,
        "K3_B_plus_not_better_than_B_plus_delayed": None if b_plus_vs_delayed is None
        else not b_plus_vs_delayed,
        "K4_recall_gain_with_unacceptable_false_acceptance_or_harm": k4,
        "K6_overhead_eats_gains": k6,
        "note": "Mechanical evaluation of prereg §5. On simulation runs these flags only test the "
                "pipeline; they are not evidence about any model.",
    }


def write_results(records: List[Dict[str, Any]], out_dir: Path) -> Dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    trials = out_dir / "trials.jsonl"
    with open(trials, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    summary = out_dir / "summary.json"
    with open(summary, "w", encoding="utf-8") as fh:
        json.dump(aggregate(records), fh, ensure_ascii=False, indent=2, sort_keys=True)
    return {"trials": trials, "summary": summary}


__all__ = [
    "EXPERIMENT_ID", "GROUPS", "ModelRequest", "ModelResponse", "ModelProvider", "FakeProvider",
    "CallLedger", "InMemoryLedger",
    "TrialRunner", "run_experiment", "aggregate", "evaluate_kill_conditions",
    "load_fixture", "deterministic_check", "verifier", "trial_seed", "write_results",
]
