# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_study_cancel_e2e.py
# 模組定位: R2-5（審查 F5）端到端回歸測試：Study 的「停止」真的關掉進行中的 provider 請求。
# 主要責任:
#   1. tutor 對話、選段解釋：HTTP 請求進行中 → POST /api/study/cancel → 真的 OpenAI adapter（可取消路徑）
#      在最底層 httpx transport 被中斷；回 409 cancelled、對話不保存、帳本記一筆 cancelled。
#   2. 多篇比較：使用者取消與整體逾時都把 cancel_event 傳到每個 compare_pair，provider 請求被關掉，
#      不再有背景執行緒繼續打 provider（舊版逾時只丟棄 future）。
#   3. 取消權限：別的登入者或別的專案拿同一個 request_id 取消不了。
# 上下游: Flask test client → study_routes → TutorEngine／MatrixEngine → LlmBus → llm_dispatcher → OpenAIClient
#         → 假的 httpx AsyncHTTPTransport（卡住直到被取消）。不送任何真實網路請求。
# 驗證: python -m pytest test/unit/test_study_cancel_e2e.py -q
import asyncio
import json
import sqlite3
import sys
import threading
import time
from pathlib import Path

import pytest
from flask import Flask

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.llm_service import llm_usage  # noqa: E402

PID = "P-p"
HANG_SEC = 30  # 假 provider 不被取消就卡這麼久；測試在幾秒內結束才代表取消生效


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


class HangingProvider:
    """最底層 httpx 非同步 transport：收到請求後一直等，直到協程被取消。"""

    def __init__(self):
        self.entered = threading.Event()
        self.sent = 0
        self.aborted = 0
        self.completed = 0
        self.lock = threading.Lock()

    def install(self, monkeypatch):
        import httpx

        provider = self

        async def _async(self_transport, request):
            with provider.lock:
                provider.sent += 1
            provider.entered.set()
            try:
                await asyncio.sleep(HANG_SEC)
            except asyncio.CancelledError:
                with provider.lock:
                    provider.aborted += 1
                raise
            with provider.lock:
                provider.completed += 1
            return httpx.Response(200, request=request, json={})

        def _sync(self_transport, request):
            # 不可取消的同步路徑（沒傳 cancel_event 時 adapter 走這條）：只能等它自己結束。
            with provider.lock:
                provider.sent += 1
            provider.entered.set()
            time.sleep(HANG_SEC)
            with provider.lock:
                provider.completed += 1
            return httpx.Response(200, request=request, json={})

        monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", _async)
        monkeypatch.setattr(httpx.HTTPTransport, "handle_request", _sync)


@pytest.fixture
def provider(monkeypatch, usage_db):
    """真的 OpenAI adapter 接在真的 LlmBus／dispatcher 後面；只有 transport 是假的。"""
    from app.llm_service import llm_bus, llm_dispatcher
    from app.llm_service.adapter import llm_openai

    monkeypatch.setenv("OPENAI_LLM_MAX_RETRIES", "1")
    monkeypatch.setenv("OPENAI_LLM_RETRY_BACKOFF_SEC", "0")
    monkeypatch.setenv("OPENAI_LLM_RATE_LIMIT_ENABLED", "0")
    monkeypatch.setenv("OPENAI_LLM_TIMEOUT_SEC", str(HANG_SEC + 30))
    client = llm_openai.OpenAIClient(api_key="sk-test-not-real", model="gpt-4.1")

    class _Bus(llm_bus.LlmBus):
        def load_from_db(self, _conn_id):
            self._client = client
            self._provider_name = "openai"
            self._model_name = "gpt-4.1"
            return True, "ok"

    monkeypatch.setattr(llm_dispatcher.LLMModel, "execute_query",
                        staticmethod(lambda *_a, **_k: {"connection_id": 1}))
    monkeypatch.setattr(llm_dispatcher, "LlmBus", _Bus)
    monkeypatch.setattr(llm_dispatcher, "is_llm_cache_enabled", lambda: False)
    hp = HangingProvider()
    hp.install(monkeypatch)
    return hp


@pytest.fixture
def study_app(monkeypatch, tmp_path):
    from app.core_pro.study import study_routes as routes

    app = Flask(__name__)
    app.config.update(TESTING=True, LOCK_ROOT=str(tmp_path / "locks"),
                      SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp_path / "app.db"}')
    monkeypatch.setattr(routes, "_normalize_study_pid", lambda pid: str(pid or ""))
    monkeypatch.setattr(routes, "enforce_project_ownership", lambda pid: None)
    monkeypatch.setattr(routes, "_load_study_note_text", lambda pid: "")
    monkeypatch.setattr(routes, "get_context_chain_service", lambda: (_ for _ in ()).throw(RuntimeError("off")))
    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    (conv_dir / "c1.json").write_text(json.dumps({"conv_id": "c1", "pid": PID, "title": "t", "messages": []}),
                                      encoding="utf-8")
    monkeypatch.setattr(routes, "_get_conversations_dir", lambda pid: str(conv_dir))
    monkeypatch.setattr(routes.tutor_engine, "_fetch_grounding_data", lambda _payload: "grounding")
    app.register_blueprint(routes.study_bp)
    return app, routes, conv_dir


def _run_in_thread(fn):
    box = {}

    def _target():
        box["value"] = fn()

    t = threading.Thread(target=_target, daemon=True)
    t.start()
    return t, box


def _cancel_when_provider_is_called(app, provider, request_id, pid=PID):
    assert provider.entered.wait(10), "provider 一直沒被呼叫"
    return app.test_client().post("/api/study/cancel", json={"pid": pid, "request_id": request_id})


def test_tutor_chat_cancel_aborts_the_provider_request(study_app, provider, usage_db):
    app, routes, conv_dir = study_app
    rid = "chat-req-0001"
    started = time.monotonic()
    t, box = _run_in_thread(lambda: app.test_client().post(
        "/api/study/chat", json={"pid": PID, "conv_id": "c1", "question": "q", "request_id": rid}))
    cancel = _cancel_when_provider_is_called(app, provider, rid)
    t.join(15)
    assert not t.is_alive(), "取消後 /api/study/chat 仍卡在 provider 呼叫上"
    elapsed = time.monotonic() - started
    assert cancel.json == {"ok": True, "cancelled": True}, f"取消端點沒有找到進行中的請求：{cancel.json}"
    resp = box["value"]
    assert resp.status_code == 409 and resp.json["cancelled"] is True and resp.json["saved"] is False
    assert provider.sent == 1 and provider.aborted == 1 and provider.completed == 0, (
        f"provider 送出 {provider.sent} 次、中斷 {provider.aborted} 次：取消沒有傳到 provider 呼叫")
    assert elapsed < HANG_SEC / 2
    assert [r["outcome"] for r in _rows(usage_db)] == ["cancelled"]
    assert json.loads((conv_dir / "c1.json").read_text(encoding="utf-8"))["messages"] == []
    assert routes.study_cancel.tracked_count() == 0


def test_anchored_query_cancel_aborts_the_provider_request(study_app, provider, usage_db, monkeypatch):
    app, routes, conv_dir = study_app
    window = [{"label": "E1", "page": 1, "original": "the passage", "translation": ""}]
    anchor = {"status": "exact", "side": "original", "quote": "the passage", "page": 1}
    monkeypatch.setattr(routes, "validate_id", lambda value, _name: value)
    monkeypatch.setattr(routes, "_anchor_source", lambda pid, paper_id, hint=None: ([], {}))
    monkeypatch.setattr(routes.study_anchors, "resolve", lambda pages, selection, meta: anchor)
    monkeypatch.setattr(routes.study_anchors, "TEXT_FOUND", {"exact"})
    monkeypatch.setattr(routes.study_anchors, "evidence_window", lambda pages, a: window)
    rid = "anchor-req-01"
    t, box = _run_in_thread(lambda: app.test_client().post("/api/study/chat", json={
        "pid": PID, "conv_id": "c1", "question": "q", "mode": "explain", "paper_id": "paper1",
        "selection": {"quote": "the passage"}, "request_id": rid}))
    cancel = _cancel_when_provider_is_called(app, provider, rid)
    t.join(15)
    assert not t.is_alive(), "取消後選段解釋仍卡在 provider 呼叫上"
    assert cancel.json["cancelled"] is True
    assert box["value"].status_code == 409
    assert provider.aborted == 1 and provider.completed == 0
    assert [r["outcome"] for r in _rows(usage_db)] == ["cancelled"]
    assert json.loads((conv_dir / "c1.json").read_text(encoding="utf-8"))["messages"] == []


def _matrix_papers():
    pages = [{"page": 1, "blocks": [{"type": "title", "content": "Methods"},
                                    {"type": "body", "content": "All measurements used the same reference plane."}]}]
    return [{"paper_id": pid, "metadata": {"title": pid}, "pages": pages,
             "anchor_meta": {"pid": PID, "paper_id": pid, "source": "flowa_fusion", "source_sha256": "0" * 64}}
            for pid in ("base", "pb", "pc")]


def test_matrix_cancel_event_reaches_every_comparison_request(provider, usage_db):
    from app.core_pro.study.study_matrix import MatrixEngine

    engine = MatrixEngine()
    event = threading.Event()
    t, box = _run_in_thread(lambda: engine.generate_matrix(PID, _matrix_papers(), "Methodology",
                                                           cancel_event=event))
    assert provider.entered.wait(10)
    deadline = time.monotonic() + 5
    while provider.sent < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
    event.set()
    t.join(15)
    assert not t.is_alive(), "取消後多篇比較仍在等 provider"
    assert provider.sent == 2 and provider.aborted == 2 and provider.completed == 0, (
        f"送出 {provider.sent}、中斷 {provider.aborted}：取消沒有傳到每個 compare_pair 的 provider 呼叫")
    assert sorted(r["outcome"] for r in _rows(usage_db)) == ["cancelled", "cancelled"]


def test_matrix_total_timeout_cancels_in_flight_requests(provider, usage_db, monkeypatch):
    """舊版逾時只丟棄 future：背景執行緒繼續卡在 provider 上（之後還會照常計費）。"""
    from app.core_pro.study.study_matrix import MatrixEngine

    monkeypatch.setenv("STUDY_MATRIX_TOTAL_TIMEOUT_SEC", "1")
    result = MatrixEngine().generate_matrix(PID, _matrix_papers(), "Methodology")
    deadline = time.monotonic() + 10
    while provider.aborted < provider.sent and time.monotonic() < deadline:
        time.sleep(0.05)
    assert provider.sent == 2
    assert provider.aborted == 2, f"逾時後 {provider.sent - provider.aborted} 個 provider 請求仍在背景進行"
    assert result["system_check"]["timed_out"] is True
    assert all(c["status"] == "failed" for c in result["comparisons"])


def test_compare_route_cancel_returns_409_and_saves_nothing(study_app, monkeypatch, tmp_path):
    app, routes, _ = study_app
    seen = {}

    def fake_generate(pid, papers, criteria, cancel_event=None):
        seen["event"] = cancel_event
        seen["entered"].set()
        cancel_event.wait(10)
        return {"comparisons": [{"error": "cancelled"}], "system_check": {"timed_out": False}}

    seen["entered"] = threading.Event()
    for paper in ("a", "b"):
        (tmp_path / paper).mkdir()
    monkeypatch.setattr(routes, "resolve_literature_paper_dir", lambda data_root, pid, paper_id, **k: str(tmp_path / paper_id))
    monkeypatch.setattr(routes, "_get_matrix_history_dir", lambda pid: str(tmp_path / "history"))
    monkeypatch.setattr(routes.matrix_engine, "generate_matrix", fake_generate)
    rid = "compare-req-1"
    t, box = _run_in_thread(lambda: app.test_client().post(
        "/api/study/compare", json={"pid": PID, "paper_ids": ["a", "b"], "request_id": rid}))
    assert seen["entered"].wait(10)
    cancel = app.test_client().post("/api/study/cancel", json={"pid": PID, "request_id": rid})
    t.join(15)
    assert cancel.json["cancelled"] is True
    assert box["value"].status_code == 409 and box["value"].json["saved"] is False
    assert not (tmp_path / "history").exists()


def test_cancel_cannot_reach_another_users_or_projects_request(monkeypatch):
    from app.core_pro.study import study_cancel

    owner = {"key": "user:1"}
    monkeypatch.setattr(study_cancel, "_owner_key", lambda: owner["key"])
    with study_cancel.track(PID, "shared-req-01") as event:
        owner["key"] = "user:2"
        assert study_cancel.cancel(PID, "shared-req-01") is False
        owner["key"] = "user:1"
        assert study_cancel.cancel("OTHER-p", "shared-req-01") is False
        assert not event.is_set()
        assert study_cancel.cancel(PID, "shared-req-01") is True
        assert event.is_set()
    assert study_cancel.tracked_count() == 0


@pytest.mark.parametrize("bad", ["", "short", "has space in it", "x" * 65, "../../etc", None, 12345678])
def test_cancel_rejects_malformed_request_ids(study_app, bad):
    app, _, _ = study_app
    resp = app.test_client().post("/api/study/cancel", json={"pid": PID, "request_id": bad})
    assert resp.status_code == 400
