# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_translator_single_request_chain.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
# 模組定位: Round 2 R2-2（F4）回歸護欄：翻譯器不在呼叫端疊加重試，每次呼叫都記帳。
# 主要責任:
#   1. 雲端翻譯遇到 503：provider 實際送出次數 = adapter max_retries+1（不再 × 3 個 task_id），
#      帳本筆數 = 送出次數。
#   2. 翻譯派工逾時：設取消 event，進行中的請求被取消並記成 cancelled，不換 task 再打、
#      不留下並行的殘留呼叫。
#   3. 逐段管道：同一段文字最多一條雲端請求鏈（拿掉重複的 REALTIME 步驟）。
#   4. 整頁 JSON 批次的雲端請求失敗時，不逐筆改打雲端。
# 上下游: HybridTranslator（略過 __init__）-> 真 llm_dispatcher -> 真 LlmBus -> 真 adapter／假 client。
# 安全邊界: 假 transport／假 client，不送真實 HTTP。
# 驗證: python -m pytest test/unit/test_translator_single_request_chain.py -q
import sqlite3
import threading
import time
from pathlib import Path

import pytest

from app.core_pro.literature.literature_translator import (
    ENGINE_LLM,
    HybridTranslator,
)
from app.llm_service import llm_usage
from app.llm_service.llm_cancellation import LLMRequestCancelled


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


def _wire_dispatcher(monkeypatch, client, provider="openrouter", model="fake/model"):
    """每個 task_id 都綁到同一個連線，所以舊的「換 task 再打」會真的打到 provider。"""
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
    monkeypatch.setattr(llm_dispatcher.time, "sleep", lambda *_a: None)


def _translator():
    tr = HybridTranslator.__new__(HybridTranslator)
    tr._nllb = None
    tr._quick_translator = None
    tr._gemini_available = True
    return tr


def test_cloud_translation_503_is_one_request_chain_and_fully_ledgered(usage_db, monkeypatch):
    import httpx
    import requests
    from requests.adapters import HTTPAdapter

    from app.llm_service.adapter import llm_openrouter

    sends = []

    def _send(self, request, **_kwargs):
        sends.append(1)
        resp = requests.Response()
        resp.status_code = 503
        resp._content = b"unavailable"
        resp.request = request
        return resp

    async def _async_send(self, request):
        sends.append(1)
        return httpx.Response(503, request=request, content=b"unavailable")

    monkeypatch.setattr(HTTPAdapter, "send", _send)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", _async_send)
    monkeypatch.setenv("OPENROUTER_MAX_RETRIES", "1")
    client = llm_openrouter.OpenRouterClient(api_key="or-test-not-real", model="fake/model")
    client.retry_backoff_sec = 0
    _wire_dispatcher(monkeypatch, client)

    ok, _msg = _translator()._translate_gemini("The model is robust.", "zho_Hant")

    assert ok is False
    assert len(sends) == 2, (
        f"一次翻譯打了 provider {len(sends)} 次；應只有 adapter max_retries+1 = 2 次（呼叫端不得再換 task 重打）"
    )
    assert len(_rows(usage_db)) == len(sends)


def test_translation_timeout_cancels_inflight_request_without_fallback(usage_db, monkeypatch):
    calls = []
    cancel_seen = []

    class _SlowClient:
        def send_text_and_optional_images(self, text, filepaths=None, cancel_event=None):
            calls.append(time.monotonic())
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline:
                if cancel_event is not None and cancel_event.is_set():
                    cancel_seen.append(True)
                    raise LLMRequestCancelled("LLM request cancelled")
                time.sleep(0.02)
            return False, {}, "HTTP 504: gateway timeout"

    _wire_dispatcher(monkeypatch, _SlowClient(), provider="thirdparty", model="slow")
    tr = _translator()
    tr.LLM_DISPATCH_TIMEOUT_SEC = 0.3

    ok, _msg = tr._translate_gemini("The model is robust.", "zho_Hant")
    time.sleep(0.3)

    assert ok is False
    assert len(calls) == 1, f"逾時後又換 task 打了 {len(calls) - 1} 次（呼叫端重試／並行殘留呼叫）"
    assert cancel_seen == [True], "逾時沒有把取消傳到進行中的 provider 請求"
    rows = _rows(usage_db)
    assert [r["outcome"] for r in rows] == ["cancelled"]


def test_segment_pipeline_sends_each_segment_to_cloud_at_most_once(monkeypatch):
    tr = _translator()
    calls = []

    def _fake_gemini(seg, lang):
        calls.append(seg)
        return False, "HTTP 503"

    monkeypatch.setattr(tr, "_translate_gemini", _fake_gemini)
    ok, merged = tr._translate_segments_small_batch(["Segment one.", "Segment two."], "zho_Hant")

    assert ok is True
    assert calls == ["Segment one.", "Segment two."], (
        f"同一段被送進雲端 LLM {len(calls)} 次（應每段一次）：{calls}"
    )
    assert merged.count(HybridTranslator.UNTRANSLATED_MARK) == 2


def test_page_batch_cloud_failure_does_not_fan_out_per_block(usage_db, monkeypatch):
    calls = []

    class _FailingClient:
        def send_text_and_optional_images(self, text, filepaths=None, cancel_event=None):
            calls.append(text)
            return False, {}, "HTTP 503: unavailable"

    _wire_dispatcher(monkeypatch, _FailingClient(), provider="thirdparty", model="x")
    data = {"content": [{"blocks": [
        {"type": "text", "content": "First paragraph of the paper body."},
        {"type": "text", "content": "Second paragraph of the paper body."},
        {"type": "text", "content": "Third paragraph of the paper body."},
    ]}]}

    count = _translator()._translate_pages_batch(data, ENGINE_LLM)

    assert count == 0
    assert len(calls) == 1, f"整組失敗後又逐筆打了雲端 {len(calls) - 1} 次"
    assert len(_rows(usage_db)) == 1
