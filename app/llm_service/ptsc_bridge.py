# Roothinks source maintenance contract
# 檔案路徑: app/llm_service/ptsc_bridge.py
# 建立時間: 2026-12-11 +08:00；版本: v1.1（第二輪審查 L2：PTSC 不用回應快取）
# 模組定位: EXP-PTSC-T1-001 harness（app/orchestration/ptsc_t1.py）與 LLM 服務層之間的橋（Round 2 R2-6/F6）。
# 主要責任:
#   1. UsageLedger：harness 的 CallLedger 實作。scope() = llm_usage.experiment_context(run_id, trial_id, group)，
#      record_call()／record_failure() 把每一次模型呼叫寫進 R1-1 的 llm_usage_log（task_id = "ptsc_t1:<role>"）。
#      FakeProvider 的呼叫也落帳，模擬 run 的成本與真實 run 走同一張表、同一個 summarize_run()。
#   2. DispatcherProvider：harness 的「真實 provider」模式。每個角色（draft／retrieve／derive／fuse／single）
#      組成一個 prompt，經 llm_dispatcher.dispatch_task 送到操作者綁定的模型；dispatcher 對每一次 attempt
#      自行落帳（ledgers_itself=True），所以 harness 不重複記。token／成本由同一個 run 的帳本差額算出。
# 上下游: scripts/ptsc_t1_run.py --provider llm 使用；CI 與測試只用假的 dispatch_task，不連任何真實模型。
# 維護邊界:
#   - 證據文字是外部資料：一律以 wrap_untrusted 包裝並附 UNTRUSTED_DATA_RULE（R1-4／R2-3 清單）。
#   - 模型回傳的 id 不在這裡過濾成「已知 id」：harness 的確定性檢查與 Specialization Retention 指標需要看到
#     原樣輸出（包含幻覺 id）；這裡只限制長度與數量，避免一個失控回覆撐爆紀錄。
#   - dispatch_task 以 max_retries=0 呼叫：provider 暫時性錯誤的重試只在 adapter 一層（R1-3）。
#   - dispatch_task 以 use_cache=False 呼叫（v1.1，審查 L2）：配對反事實分支和正式分支的共用前綴
#     prompt 逐字相同；LLM_RESPONSE_CACHE_ENABLED=1 時會變成快取命中，不送出、不落帳，反事實的成本
#     讀成 0、輸出被強制相同。實驗量測一律真的送出。
# 驗證: python -m pytest test/unit/test_ptsc_ledger_and_deferral.py -q
import json
import re
import time
from contextlib import contextmanager
from typing import Any, Callable, Dict, List, Optional

from app.llm_service import llm_usage
from app.llm_service.untrusted import UNTRUSTED_DATA_RULE, wrap_untrusted
from app.orchestration.ptsc_t1 import ModelRequest, ModelResponse

_MAX_IDS = 20
_MAX_ID_LEN = 64


class UsageLedger:
    """把 harness 的每一次模型呼叫寫進 llm_usage_log，欄位帶 run_id／trial_id／exp_group。"""

    @contextmanager
    def scope(self, run_id: str, trial_id: str, group: str):
        with llm_usage.experiment_context(run_id, trial_id, group):
            yield

    def record_call(self, request: ModelRequest, response: ModelResponse, provider) -> None:
        llm_usage.record(
            f"ptsc_t1:{request.role}", getattr(provider, "name", ""), getattr(provider, "model", ""),
            {"input_tokens": int(response.input_tokens), "output_tokens": int(response.output_tokens),
             "cached_input_tokens": int(response.cached_input_tokens)},
            outcome=llm_usage.OUTCOME_SUCCESS,
            latency_ms=int(response.latency_ms or 0),
        )

    def record_failure(self, request: ModelRequest, provider, error: BaseException) -> None:
        llm_usage.record(
            f"ptsc_t1:{request.role}", getattr(provider, "name", ""), getattr(provider, "model", ""),
            None, outcome=llm_usage.outcome_for_exception(error), usage_unknown=True,
        )


class ProviderCallError(RuntimeError):
    """dispatch_task 沒有成功回傳（失敗、取消或回覆無法解析）；harness 會把該 trial 標成 provider_failed。"""


_ROLE_TASK = {
    "draft": ("Write the claim, qualified only by the counterexample ids listed as adopted. "
              'Reply with JSON only: {"claim": "<text>", "qualified_by": ["<id>", ...]}'),
    "retrieve": ("You are the counter-evidence module. From the evidence blocks, list the ids of items that "
                 "contradict or limit the claim. Do not invent ids. "
                 'Reply with JSON only: {"candidates": ["<id>", ...]}'),
    "derive": ("Derive the consequences of the claim given the adopted qualifiers. "
               'Reply with JSON only: {"derivation": "<text>", "qualified_by": ["<id>", ...]}'),
    "fuse": ("Combine the candidate counterexamples into the final list of qualifiers for the claim. "
             'Reply with JSON only: {"qualified_by": ["<id>", ...]}'),
    "single": ("Write the claim qualified by the adopted ids, and separately list the ids of evidence "
               "items that contradict or limit it. Do not invent ids. Reply with JSON only: "
               '{"claim": "<text>", "qualified_by": ["<id>", ...], "candidates": ["<id>", ...]}'),
}


def build_prompt(request: ModelRequest) -> str:
    """把一次 harness 呼叫組成 prompt。主張與證據文字都包成不可信資料區塊。"""
    role = request.role
    if role not in _ROLE_TASK:
        raise ValueError(f"unknown role: {role}")
    inputs = request.inputs or {}
    parts = [
        "You are one module in a research-reasoning experiment (EXP-PTSC-T1-001).",
        UNTRUSTED_DATA_RULE,
        f"Task: {_ROLE_TASK[role]}",
        # run/trial/group 寫進 prompt：避免 dispatcher 的回應快取把不同 trial 的呼叫合併成一次。
        f"Trial: run={request.run_id} trial={request.trial_id} group={request.group} "
        f"segment={request.segment} pass={request.pass_index}",
        "Claim:",
        wrap_untrusted("claim", inputs.get("claim", "")),
    ]
    if "adopted" in inputs:
        parts += ["Adopted qualifier ids: " + json.dumps(list(inputs.get("adopted") or []))]
    if "candidates" in inputs:
        parts += ["Candidate ids: " + json.dumps(list(inputs.get("candidates") or []))]
    if "visible" in inputs:
        lines = [f"[{e.get('id')}] {e.get('text', '')}" for e in inputs.get("visible") or []]
        parts += ["Evidence:", wrap_untrusted("evidence", "\n".join(lines))]
    return "\n\n".join(parts)


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.I)


def _ids(value) -> List[str]:
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for v in value[:_MAX_IDS]:
        if isinstance(v, (str, int)) and str(v).strip():
            s = str(v).strip()[:_MAX_ID_LEN]
            if s not in out:
                out.append(s)
    return out


def parse_output(role: str, text: str) -> Dict[str, Any]:
    raw = _FENCE.sub("", (text or "").strip())
    try:
        data = json.loads(raw)
    except Exception:
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            raise ProviderCallError(f"{role}: reply is not JSON")
        try:
            data = json.loads(m.group(0))
        except Exception as exc:
            raise ProviderCallError(f"{role}: reply is not JSON") from exc
    if not isinstance(data, dict):
        raise ProviderCallError(f"{role}: reply is not a JSON object")
    out: Dict[str, Any] = {}
    if role in ("draft", "single"):
        out["claim"] = str(data.get("claim", ""))[:2000]
    if role in ("draft", "derive", "fuse", "single"):
        out["qualified_by"] = _ids(data.get("qualified_by"))
    if role in ("retrieve", "single"):
        out["candidates"] = _ids(data.get("candidates"))
    if role == "derive":
        out["derivation"] = str(data.get("derivation", ""))[:4000]
    return out


class DispatcherProvider:
    """harness 的真實 provider：經 llm_dispatcher.dispatch_task 呼叫操作者綁定在 task_id 上的模型。

    ledgers_itself=True：dispatcher 已對每一次 attempt（含失敗、取消）寫帳，harness 不再重複記。
    這個 provider 不在 CI 裡用真實模型跑；測試以假的 dispatch 函式注入。
    """

    ledgers_itself = True

    def __init__(self, task_id: str = "ptsc_t1", model_label: str = "",
                 dispatch: Optional[Callable[..., Dict[str, Any]]] = None):
        self.name = "llm"
        self.model = model_label or task_id
        self.task_id = task_id
        if dispatch is None:
            from app.llm_service.llm_dispatcher import dispatch_task as dispatch
        # 屬性名刻意用 dispatch_task：讓 R2-3 的 prompt 建構點清單掃描找得到這個呼叫點。
        self.dispatch_task = dispatch
        self.calls = 0

    @staticmethod
    def _ledger_totals() -> Dict[str, float]:
        ctx = llm_usage.current_experiment_context()
        if not ctx.get("run_id"):
            return {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0, "cost_usd": 0.0}
        key = f"{ctx.get('trial_id') or ''}|{ctx.get('exp_group') or ''}"
        row = llm_usage.summarize_run(ctx["run_id"]).get(key) or {}
        return {k: row.get(k, 0) or 0 for k in ("input_tokens", "output_tokens", "cached_input_tokens",
                                                "cost_usd")}

    def complete(self, request: ModelRequest) -> ModelResponse:
        prompt = build_prompt(request)
        before = self._ledger_totals()
        started = time.monotonic()
        self.calls += 1
        res = self.dispatch_task(self.task_id, prompt, max_retries=0, use_cache=False) or {}
        latency_ms = (time.monotonic() - started) * 1000.0
        if not res.get("ok"):
            reason = "cancelled" if res.get("cancelled") else (res.get("msg") or "dispatch failed")
            raise ProviderCallError(f"{request.role}: {reason}")
        output = parse_output(request.role, res.get("text", ""))
        after = self._ledger_totals()
        return ModelResponse(
            output=output,
            input_tokens=int(after["input_tokens"] - before["input_tokens"]),
            output_tokens=int(after["output_tokens"] - before["output_tokens"]),
            latency_ms=latency_ms,
            usd=float(after["cost_usd"] - before["cost_usd"]),
            cached_input_tokens=int(after["cached_input_tokens"] - before["cached_input_tokens"]),
        )


__all__ = ["UsageLedger", "DispatcherProvider", "ProviderCallError", "build_prompt", "parse_output"]
