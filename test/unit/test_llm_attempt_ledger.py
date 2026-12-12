# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_llm_attempt_ledger.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
# 模組定位: Phase 1 R1-1／R1-2／R1-3 的回歸護欄（provider attempt 記帳、取消傳遞、單層重試）。
# 主要責任:
#   1. R1-1 每一次 provider attempt 都落帳：success / provider_error / timeout / cancelled
#      （含 provider 已回傳後才取消），帶 latency_ms、attempt、run_id、trial_id、exp_group；
#      沒有 usage 的失敗寫 usage_unknown=1，彙總不得把它當成零成本成功。
#   2. R1-2 legacy LlmBus.dispatch_task 把 cancel_event 原樣傳到 adapter；取消後不重試、不寫 cache。
#   3. R1-3 同一個暫時性錯誤，provider 實際被呼叫次數 ≤ adapter max_retries+1，與呼叫端
#      max_retries 無關；fatal 錯誤仍不重試。以計數 fake transport 驗證。
# 上下游: pytest/monkeypatch -> llm_dispatcher / llm_bus / adapter / llm_usage；用量 DB 指到 tmp_path。
# 安全邊界: 全程 fake client／fake transport，不送出任何 prompt、API key 或真實 HTTP。
# 驗證: python -m pytest test/unit/test_llm_attempt_ledger.py -q
import sqlite3
import threading

import pytest

from app.llm_service import llm_usage
from app.llm_service.llm_cancellation import LLMRequestCancelled


# ---------------------------------------------------------------------------
# fixtures / helpers
# ---------------------------------------------------------------------------
@pytest.fixture
def usage_db(tmp_path, monkeypatch):
    db = tmp_path / "llm_match.db"
    monkeypatch.setattr(llm_usage, "get_db_path", lambda: str(db))
    monkeypatch.setattr(llm_usage, "_initialized", False, raising=False)
    yield db
    monkeypatch.setattr(llm_usage, "_initialized", False, raising=False)


def _rows(db):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM llm_usage_log ORDER BY id")]
    finally:
        conn.close()


def _wire_dispatcher(monkeypatch, client, provider="openai", model="gpt-4.1", load_results=None):
    """讓 dispatcher 用真的 LlmBus（含 attempt 補位邏輯），但 client 換成測試替身。"""
    from app.llm_service import llm_bus, llm_dispatcher

    loads = {"n": 0}
    load_results = list(load_results or [])

    class _Bus(llm_bus.LlmBus):
        def load_from_db(self, _conn_id):
            loads["n"] += 1
            if load_results:
                result = load_results.pop(0)
                if not result[0]:
                    return result
            self._client = client
            self._provider_name = provider
            self._model_name = model
            return True, "ok"

    monkeypatch.setattr(
        llm_dispatcher.LLMModel, "execute_query",
        staticmethod(lambda *_a, **_k: {"connection_id": 1}),
    )
    monkeypatch.setattr(llm_dispatcher, "LlmBus", _Bus)
    monkeypatch.setattr(llm_dispatcher, "is_llm_cache_enabled", lambda: False)
    monkeypatch.setattr(llm_dispatcher.time, "sleep", lambda *_a: None)
    return llm_dispatcher, loads


class _ScriptedClient:
    """不自己回報 attempt 的 adapter（stub/第三方）：由 bus 代報。"""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.calls = 0
        self.seen_cancel_events = []

    def send_text_and_optional_images(self, text, filepaths=None, cancel_event=None):
        self.calls += 1
        self.seen_cancel_events.append(cancel_event)
        step = self.steps.pop(0) if self.steps else self.steps_default()
        if callable(step):
            return step(cancel_event)
        if isinstance(step, BaseException):
            raise step
        return step

    @staticmethod
    def steps_default():
        return (False, {}, "HTTP 503: unavailable")


USAGE = {"input_tokens": 1000, "output_tokens": 200, "total_tokens": 1200}


# ---------------------------------------------------------------------------
# R1-1：每次 attempt 都記帳
# ---------------------------------------------------------------------------
def test_success_row_carries_outcome_latency_attempt_and_experiment_ids(usage_db, monkeypatch):
    client = _ScriptedClient((True, {"text": "ok", "usage": USAGE}, ""))
    disp, _ = _wire_dispatcher(monkeypatch, client)

    with llm_usage.usage_context("P-1", "paper-1"), \
            llm_usage.experiment_context("run-7", "trial-3", "B+"):
        result = disp.dispatch_task("task_x", "prompt")

    assert result["ok"] is True
    rows = _rows(usage_db)
    assert len(rows) == 1
    row = rows[0]
    assert row["outcome"] == "success"
    assert row["attempt"] == 1
    assert row["latency_ms"] is not None and row["latency_ms"] >= 0
    assert (row["run_id"], row["trial_id"], row["exp_group"]) == ("run-7", "trial-3", "B+")
    assert (row["pid"], row["paper_id"]) == ("P-1", "paper-1")
    assert row["usage_unknown"] == 0
    assert row["total_tokens"] == 1200
    assert row["cost_usd"] is not None


def test_provider_error_without_usage_still_writes_usage_unknown_row(usage_db, monkeypatch):
    client = _ScriptedClient((False, {}, "HTTP 500: boom"))
    disp, _ = _wire_dispatcher(monkeypatch, client)

    result = disp.dispatch_task("task_x", "prompt")

    assert result["ok"] is False
    rows = _rows(usage_db)
    assert [r["outcome"] for r in rows] == ["provider_error"]
    assert rows[0]["usage_unknown"] == 1
    assert rows[0]["total_tokens"] == 0
    # 0 token 的估價是 0.0，會被讀成「免費」；必須維持 NULL。
    assert rows[0]["cost_usd"] is None


@pytest.mark.parametrize("exc,expected", [
    (TimeoutError("LLM request timeout after 90s"), "timeout"),
    (LLMRequestCancelled("LLM request cancelled"), "cancelled"),
    (RuntimeError("socket reset"), "provider_error"),
])
def test_exception_outcomes_are_recorded(usage_db, monkeypatch, exc, expected):
    client = _ScriptedClient(exc)
    disp, _ = _wire_dispatcher(monkeypatch, client)

    result = disp.dispatch_task("task_x", "prompt", max_retries=3)

    assert result["ok"] is False
    rows = _rows(usage_db)
    assert [r["outcome"] for r in rows] == [expected]
    assert rows[0]["usage_unknown"] == 1
    # 送進 adapter 之後的例外不可再被外層重試（R1-3）。
    assert client.calls == 1


def test_cancel_after_provider_returned_is_billed_as_cancelled_and_not_cached(usage_db, monkeypatch):
    cancel_event = threading.Event()

    def _returns_then_user_cancels(_event):
        cancel_event.set()  # 使用者在 provider 回應途中按了取消
        return True, {"text": "late answer", "usage": USAGE}, ""

    client = _ScriptedClient(_returns_then_user_cancels)
    disp, _ = _wire_dispatcher(monkeypatch, client)
    saved = []
    monkeypatch.setattr(disp, "is_llm_cache_enabled", lambda: True)
    monkeypatch.setattr(disp, "load_cached_response", lambda _k: None)
    monkeypatch.setattr(disp, "save_cached_response", lambda *a, **k: saved.append(a))

    with llm_usage.usage_context("P-c", "paper-c"):
        result = disp.dispatch_task("task_x", "prompt", max_retries=2, cancel_event=cancel_event)

    assert result == {"ok": False, "cancelled": True, "msg": "LLM request cancelled"}
    assert saved == [], "取消後的回應被寫進 cache"
    assert client.calls == 1, "取消後仍重試"
    # R1-2 的「dispatch_task」那一半：直接呼叫 llm_dispatcher.dispatch_task 時 cancel_event 也要傳到 adapter
    # （LlmBus 那一半由 test_legacy_bus_dispatch_task_threads_cancel_event_to_adapter 測）。
    assert client.seen_cancel_events == [cancel_event], "dispatch_task 沒有把 cancel_event 傳到 adapter"
    rows = _rows(usage_db)
    assert [r["outcome"] for r in rows] == ["cancelled"]
    assert rows[0]["total_tokens"] == 1200 and rows[0]["usage_unknown"] == 0

    summary = llm_usage.summarize_paper("P-c", "paper-c")
    assert summary["cancelled_billed_tokens"] == 1200
    assert summary["total_tokens"] == 1200, "取消已計費的 token 不可被當成零"


def test_adapter_internal_retries_are_each_recorded(usage_db, monkeypatch):
    from app.llm_service.adapter import llm_openrouter

    statuses = [503, 503, 200]
    posted = []

    class _Resp:
        def __init__(self, status):
            self.status_code = status
            self.text = "x"

        def json(self):
            return {"choices": [{"message": {"content": "fine"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}

    def _post(*_a, **_k):
        posted.append(1)
        return _Resp(statuses.pop(0))

    monkeypatch.setattr(llm_openrouter.requests, "post", _post)
    client = _openrouter_client(max_retries=2)
    disp, _ = _wire_dispatcher(monkeypatch, client, provider="openrouter", model="fake/model")

    with llm_usage.experiment_context("run-r", "t1", "A"):
        result = disp.dispatch_task("task_x", "prompt")

    assert result["ok"] is True
    rows = _rows(usage_db)
    assert [(r["attempt"], r["outcome"], r["usage_unknown"]) for r in rows] == [
        (1, "provider_error", 1), (2, "provider_error", 1), (3, "success", 0),
    ]
    assert all(r["run_id"] == "run-r" for r in rows)
    assert len(posted) == 3


def test_summaries_do_not_count_usage_unknown_rows_as_free_successes(usage_db):
    with llm_usage.usage_context("P-s", "paper-s"):
        llm_usage.record("t", "openai", "gpt-4.1", USAGE)
        llm_usage.record("t", "openai", "gpt-4.1", None, outcome="timeout", latency_ms=90000)
        llm_usage.record("t", "openai", "gpt-4.1", {}, outcome="provider_error", attempt=2)

    one = llm_usage.summarize_paper("P-s", "paper-s")
    bulk = llm_usage.summarize_project("P-s")["paper-s"]
    for s in (one, bulk):
        assert s["calls"] == 1, "usage_unknown 列被算成一次有用量的呼叫"
        assert s["total_tokens"] == 1200
        assert s["usage_unknown_calls"] == 2
        assert s["cost_complete"] is False, "有未知用量時金額不得宣稱完整"
        assert s["outcomes"]["timeout"] == 1 and s["outcomes"]["provider_error"] == 1
        assert s["outcomes"]["success"] == 1
    assert one["cost_usd"] == bulk["cost_usd"]


def test_cost_complete_when_everything_known_and_priced(usage_db):
    with llm_usage.usage_context("P-k", "paper-k"):
        llm_usage.record("t", "openai", "gpt-4.1", USAGE)
    assert llm_usage.summarize_paper("P-k", "paper-k")["cost_complete"] is True


def test_run_summary_groups_by_trial_and_group(usage_db):
    with llm_usage.experiment_context("run-x", "t1", "E"):
        llm_usage.record("t", "openai", "gpt-4.1", USAGE)
    with llm_usage.experiment_context("run-x", "t1", "B+"):
        llm_usage.record("t", "openai", "gpt-4.1", USAGE, outcome="cancelled")
        llm_usage.record("t", "openai", "gpt-4.1", None, outcome="timeout")
    s = llm_usage.summarize_run("run-x")
    assert set(s) == {"t1|E", "t1|B+"}
    assert s["t1|B+"]["cancelled_billed_tokens"] == 1200
    assert s["t1|B+"]["usage_unknown_calls"] == 1


def test_v10_table_is_upgraded_additively(usage_db):
    conn = sqlite3.connect(usage_db)
    try:
        conn.execute("""
            CREATE TABLE llm_usage_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
                pid TEXT, paper_id TEXT, task_id TEXT NOT NULL, vendor TEXT, model_name TEXT,
                input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0,
                cached_input_tokens INTEGER NOT NULL DEFAULT 0, total_tokens INTEGER NOT NULL DEFAULT 0,
                cost_usd REAL, price_note TEXT, cache_hit INTEGER NOT NULL DEFAULT 0)
        """)
        conn.execute("INSERT INTO llm_usage_log (created_at, pid, paper_id, task_id, input_tokens,"
                     " total_tokens, cost_usd) VALUES ('old','P','old-paper','t',7,7,0.001)")
        conn.commit()
    finally:
        conn.close()

    with llm_usage.usage_context("P", "new-paper"):
        llm_usage.record("t", "openai", "gpt-4.1", None, outcome="timeout")

    rows = _rows(usage_db)
    assert rows[0]["outcome"] == "success" and rows[0]["usage_unknown"] == 0 and rows[0]["attempt"] == 1
    assert rows[1]["outcome"] == "timeout" and rows[1]["usage_unknown"] == 1
    assert llm_usage.summarize_paper("P", "old-paper")["calls"] == 1


def test_clear_context_also_clears_experiment_ids():
    llm_usage.set_context("P", "x")
    with llm_usage.experiment_context("r", "t", "g"):
        assert llm_usage.current_experiment_context()["exp_group"] == "g"
    assert llm_usage.current_experiment_context() == {"run_id": None, "trial_id": None, "exp_group": None}
    llm_usage.clear_context()


# ---------------------------------------------------------------------------
# R1-2：legacy 路徑傳遞 cancel_event
# ---------------------------------------------------------------------------
def test_legacy_bus_dispatch_task_threads_cancel_event_to_adapter(usage_db, monkeypatch):
    from app.llm_service import llm_bus

    cancel_event = threading.Event()
    client = _ScriptedClient((True, {"text": "hi", "usage": USAGE}, ""))
    _wire_dispatcher(monkeypatch, client)

    ok, text = llm_bus.LlmBus().dispatch_task("task_7_qachat", "q", max_retries=1,
                                              cancel_event=cancel_event)

    assert ok is True and text == "hi"
    assert client.seen_cancel_events == [cancel_event], "cancel_event 沒有傳到 adapter"


def test_legacy_bus_dispatch_task_stops_on_cancel_without_retry_or_cache(usage_db, monkeypatch):
    from app.llm_service import llm_bus

    cancel_event = threading.Event()

    def _cancel_mid_flight(event):
        event.set()
        raise LLMRequestCancelled("LLM request cancelled")

    client = _ScriptedClient(_cancel_mid_flight, (True, {"text": "retry!", "usage": USAGE}, ""))
    disp, _ = _wire_dispatcher(monkeypatch, client)
    saved = []
    monkeypatch.setattr(disp, "is_llm_cache_enabled", lambda: True)
    monkeypatch.setattr(disp, "load_cached_response", lambda _k: None)
    monkeypatch.setattr(disp, "save_cached_response", lambda *a, **k: saved.append(a))

    ok, msg = llm_bus.LlmBus().dispatch_task("task_6_comparison", "q", max_retries=3,
                                             cancel_event=cancel_event)

    assert ok is False and "cancelled" in msg
    assert client.calls == 1
    assert saved == []
    assert [r["outcome"] for r in _rows(usage_db)] == ["cancelled"]


def test_tutor_engine_passes_cancel_event_to_bus(monkeypatch):
    from app.llm_service.matching_tasks import task_7qachat

    seen = []

    class _Bus:
        def dispatch_task(self, task_id, prompt, max_retries=1, cancel_event=None, **_k):
            seen.append(cancel_event)
            return True, "{}"

    engine = task_7qachat.TutorEngine.__new__(task_7qachat.TutorEngine)
    engine.bus = _Bus()
    event = threading.Event()
    engine.process_anchored_query("q", "explain", [{"label": "E1", "page": 1, "original": "x",
                                                    "translation": ""}], {"quote": "x"},
                                  cancel_event=event)
    monkeypatch.setattr(engine, "_fetch_grounding_data", lambda _p: "k")
    engine.process_query("q", {}, cancel_event=event)
    assert seen == [event, event]


# ---------------------------------------------------------------------------
# R1-3：單層重試
# ---------------------------------------------------------------------------
def _openrouter_client(max_retries):
    from app.llm_service.adapter import llm_openrouter

    client = llm_openrouter.OpenRouterClient.__new__(llm_openrouter.OpenRouterClient)
    client.model = "fake/model"
    client.chat_endpoint = "https://example.invalid/chat/completions"
    client.timeout_sec = 5
    client.max_tokens = 64
    client.headers = {"Authorization": "Bearer hidden"}
    client.max_retries = max_retries
    client.retry_backoff_sec = 0
    return client


@pytest.mark.parametrize("caller_retries", [None, 0, 1, 2, 5])
def test_openrouter_transient_error_calls_provider_at_most_adapter_retries_plus_one(
    usage_db, monkeypatch, caller_retries,
):
    from app.llm_service.adapter import llm_openrouter

    calls = []

    class _Resp:
        status_code = 503
        text = "unavailable"

    monkeypatch.setattr(llm_openrouter.requests, "post", lambda *a, **k: calls.append(1) or _Resp())
    client = _openrouter_client(max_retries=2)
    disp, _ = _wire_dispatcher(monkeypatch, client, provider="openrouter", model="fake/model")

    result = disp.dispatch_task("task_x", "prompt", max_retries=caller_retries)

    assert result["ok"] is False
    assert len(calls) == 3, f"provider 被呼叫 {len(calls)} 次（應 ≤ adapter max_retries+1 = 3）"
    assert len(_rows(usage_db)) == 3


def test_openrouter_fatal_status_is_not_retried(usage_db, monkeypatch):
    from app.llm_service.adapter import llm_openrouter

    calls = []

    class _Resp:
        status_code = 402
        text = "insufficient credits"

    monkeypatch.setattr(llm_openrouter.requests, "post", lambda *a, **k: calls.append(1) or _Resp())
    disp, _ = _wire_dispatcher(monkeypatch, _openrouter_client(max_retries=2),
                               provider="openrouter", model="fake/model")

    result = disp.dispatch_task("task_x", "prompt", max_retries=4)

    assert result["ok"] is False and "402" in result["msg"]
    assert len(calls) == 1


def test_openai_timeout_calls_provider_at_most_adapter_retries_plus_one(usage_db, monkeypatch):
    import httpx
    import openai

    from app.llm_service.adapter import llm_openai

    monkeypatch.setenv("OPENAI_LLM_MAX_RETRIES", "2")
    monkeypatch.setenv("OPENAI_LLM_RETRY_BACKOFF_SEC", "0")
    monkeypatch.setenv("OPENAI_LLM_RATE_LIMIT_ENABLED", "0")
    client = llm_openai.OpenAIClient(api_key="sk-test-not-real", model="gpt-4.1")
    assert client.client.max_retries == 0, "OpenAI SDK 內建重試沒關，會變成第三層重試"

    calls = []

    def _create(**_kwargs):
        calls.append(1)
        raise openai.APITimeoutError(request=httpx.Request("POST", "https://example.invalid"))

    monkeypatch.setattr(client.client.chat.completions, "create", _create)
    monkeypatch.setattr(llm_openai.time, "sleep", lambda *_a: None)
    disp, _ = _wire_dispatcher(monkeypatch, client, provider="openai", model="gpt-4.1")

    result = disp.dispatch_task("task_x", "prompt", max_retries=4)

    assert result["ok"] is False
    assert len(calls) == 3
    assert [r["outcome"] for r in _rows(usage_db)] == ["timeout"] * 3


def test_google_grounding_shares_transient_budget_across_tool_variants(monkeypatch):
    from app.llm_service.adapter import llm_google

    monkeypatch.setattr(llm_google.genai, "configure", lambda **_k: None)
    client = llm_google.GoogleClient.__new__(llm_google.GoogleClient)
    client.api_key = "not-a-real-key"
    client.model_name = "gemini-flash-latest"
    client.timeout_sec = 5
    client.max_retries = 1
    client.retry_backoff_sec = 0
    client.max_backoff_sec = 0
    client.rate_limit_enabled = False
    client.estimated_output_tokens = 10
    client.image_token_cost = 0
    monkeypatch.setattr(llm_google.time, "sleep", lambda *_a: None)

    calls = []
    errors = [RuntimeError("HTTP 503: unavailable"),
              RuntimeError('HTTP 400: Invalid JSON payload. Unknown name "google_search"'),
              RuntimeError("HTTP 503: unavailable"),
              RuntimeError("HTTP 503: unavailable")]

    def _post(payload, cancel_event=None):
        calls.append(next(iter(payload["tools"][0])))
        raise errors.pop(0)

    monkeypatch.setattr(client, "_post_generate_content", _post)
    with llm_usage.collect_provider_attempts() as attempts:
        ok, _res, _msg = client.send_text_with_search_grounding("find")

    assert ok is False
    # 503 → 換寫法（400 shape，不算重試）→ 503；第二種寫法不會再拿到一份新的重試額度。
    assert calls == ["google_search", "google_search", "google_search_retrieval"]
    assert [a["outcome"] for a in attempts] == ["provider_error"] * 3


def test_pre_provider_failures_still_use_caller_retries(usage_db, monkeypatch):
    client = _ScriptedClient((True, {"text": "ok", "usage": USAGE}, ""))
    disp, loads = _wire_dispatcher(
        monkeypatch, client,
        load_results=[(False, "DB Load Error: database is locked"), (True, "ok")],
    )

    result = disp.dispatch_task("task_x", "prompt", max_retries=1)

    assert result["ok"] is True
    assert loads["n"] == 2 and client.calls == 1


def test_fatal_pre_provider_error_is_not_retried(usage_db, monkeypatch):
    client = _ScriptedClient()
    disp, loads = _wire_dispatcher(
        monkeypatch, client,
        load_results=[(False, "API Key missing for connection 1")] * 5,
    )

    result = disp.dispatch_task("task_x", "prompt", max_retries=4)

    assert result["ok"] is False
    assert loads["n"] == 1 and client.calls == 0
    assert _rows(usage_db) == [] if usage_db.exists() else True
