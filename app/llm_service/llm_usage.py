# Roothinks source maintenance contract
# 驗證: python -m pytest test/unit tests -q
# 檔案路徑: app/llm_service/llm_usage.py
# 產生時間: 2026-07-28 +08:00
# 版本: v1.2（每次 provider attempt 都記帳；直接呼叫 adapter 的路徑也記帳）
# 更新時間: 2026-12-11 +08:00
# 模組定位:
#   LLM token 用量的記錄與查詢。
# 背景:
#   文獻解析整條線都在打雲端 LLM（task_4cv 綁 gpt-4.1、task_5interpret 與
#   task_5b_reflow 綁 Gemini），但系統原本**完全沒有記錄 token 用量**——
#   adapter 拿得到 response.usage 卻直接丟掉。使用者無從得知跑一篇要多少錢，
#   也就無法在解析後決定要不要繼續翻譯。
# 主要責任:
#   1. 提供 usage_context()：讓呼叫端標記「接下來的 LLM 呼叫屬於哪個 pid/paper」。
#   2. record()：把一次呼叫的用量寫進 SQLite。
#   3. summarize_paper()：彙總單篇的用量與費用。
#   4. (v1.1) 每一次 provider attempt 都寫一筆：outcome 為 success / provider_error /
#      timeout / cancelled（含 provider 已回傳後才被取消的 billed 呼叫），並帶
#      latency_ms、attempt、run_id、trial_id、exp_group。沒拿到 usage 的 attempt
#      也寫一筆（token 記 0、usage_unknown=1），讓「失敗也可能計費」看得見。
#   5. (v1.1) collect_provider_attempts()/report_provider_attempt()：adapter 逐次回報
#      attempt，dispatcher 收齊後落帳；experiment_context() 給 EXP-PTSC 實驗標記。
#   6. (v1.2) ledger_direct_call()：dispatcher 以外直接呼叫 adapter 的地方（/llm 連線測試、
#      OpenRouter generate_content）也逐筆落帳（R2-2/F8）。
# 呼叫來源:
#   app/llm_service/llm_dispatcher.py（記錄）、
#   app/core_pro/literature/*（設定 context 與查詢）。
# 安全邊界:
#   - **記錄失敗絕不可影響主流程**。所有寫入都包在 try/except 裡：
#     使用者要的是解析結果，不是記帳；記帳壞掉不該讓解析整個失敗。
#   - 不記錄 prompt 或回應內容，只記 token 數與模型名稱——
#     內容可能含未發表的研究資料，落地會擴大外洩面。
# 維護提醒:
#   - pid/paper_id 走 contextvars。FlowA 預設 inline 執行（同一行程），
#     所以 context 傳得到；若日後改成 subprocess 執行，context 不會跨行程，
#     那時要改成把 pid/paper_id 顯式傳進 dispatch_task。
#   - 資料表與 llm_connections 同一個 DB（data/sys/llm_match.db），
#     因為它記的是「LLM 呼叫」而不是「專案資料」。
#   - usage_unknown=1 的列**不是零成本成功**：彙總時不得把它算進 calls/tokens/cost，
#     而是另列 usage_unknown_calls 並讓 cost_complete=False（見 _accumulate）。
#   - 新欄位一律走 _ADDITIVE_COLUMNS 的 ALTER TABLE ADD COLUMN，舊列取預設值
#     （outcome='success'、attempt=1、usage_unknown=0），與 v1.0 只記成功且有 usage 的語義一致。

import contextvars
import logging
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.llm_service.llm_pricing import estimate_cost_usd

LOGGER = logging.getLogger("LLMUsage")

# 目前這一串 LLM 呼叫屬於誰。None 代表非文獻流程（例如 Study 對話），
# 照樣記錄但不掛在特定 paper 上。
_ctx_pid: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("llm_usage_pid", default=None)
_ctx_paper: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("llm_usage_paper", default=None)
# 實驗歸屬（EXP-PTSC-T1-001 等）：哪一次 run、哪個 trial、哪個實驗組。
# 與 pid/paper_id 分開：一般產品流程永遠是 None，不影響既有彙總。
_ctx_run: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("llm_usage_run", default=None)
_ctx_trial: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("llm_usage_trial", default=None)
_ctx_group: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("llm_usage_group", default=None)
# 目前這一次 provider 請求的 attempt 收集器（None = 沒有人在收，adapter 回報直接丟棄）。
_ctx_attempt_sink: contextvars.ContextVar[Optional[List[Dict[str, Any]]]] = contextvars.ContextVar(
    "llm_attempt_sink", default=None
)

OUTCOME_SUCCESS = "success"
OUTCOME_PROVIDER_ERROR = "provider_error"
OUTCOME_TIMEOUT = "timeout"
OUTCOME_CANCELLED = "cancelled"
OUTCOMES = (OUTCOME_SUCCESS, OUTCOME_PROVIDER_ERROR, OUTCOME_TIMEOUT, OUTCOME_CANCELLED)

# ALTER TABLE ADD COLUMN 的順序即 migration 順序；只加不改，舊列取預設值。
_ADDITIVE_COLUMNS = (
    ("cached_input_tokens", "INTEGER NOT NULL DEFAULT 0"),
    ("outcome", "TEXT NOT NULL DEFAULT 'success'"),
    ("latency_ms", "INTEGER"),
    ("attempt", "INTEGER NOT NULL DEFAULT 1"),
    ("run_id", "TEXT"),
    ("trial_id", "TEXT"),
    ("exp_group", "TEXT"),
    ("usage_unknown", "INTEGER NOT NULL DEFAULT 0"),
)

_init_lock = threading.Lock()
_initialized = False


def get_db_path() -> str:
    """與 llm_connections 同一個 DB——記的是 LLM 呼叫，不是專案資料。"""
    from app.llm_service.llm_model import LLMModel
    return LLMModel.get_db_path()


def _ensure_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS llm_usage_log (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at   TEXT    NOT NULL,
            pid          TEXT,
            paper_id     TEXT,
            task_id      TEXT    NOT NULL,
            vendor       TEXT,
            model_name   TEXT,
            input_tokens INTEGER NOT NULL DEFAULT 0,
            output_tokens INTEGER NOT NULL DEFAULT 0,
            cached_input_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            cost_usd     REAL,
            price_note   TEXT,
            cache_hit    INTEGER NOT NULL DEFAULT 0,
            outcome      TEXT    NOT NULL DEFAULT 'success',
            latency_ms   INTEGER,
            attempt      INTEGER NOT NULL DEFAULT 1,
            run_id       TEXT,
            trial_id     TEXT,
            exp_group    TEXT,
            usage_unknown INTEGER NOT NULL DEFAULT 0
        )
    """)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(llm_usage_log)")}
    for name, ddl in _ADDITIVE_COLUMNS:
        if name in columns:
            continue
        try:
            conn.execute(f"ALTER TABLE llm_usage_log ADD COLUMN {name} {ddl}")
        except sqlite3.OperationalError as exc:
            # 多個 app worker 可能同時首次記帳；另一個 worker 已加欄位就算成功。
            if "duplicate column name" not in str(exc).lower():
                raise
    conn.execute("CREATE INDEX IF NOT EXISTS ix_usage_pid_paper "
                 "ON llm_usage_log (pid, paper_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_usage_run_trial "
                 "ON llm_usage_log (run_id, trial_id)")


def init_storage() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        try:
            path = get_db_path()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            conn = sqlite3.connect(path)
            try:
                _ensure_table(conn)
                conn.commit()
            finally:
                conn.close()
            _initialized = True
        except Exception:
            LOGGER.exception("[usage] 建表失敗；用量記錄將停用，但不影響主流程")


@contextmanager
def usage_context(pid: Optional[str], paper_id: Optional[str] = None):
    """標記接下來的 LLM 呼叫屬於哪個專案/文獻。

    用法：
        with usage_context(pid, paper_id):
            ...跑解析...
    離開時自動還原，巢狀使用安全。
    """
    t1 = _ctx_pid.set(pid or None)
    t2 = _ctx_paper.set(paper_id or None)
    try:
        yield
    finally:
        _ctx_pid.reset(t1)
        _ctx_paper.reset(t2)


def set_context(pid: Optional[str], paper_id: Optional[str] = None) -> None:
    """設定歸屬，不自動還原。

    只用於「同一個 worker 內逐篇切換」的場合（下一篇會覆寫上一篇）。
    **worker 結束時務必呼叫 clear_context()**——這些 worker 跑在
    ThreadPoolExecutor 的池化執行緒上，執行緒會被重複使用，不清的話
    下一個工作的 LLM 呼叫會被算到上一篇的帳上。
    """
    _ctx_pid.set(pid or None)
    _ctx_paper.set(paper_id or None)


def clear_context() -> None:
    """清除歸屬。worker 收尾時必須呼叫（放在 finally）。"""
    _ctx_pid.set(None)
    _ctx_paper.set(None)
    _ctx_run.set(None)
    _ctx_trial.set(None)
    _ctx_group.set(None)


@contextmanager
def experiment_context(run_id: Optional[str], trial_id: Optional[str] = None,
                       exp_group: Optional[str] = None):
    """標記接下來的 LLM 呼叫屬於哪個實驗 run / trial / 組別（E、A、B、B+、B+Delayed…）。

    與 usage_context 獨立、可巢狀；離開時還原。只影響落帳欄位，不改任何呼叫行為。
    """
    t1 = _ctx_run.set(run_id or None)
    t2 = _ctx_trial.set(trial_id or None)
    t3 = _ctx_group.set(exp_group or None)
    try:
        yield
    finally:
        _ctx_run.reset(t1)
        _ctx_trial.reset(t2)
        _ctx_group.reset(t3)


def current_experiment_context() -> Dict[str, Optional[str]]:
    return {"run_id": _ctx_run.get(), "trial_id": _ctx_trial.get(), "exp_group": _ctx_group.get()}


# --- provider attempt 回報 --------------------------------------------------

@contextmanager
def collect_provider_attempts():
    """收集這段期間 adapter 回報的每一次 provider attempt（dispatcher 用）。

    yield 一個 list；adapter 透過 report_provider_attempt() 往裡面 append。
    巢狀時內層覆蓋外層，離開還原——同一個請求的 attempt 不會漏進別的請求。
    """
    sink: List[Dict[str, Any]] = []
    token = _ctx_attempt_sink.set(sink)
    try:
        yield sink
    finally:
        _ctx_attempt_sink.reset(token)


@contextmanager
def ledger_direct_call(task_id: str, vendor: str, model_name: str):
    """給 dispatcher 以外、直接呼叫 adapter 的地方（例如 /llm 連線測試）落帳用（R2-2/F8）。

    期間 adapter 回報的每一次 attempt 在離開時逐筆寫進 llm_usage_log（task_id 由呼叫端指定）。
    若外層已經有收集器（例如這段程式碼本身就在 dispatcher 裡被呼叫），就交給外層記，
    不另外記，避免同一次 provider request 被記兩次。
    """
    if _ctx_attempt_sink.get() is not None:
        yield None
        return
    with collect_provider_attempts() as sink:
        try:
            yield sink
        finally:
            for idx, row in enumerate(list(sink), start=1):
                record(
                    task_id=task_id,
                    vendor=vendor,
                    model_name=model_name,
                    usage=row.get("usage"),
                    outcome=row.get("outcome") or OUTCOME_PROVIDER_ERROR,
                    latency_ms=row.get("latency_ms"),
                    attempt=idx,
                )


def report_provider_attempt(
    outcome: str,
    *,
    latency_ms: Optional[float] = None,
    usage: Any = None,
) -> None:
    """adapter 每**實際送出一次** provider request 就回報一次（含失敗、逾時、取消）。

    沒有收集器時（adapter 被直接呼叫，例如連線測試）什麼都不做。
    只收 outcome、延遲與 usage，**不收錯誤訊息**——錯誤字串可能夾帶 prompt 片段或 URL。
    """
    sink = _ctx_attempt_sink.get()
    if sink is None:
        return
    if outcome not in OUTCOMES:
        outcome = OUTCOME_PROVIDER_ERROR
    sink.append({
        "outcome": outcome,
        "latency_ms": None if latency_ms is None else max(0, int(round(latency_ms))),
        "usage": usage if isinstance(usage, dict) else None,
    })


def report_attempt_failure(exc: BaseException, started_monotonic: float, usage: Any = None) -> None:
    """adapter 用：某次 provider request 以例外結束（含取消、逾時）。"""
    import time as _time

    report_provider_attempt(
        outcome_for_exception(exc),
        latency_ms=(_time.monotonic() - started_monotonic) * 1000.0,
        usage=usage,
    )


def report_attempt_result(ok: bool, started_monotonic: float, usage: Any = None) -> None:
    """adapter 用：某次 provider request 有回應（ok=False 代表 provider 回了錯誤／阻擋）。"""
    import time as _time

    report_provider_attempt(
        OUTCOME_SUCCESS if ok else OUTCOME_PROVIDER_ERROR,
        latency_ms=(_time.monotonic() - started_monotonic) * 1000.0,
        usage=usage,
    )


def outcome_for_exception(exc: BaseException) -> str:
    """把 adapter 內部例外歸類成落帳用的 outcome。"""
    from app.llm_service.llm_cancellation import LLMRequestCancelled

    if isinstance(exc, LLMRequestCancelled):
        return OUTCOME_CANCELLED
    if isinstance(exc, TimeoutError):
        return OUTCOME_TIMEOUT
    name = type(exc).__name__.lower()
    if "timeout" in name:
        return OUTCOME_TIMEOUT
    return OUTCOME_PROVIDER_ERROR


def run_in_context(pid: Optional[str], paper_id: Optional[str], fn, *args, **kwargs):
    """在**全新的空** contextvars.Context 裡執行 fn，期間的歸屬是 (pid, paper_id)。

    給池化執行緒上的背景工作（Flow B worker）用：
      - 看不到這條執行緒先前留下的任何值（上一個工作沒清掉的歸屬、繼承來的請求 context、
        Python 3.14 thread_inherit_context 或 greenlet 複製來的 Flask g），所以 B 的工作不會沿用 A 的出處；
      - 結束後整個 context 丟掉，不靠 finally 清除也不會留給下一個工作。
    日誌出處（app/log_provenance.py）同樣讀這個 contextvar。
    """
    def _body():
        _ctx_pid.set(pid or None)
        _ctx_paper.set(paper_id or None)
        return fn(*args, **kwargs)

    return contextvars.Context().run(_body)


def propagate(fn):
    """包裝一個要丟到新執行緒執行的函式，讓它帶著目前的用量歸屬。

    **contextvars 不會自動跨執行緒。** ThreadPoolExecutor / threading.Thread
    起的新執行緒拿到的是空的 context，於是在裡面呼叫 LLM 時
    pid/paper_id 都是 None——token 有記到，但掛不上任何一篇文獻，
    該篇的用量摘要會顯示 0 次呼叫。

    翻譯（literature_translator._dispatch_with_timeout）與 LaTeX OCR
    都是「外層設好 context，內層另開執行緒實際呼叫」的結構，
    必須用這個包裝才接得起來。
    """
    import functools
    ctx = contextvars.copy_context()

    @functools.wraps(fn)
    def _wrapped(*args, **kwargs):
        return ctx.run(fn, *args, **kwargs)

    return _wrapped


def current_context() -> Dict[str, Optional[str]]:
    return {"pid": _ctx_pid.get(), "paper_id": _ctx_paper.get()}


def normalize_usage(raw: Any) -> Dict[str, int]:
    """把各家 adapter 回傳的 usage 統一成 input/output/total。

    OpenAI    : prompt_tokens / completion_tokens / total_tokens
    Google    : prompt_token_count / candidates_token_count / total_token_count
    OpenRouter: 舊版只給 total（token_usage），輸入輸出無從拆分。
    """
    if not isinstance(raw, dict):
        return {"input": 0, "output": 0, "total": 0, "cached": 0}

    def pick(*keys):
        for k in keys:
            v = raw.get(k)
            if isinstance(v, (int, float)) and v >= 0:
                return int(v)
        return 0

    i = pick("input_tokens", "prompt_tokens", "prompt_token_count")
    o = pick("output_tokens", "completion_tokens", "candidates_token_count")
    t = pick("total_tokens", "total_token_count")
    # 廠商回報的 input 已含 cached 部分；分開記才能用較低的快取單價計費。
    c = min(pick("cached_input_tokens", "cached_tokens"), i)
    if not t:
        t = i + o
    return {"input": i, "output": o, "total": t, "cached": c}


def record(
    task_id: str,
    vendor: str,
    model_name: str,
    usage: Any,
    cache_hit: bool = False,
    *,
    outcome: str = OUTCOME_SUCCESS,
    latency_ms: Optional[int] = None,
    attempt: int = 1,
    usage_unknown: Optional[bool] = None,
) -> None:
    """記錄一次 provider attempt。任何失敗都只寫 log，不往外拋。

    v1.1：不再略過「沒拿到 usage」的呼叫。那正是失敗／逾時／取消最常見的樣子，
    略過就等於把中止耗費當成零。改成寫一筆 token=0、usage_unknown=1、cost=NULL，
    由彙總端把它與「已知用量」分開計，總計因此不會失真。
    """
    try:
        if outcome not in OUTCOMES:
            outcome = OUTCOME_PROVIDER_ERROR
        norm = normalize_usage(usage)
        if usage_unknown is None:
            usage_unknown = norm["total"] <= 0 and not cache_hit
        usage_unknown = bool(usage_unknown)

        if usage_unknown:
            # 不估價：0 token 的估價會是 0.0，看起來像「免費」。維持 NULL 並標明原因。
            cost, note = None, "usage_unknown"
        else:
            cost, note = estimate_cost_usd(vendor, model_name, norm["input"],
                                           norm["output"], norm.get("cached", 0))
        ctx = current_context()
        exp = current_experiment_context()

        init_storage()
        if not _initialized:
            return
        conn = sqlite3.connect(get_db_path(), timeout=10)
        try:
            conn.execute(
                "INSERT INTO llm_usage_log (created_at, pid, paper_id, task_id, vendor,"
                " model_name, input_tokens, output_tokens, cached_input_tokens,"
                " total_tokens, cost_usd, price_note, cache_hit, outcome, latency_ms,"
                " attempt, run_id, trial_id, exp_group, usage_unknown)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    datetime.now(timezone.utc).isoformat(),
                    ctx["pid"], ctx["paper_id"], str(task_id or ""),
                    str(vendor or ""), str(model_name or ""),
                    norm["input"], norm["output"], norm.get("cached", 0),
                    norm["total"], cost, note, 1 if cache_hit else 0,
                    outcome,
                    None if latency_ms is None else max(0, int(latency_ms)),
                    max(1, int(attempt or 1)),
                    exp["run_id"], exp["trial_id"], exp["exp_group"],
                    1 if usage_unknown else 0,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    except Exception:
        LOGGER.exception("[usage] 記錄失敗（已忽略，不影響主流程）")


def _new_summary() -> Dict[str, Any]:
    return {
        "input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0,
        "total_tokens": 0, "cost_usd": 0.0, "calls": 0,
        "has_unpriced": False, "unpriced_tokens": 0, "models": [],
        # v1.1：失敗／取消與未知用量另列，不混進 calls 與金額。
        "usage_unknown_calls": 0,
        "cancelled_billed_tokens": 0,
        "outcomes": {k: 0 for k in OUTCOMES},
        "cost_complete": True,
    }


def _accumulate(acc: Dict[str, Any], i, o, c, t, cost, outcome, usage_unknown) -> None:
    """單列併入彙總。usage_unknown 列只計次數，不算進 calls/tokens/cost。"""
    outcome = outcome if outcome in OUTCOMES else OUTCOME_SUCCESS
    acc["outcomes"][outcome] = acc["outcomes"].get(outcome, 0) + 1
    if usage_unknown:
        acc["usage_unknown_calls"] += 1
        acc["cost_complete"] = False
        return
    acc["input_tokens"] += int(i or 0)
    acc["output_tokens"] += int(o or 0)
    acc["cached_input_tokens"] += int(c or 0)
    acc["total_tokens"] += int(t or 0)
    acc["calls"] += 1
    if outcome == OUTCOME_CANCELLED:
        acc["cancelled_billed_tokens"] += int(t or 0)
    if cost is None:
        # unpriced_tokens：未計價的**量**。只給 has_unpriced 這個布林值的話，
        # UI 只能一律標「≥」，於是 9千 tokens 的未知會讓 55 萬 tokens 的
        # 金額整個顯示成不確定——比例上是誤導。有了量才能讓使用者判斷
        # 那筆未知到底重不重要。
        acc["has_unpriced"] = True
        acc["unpriced_tokens"] += int(t or 0)
        acc["cost_complete"] = False
    else:
        acc["cost_usd"] += float(cost)


_SUMMARY_COLUMNS = (
    "input_tokens, output_tokens, cached_input_tokens, total_tokens, cost_usd,"
    " vendor, model_name, outcome, usage_unknown"
)


def summarize_project(pid: str) -> Dict[str, Dict[str, Any]]:
    """一次撈完整個專案，回傳 {paper_id: 摘要}。

    狀態輪詢每 3 秒跑一次、每次要列出所有文獻。原本每篇各呼叫一次
    summarize_paper()，等於每篇開一條 DB 連線——180 篇的專案，每個開著的
    瀏覽器每 3 秒就建 180 條連線。改成單一連線、單一 GROUP BY。
    """
    out: Dict[str, Dict[str, Any]] = {}
    try:
        init_storage()
        if not _initialized:
            return out
        conn = sqlite3.connect(get_db_path(), timeout=10)
        try:
            rows = conn.execute(
                f"SELECT paper_id, {_SUMMARY_COLUMNS} FROM llm_usage_log"
                " WHERE pid = ? AND paper_id IS NOT NULL",
                (str(pid),),
            ).fetchall()
        finally:
            conn.close()
    except Exception:
        LOGGER.exception("[usage] 專案彙總查詢失敗")
        return out

    models: Dict[str, set] = {}
    for paper_id, i, o, c, t, cost, vendor, model, outcome, unknown in rows:
        key = str(paper_id)
        acc = out.setdefault(key, _new_summary())
        _accumulate(acc, i, o, c, t, cost, outcome, unknown)
        if model:
            models.setdefault(key, set()).add(f"{vendor}/{model}" if vendor else str(model))

    for key, acc in out.items():
        acc["cost_usd"] = round(acc["cost_usd"], 6)
        acc["models"] = sorted(models.get(key, ()))
    return out


def summarize_paper(pid: str, paper_id: str) -> Dict[str, Any]:
    """單篇的用量彙總。

    has_unpriced=True 代表其中有模型查不到單價，此時 cost_usd 只是「已知部分」
    的合計，UI 必須標明不完整——否則使用者會把它當成全部花費。
    usage_unknown_calls>0 同理：那些 attempt 可能有計費，只是 provider 沒回報。
    """
    empty = _new_summary()
    try:
        init_storage()
        if not _initialized:
            return empty
        conn = sqlite3.connect(get_db_path(), timeout=10)
        try:
            rows = conn.execute(
                f"SELECT {_SUMMARY_COLUMNS} FROM llm_usage_log"
                " WHERE pid = ? AND paper_id = ?",
                (str(pid), str(paper_id)),
            ).fetchall()
        finally:
            conn.close()
    except Exception:
        LOGGER.exception("[usage] 查詢失敗")
        return empty

    out = _new_summary()
    models = set()
    for i, o, c, t, cost, vendor, model, outcome, unknown in rows:
        _accumulate(out, i, o, c, t, cost, outcome, unknown)
        if model:
            models.add(f"{vendor}/{model}" if vendor else str(model))
    out["cost_usd"] = round(out["cost_usd"], 6)
    out["models"] = sorted(models)
    return out


def summarize_run(run_id: str) -> Dict[str, Dict[str, Any]]:
    """實驗用：依 (trial_id, exp_group) 彙總某次 run 的全部 attempt（含失敗與取消）。"""
    out: Dict[str, Dict[str, Any]] = {}
    try:
        init_storage()
        if not _initialized:
            return out
        conn = sqlite3.connect(get_db_path(), timeout=10)
        try:
            rows = conn.execute(
                f"SELECT trial_id, exp_group, {_SUMMARY_COLUMNS} FROM llm_usage_log"
                " WHERE run_id = ?",
                (str(run_id),),
            ).fetchall()
        finally:
            conn.close()
    except Exception:
        LOGGER.exception("[usage] run 彙總查詢失敗")
        return out
    for trial_id, group, i, o, c, t, cost, _vendor, _model, outcome, unknown in rows:
        key = f"{trial_id or ''}|{group or ''}"
        acc = out.setdefault(key, _new_summary())
        _accumulate(acc, i, o, c, t, cost, outcome, unknown)
    for acc in out.values():
        acc["cost_usd"] = round(acc["cost_usd"], 6)
    return out
