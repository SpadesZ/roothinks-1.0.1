# Roothinks source maintenance contract
# 檔案路徑: app/orchestration/budget.py
# 建立時間: 2026-12-11 +08:00；版本: v0.1
# 模組定位: Track 1 總預算（token 與／或 USD）與成本帳本。
# 主要責任:
#   1. CostLedger：逐筆記錄推論、驗證、取消（已計費）、重啟、prefill 與快取命中；
#      cancelled_billed_tokens 與 restart 耗費獨立可查（研究文件 §2.1、§4 Latency/Total Cost）。
#   2. Budget：硬上限。authorize() 在**呼叫前**以估計值判斷能否再花；超過就硬停，
#      之後一律拒絕（halted 不可自動解除）。
# 上下游: Track1Controller 與 EXP-PTSC-T1-001 harness 在每次模型呼叫前 authorize()、
#   呼叫後 record()；llm_usage_log 的 outcome=cancelled 列對應本帳本的 kind="cancelled_billed"。
# 維護邊界:
#   - 已經花掉的錢一定要記（record 不會拒絕），預算只能擋「下一次」。
#   - usd=None 代表單價未知：帳本照記 token，但 cost_complete=False，不可把它當 0。
#   - 取消耗費不得視為零：kind="cancelled_billed" 的 token 同時計入總量。
# 驗證: python -m pytest test/unit/test_orchestration_track1.py -q
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

ENTRY_KINDS = (
    "inference",         # 正常推論（含被採用的輸出）
    "verification",      # 驗證器／反證檢索
    "cancelled_billed",  # 已計費但被取消或丟棄的呼叫
    "restart",           # 取消後重啟所花（重新生成）
    "prefill",           # 重啟或下一片段重送的前文（prefill）
)


class BudgetExceeded(RuntimeError):
    """預算已觸發硬停；呼叫端不得再發出任何計費呼叫。"""


@dataclass(frozen=True)
class LedgerEntry:
    kind: str
    tokens: int
    usd: Optional[float]
    latency_ms: Optional[float] = None
    cached_tokens: int = 0
    label: str = ""
    meta: Dict[str, Any] = field(default_factory=dict)


class CostLedger:
    def __init__(self):
        self.entries: List[LedgerEntry] = []

    def record(self, kind: str, tokens: int, usd: Optional[float] = None, *,
               latency_ms: Optional[float] = None, cached_tokens: int = 0,
               label: str = "", meta: Optional[Dict[str, Any]] = None) -> LedgerEntry:
        if kind not in ENTRY_KINDS:
            raise ValueError(f"unknown ledger kind: {kind}")
        tokens = max(0, int(tokens or 0))
        entry = LedgerEntry(
            kind=kind, tokens=tokens,
            usd=None if usd is None else max(0.0, float(usd)),
            latency_ms=latency_ms, cached_tokens=max(0, min(int(cached_tokens or 0), tokens)),
            label=str(label or ""), meta=dict(meta or {}),
        )
        self.entries.append(entry)
        return entry

    # --- totals -------------------------------------------------------------
    def tokens(self, kind: Optional[str] = None) -> int:
        return sum(e.tokens for e in self.entries if kind is None or e.kind == kind)

    @property
    def total_tokens(self) -> int:
        return self.tokens()

    @property
    def cancelled_billed_tokens(self) -> int:
        return self.tokens("cancelled_billed")

    @property
    def prefill_tokens(self) -> int:
        return self.tokens("prefill")

    @property
    def restart_count(self) -> int:
        return sum(1 for e in self.entries if e.kind == "restart")

    @property
    def cached_tokens(self) -> int:
        return sum(e.cached_tokens for e in self.entries)

    @property
    def total_usd(self) -> float:
        """已知部分的合計；cost_complete=False 時只是下界。"""
        return round(sum(e.usd for e in self.entries if e.usd is not None), 9)

    @property
    def cost_complete(self) -> bool:
        return all(e.usd is not None for e in self.entries)

    @property
    def call_count(self) -> int:
        return len(self.entries)

    def summary(self) -> Dict[str, Any]:
        return {
            "total_tokens": self.total_tokens,
            "total_usd": self.total_usd,
            "cost_complete": self.cost_complete,
            "calls": self.call_count,
            "by_kind": {k: self.tokens(k) for k in ENTRY_KINDS},
            "cancelled_billed_tokens": self.cancelled_billed_tokens,
            "prefill_tokens": self.prefill_tokens,
            "restart_count": self.restart_count,
            "cached_tokens": self.cached_tokens,
        }


class Budget:
    """總運算預算。max_tokens 與 max_usd 至少給一個；兩者都給時任一觸頂即硬停。"""

    def __init__(self, max_tokens: Optional[int] = None, max_usd: Optional[float] = None,
                 ledger: Optional[CostLedger] = None):
        if max_tokens is None and max_usd is None:
            raise ValueError("Budget needs max_tokens and/or max_usd")
        if (max_tokens is not None and max_tokens < 0) or (max_usd is not None and max_usd < 0):
            raise ValueError("budget limits must be >= 0")
        self.max_tokens = max_tokens
        self.max_usd = max_usd
        self.ledger = ledger if ledger is not None else CostLedger()
        self.halted = False
        self.halt_reason = ""

    def _over(self, extra_tokens: int = 0, extra_usd: float = 0.0) -> str:
        if self.max_tokens is not None and self.ledger.total_tokens + extra_tokens > self.max_tokens:
            return "token_budget"
        if self.max_usd is not None:
            if not self.ledger.cost_complete:
                # 金額未知時不能宣稱還在 USD 預算內；保守硬停。
                return "usd_budget_unknown_cost"
            if self.ledger.total_usd + extra_usd > self.max_usd + 1e-12:
                return "usd_budget"
        return ""

    def authorize(self, est_tokens: int = 0, est_usd: float = 0.0) -> bool:
        """呼叫前檢查；一旦拒絕就硬停，之後全部拒絕。"""
        if self.halted:
            return False
        reason = self._over(max(0, int(est_tokens or 0)), max(0.0, float(est_usd or 0.0)))
        if reason:
            self.halted = True
            self.halt_reason = reason
            return False
        return True

    def require(self, est_tokens: int = 0, est_usd: float = 0.0) -> None:
        if not self.authorize(est_tokens, est_usd):
            raise BudgetExceeded(self.halt_reason or "budget_halted")

    def record(self, *args, **kwargs) -> LedgerEntry:
        """記錄實際花費（永不拒絕）；花完後若已觸頂，標記硬停。"""
        entry = self.ledger.record(*args, **kwargs)
        reason = self._over()
        if reason and not self.halted:
            self.halted = True
            self.halt_reason = reason
        return entry

    @property
    def remaining_tokens(self) -> Optional[int]:
        if self.max_tokens is None:
            return None
        return max(0, self.max_tokens - self.ledger.total_tokens)
