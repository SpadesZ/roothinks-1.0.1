# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_provider_503_ledger.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
# 模組定位: Round 2 R2-1 回歸護欄：每一條 provider 路徑在 provider 回 503 時，
#   「實際送出的 request 數」=「llm_usage 帳本筆數」= adapter max_retries+1。
# 主要責任:
#   1. 假造的是**最底層** transport（httpx transport、requests HTTPAdapter、Gemini gRPC stub），
#      SDK 自己的重試包裝照樣在場；所以 SDK 內建重試若沒關，送出次數會多於帳本筆數。
#   2. 路徑矩陣：OpenAI 同步／可取消、OpenRouter 同步／可取消、Gemini SDK 主路徑、
#      Gemini REST（可取消）、Gemini grounding 同步／可取消，以及「其他 adapter」（bus 代報）。
#   3. adapter 目錄每新增一個會打網路的 adapter，就必須在這裡有一條路徑（列舉測試）。
# 上下游: pytest/monkeypatch -> llm_dispatcher -> LlmBus -> 真 adapter -> 假 transport；
#   帳本 DB 指到 tmp_path。
# 安全邊界: 不送任何真實 HTTP/gRPC；API key 是假字串。
# 驗證: python -m pytest test/unit/test_provider_503_ledger.py -q
import os
import sqlite3
import threading
import time
from pathlib import Path

import pytest

from app.llm_service import llm_usage


MAX_RETRIES = 1  # adapter 的唯一重試層：每個請求最多 2 次實際送出


@pytest.fixture
def usage_db(tmp_path, monkeypatch):
    db = tmp_path / "llm_match.db"
    monkeypatch.setattr(llm_usage, "get_db_path", lambda: str(db))
    monkeypatch.setattr(llm_usage, "_initialized", False, raising=False)
    yield db
    monkeypatch.setattr(llm_usage, "_initialized", False, raising=False)


def _rows(db):
    if not Path(db).exists():
        return []
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM llm_usage_log ORDER BY id")]
    finally:
        conn.close()


def _wire_dispatcher(monkeypatch, client, provider, model):
    from app.llm_service import llm_bus, llm_dispatcher

    class _Bus(llm_bus.LlmBus):
        def load_from_db(self, _conn_id):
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
    return llm_dispatcher


class _Counter:
    def __init__(self):
        self.n = 0
        self.lock = threading.Lock()

    def hit(self):
        with self.lock:
            self.n += 1


# ---------------------------------------------------------------------------
# 假 transport
# ---------------------------------------------------------------------------
def _fake_httpx_503(monkeypatch, counter, body='{"error": {"code": 503, "message": "unavailable"}}'):
    import httpx

    def _sync(self, request):
        counter.hit()
        return httpx.Response(503, request=request, content=body.encode(),
                              headers={"content-type": "application/json"})

    async def _async(self, request):
        counter.hit()
        return httpx.Response(503, request=request, content=body.encode(),
                              headers={"content-type": "application/json"})

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", _sync)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", _async)


def _fake_requests_503(monkeypatch, counter):
    import requests
    from requests.adapters import HTTPAdapter

    def _send(self, request, **_kwargs):
        counter.hit()
        resp = requests.Response()
        resp.status_code = 503
        resp._content = b'{"error": "unavailable"}'
        resp.url = request.url
        resp.request = request
        return resp

    monkeypatch.setattr(HTTPAdapter, "send", _send)


# ---------------------------------------------------------------------------
# 各家 client 建構（走真的 __init__，所以 SDK client 的設定也在測試範圍內）
# ---------------------------------------------------------------------------
def _openai_client(monkeypatch):
    from app.llm_service.adapter import llm_openai

    monkeypatch.setenv("OPENAI_LLM_MAX_RETRIES", str(MAX_RETRIES))
    monkeypatch.setenv("OPENAI_LLM_RETRY_BACKOFF_SEC", "0")
    monkeypatch.setenv("OPENAI_LLM_RATE_LIMIT_ENABLED", "0")
    monkeypatch.setenv("OPENAI_LLM_TIMEOUT_SEC", "5")
    return llm_openai.OpenAIClient(api_key="sk-test-not-real", model="gpt-4.1"), "openai", "gpt-4.1"


def _openrouter_client(monkeypatch):
    from app.llm_service.adapter import llm_openrouter

    monkeypatch.setenv("OPENROUTER_MAX_RETRIES", str(MAX_RETRIES))
    monkeypatch.setenv("OPENROUTER_TIMEOUT_SEC", "5")
    client = llm_openrouter.OpenRouterClient(api_key="or-test-not-real", model="fake/model")
    client.retry_backoff_sec = 0
    return client, "openrouter", "fake/model"


def _google_client(monkeypatch):
    from app.llm_service.adapter import llm_google

    monkeypatch.setenv("GOOGLE_LLM_MAX_RETRIES", str(MAX_RETRIES))
    monkeypatch.setenv("GOOGLE_LLM_RETRY_BACKOFF_SEC", "0")
    monkeypatch.setenv("GOOGLE_LLM_RATE_LIMIT_ENABLED", "0")
    monkeypatch.setenv("GOOGLE_LLM_TIMEOUT_SEC", "3")
    client = llm_google.GoogleClient(api_key="AIza-test-not-real", model="gemini-flash-latest")
    return client, "google", "gemini-flash-latest"


def _assert_sends_equal_rows(usage_db, counter, result):
    assert result["ok"] is False
    rows = _rows(usage_db)
    assert counter.n == len(rows), (
        f"provider 實際被送出 {counter.n} 次，帳本只有 {len(rows)} 筆（有隱藏的重試層沒記帳）"
    )
    assert counter.n == MAX_RETRIES + 1, (
        f"provider 實際被送出 {counter.n} 次，應恰好是 adapter max_retries+1 = {MAX_RETRIES + 1}"
    )
    assert all(r["outcome"] in {"provider_error", "timeout"} for r in rows)
    assert all(r["usage_unknown"] == 1 for r in rows)


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("cancellable", [False, True], ids=["sync", "cancellable"])
def test_openai_503_sends_equal_ledger_rows(usage_db, monkeypatch, cancellable):
    counter = _Counter()
    _fake_httpx_503(monkeypatch, counter)
    client, provider, model = _openai_client(monkeypatch)
    disp = _wire_dispatcher(monkeypatch, client, provider, model)

    event = threading.Event() if cancellable else None
    result = disp.dispatch_task("task_x", "prompt", max_retries=3, cancel_event=event)

    _assert_sends_equal_rows(usage_db, counter, result)


# ---------------------------------------------------------------------------
# OpenRouter
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("cancellable", [False, True], ids=["sync", "cancellable"])
def test_openrouter_503_sends_equal_ledger_rows(usage_db, monkeypatch, cancellable):
    counter = _Counter()
    _fake_requests_503(monkeypatch, counter)
    _fake_httpx_503(monkeypatch, counter)
    client, provider, model = _openrouter_client(monkeypatch)
    disp = _wire_dispatcher(monkeypatch, client, provider, model)

    event = threading.Event() if cancellable else None
    result = disp.dispatch_task("task_x", "prompt", max_retries=3, cancel_event=event)

    _assert_sends_equal_rows(usage_db, counter, result)


# ---------------------------------------------------------------------------
# Gemini SDK 主路徑（無 cancel_event：Literature 解讀、reflow、Study 都走這條）
# ---------------------------------------------------------------------------
@pytest.fixture
def fake_gemini_grpc(monkeypatch):
    """把 Gemini gRPC stub 換成永遠回 503（ServiceUnavailable）的假 stub。

    SDK 的 gapic 重試包裝（transports/base.py _prep_wrapped_messages）照樣包在外面。
    teardown 時改丟不可重試的錯誤，讓凍結版本留下的背景重試執行緒結束，不拖住 pytest。
    """
    from google.api_core import exceptions as core_exceptions
    from google.ai.generativelanguage_v1beta.services.generative_service.transports import (
        grpc as gemini_grpc,
    )
    import google.generativeai as genai

    counter = _Counter()
    stop = threading.Event()

    def _stub(_request, **_kwargs):
        if stop.is_set():
            raise core_exceptions.PermissionDenied("test finished")
        counter.hit()
        raise core_exceptions.ServiceUnavailable("503 The model is overloaded.")

    monkeypatch.setattr(
        gemini_grpc.GenerativeServiceGrpcTransport, "generate_content",
        property(lambda self: _stub),
    )
    # 讓 SDK 用全新的 client（transport 在建構時把 stub 包進重試）。
    genai.configure(api_key="AIza-test-not-real", transport="grpc")
    yield counter
    stop.set()
    time.sleep(0.05)


def test_gemini_sdk_main_path_503_sends_equal_ledger_rows(usage_db, monkeypatch, fake_gemini_grpc):
    counter = fake_gemini_grpc
    client, provider, model = _google_client(monkeypatch)
    disp = _wire_dispatcher(monkeypatch, client, provider, model)

    result = disp.dispatch_task("task_x", "prompt", max_retries=3)
    # 逾時被丟下的工作執行緒若還在背景重試，這段時間內送出次數會繼續長。
    time.sleep(1.5)

    _assert_sends_equal_rows(usage_db, fake_gemini_grpc, result)
    assert counter.n == MAX_RETRIES + 1


def test_gemini_sdk_main_path_disables_sdk_retry_and_bounds_timeout(monkeypatch):
    """直接看傳給 SDK 的 request_options：retry 必須是 None，timeout 必須是 adapter 的時限。"""
    from app.llm_service.adapter import llm_google

    seen = {}

    class _Model:
        def generate_content(self, contents, **kwargs):
            seen.update(kwargs)
            raise RuntimeError("HTTP 503: unavailable")

    monkeypatch.setattr(llm_google.genai, "configure", lambda **_k: None)
    monkeypatch.setenv("GOOGLE_LLM_TIMEOUT_SEC", "7")
    monkeypatch.setenv("GOOGLE_LLM_RATE_LIMIT_ENABLED", "0")
    client = llm_google.GoogleClient(api_key="AIza-test-not-real", model="gemini-flash-latest")
    with pytest.raises(RuntimeError):
        client._generate_with_timeout(_Model(), ["prompt"])

    options = seen.get("request_options")
    assert options is not None, "沒有傳 request_options：SDK 會套用預設 Retry(deadline=600s)"
    assert options.get("retry", "missing") is None
    assert options.get("timeout") == 7


# ---------------------------------------------------------------------------
# Gemini REST：可取消的 generateContent，與 grounding 同步／可取消
# ---------------------------------------------------------------------------
def test_gemini_cancellable_rest_503_sends_equal_ledger_rows(usage_db, monkeypatch):
    counter = _Counter()
    _fake_httpx_503(monkeypatch, counter)
    client, provider, model = _google_client(monkeypatch)
    disp = _wire_dispatcher(monkeypatch, client, provider, model)

    result = disp.dispatch_task("task_x", "prompt", max_retries=3, cancel_event=threading.Event())

    _assert_sends_equal_rows(usage_db, counter, result)


@pytest.mark.parametrize("cancellable", [False, True], ids=["sync", "cancellable"])
def test_gemini_grounding_503_sends_equal_ledger_rows(usage_db, monkeypatch, cancellable):
    counter = _Counter()
    _fake_httpx_503(monkeypatch, counter)
    client, provider, model = _google_client(monkeypatch)
    disp = _wire_dispatcher(monkeypatch, client, provider, model)

    event = threading.Event() if cancellable else None
    result = disp.dispatch_task("task_x", "find papers", max_retries=3,
                                cancel_event=event, grounding=True)

    _assert_sends_equal_rows(usage_db, counter, result)


# ---------------------------------------------------------------------------
# 其他 adapter：不自己回報 attempt 的 adapter 由 bus 每次 client 呼叫代報一筆
# ---------------------------------------------------------------------------
def test_other_adapter_without_attempt_reports_gets_one_row_per_client_call(usage_db, monkeypatch):
    counter = _Counter()

    class _ThirdParty:
        def send_text_and_optional_images(self, text, filepaths=None, cancel_event=None):
            counter.hit()
            return False, {}, "HTTP 503: unavailable"

    disp = _wire_dispatcher(monkeypatch, _ThirdParty(), "thirdparty", "x")
    result = disp.dispatch_task("task_x", "prompt", max_retries=3)

    assert result["ok"] is False
    assert counter.n == 1 == len(_rows(usage_db))


def test_every_network_adapter_is_in_the_503_matrix():
    """adapter 目錄每一個會連網的 adapter 都必須自報 attempt，並在本檔有 503 測試。"""
    import importlib
    import inspect

    adapter_dir = Path(__file__).resolve().parents[2] / "app" / "llm_service" / "adapter"
    covered = {"llm_openai", "llm_openrouter", "llm_google"}
    offline = {"llm_stub"}  # 不做網路 I/O（NOTE-028）
    found = set()
    for path in adapter_dir.glob("llm_*.py"):
        name = path.stem
        found.add(name)
        if name in offline:
            continue
        assert name in covered, f"{name} 沒有 503 帳本測試；請加進本檔的路徑矩陣"
        mod = importlib.import_module(f"app.llm_service.adapter.{name}")
        clients = [obj for n, obj in inspect.getmembers(mod, inspect.isclass)
                   if n.endswith("Client") and obj.__module__ == mod.__name__]
        assert clients and all(getattr(c, "REPORTS_ATTEMPTS", False) for c in clients), name
    assert covered | offline >= found
