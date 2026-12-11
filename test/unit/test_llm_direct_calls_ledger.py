# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_llm_direct_calls_ledger.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
# 模組定位: Round 2 R2-2（F8）回歸護欄：不經 dispatcher、直接呼叫 adapter 的路徑也要進帳本。
# 主要責任:
#   1. /api/llm/connection/test：每一次實際送出的 provider request 都寫一筆 llm_usage_log。
#   2. OpenRouter generate_content()：單次呼叫也落帳。
#   3. ledger_direct_call 巢狀在 dispatcher 收集器裡時不重複記帳。
# 上下游: Flask test client（tmp DB、admin session）-> llm_routes -> LlmBus -> 真 adapter -> 假 transport。
# 安全邊界: 不送真實 HTTP；API key 是假字串；資料只在 tmp。
# 驗證: python -m pytest test/unit/test_llm_direct_calls_ledger.py -q
import sqlite3
import threading
from pathlib import Path

import pytest

from app.llm_service import llm_usage


@pytest.fixture
def usage_db(tmp_path, monkeypatch):
    db = tmp_path / "usage.db"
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


def _fake_requests(monkeypatch, status, body=b'{"error": "unavailable"}'):
    import requests
    from requests.adapters import HTTPAdapter

    sends = []

    def _send(self, request, **_kwargs):
        sends.append(request.url)
        resp = requests.Response()
        resp.status_code = status
        resp._content = body
        resp.url = request.url
        resp.request = request
        return resp

    monkeypatch.setattr(HTTPAdapter, "send", _send)
    return sends


@pytest.fixture(scope="module")
def admin_app(tmp_path_factory):
    from app import create_app, db
    from app.models import User
    from app.llm_service.llm_model import LLMModel

    temp = tmp_path_factory.mktemp("direct_ledger")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("FLASK_ENV", "development")
        patch.setattr(LLMModel, "get_db_path", staticmethod(lambda: str(temp / "llm.db")))
        app = create_app({
            "TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": False, "API_AUTH_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{temp / 'main.db'}",
            "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{temp / 'manu.db'}"},
        })
        with app.app_context():
            db.create_all()
            user = User(username="admin", email="admin@example.invalid", system_role="admin")
            user.set_password("synthetic-password-only")
            db.session.add(user)
            db.session.commit()
            admin_id = user.id
        yield app, admin_id
        with app.app_context():
            db.session.remove()
            for engine in db.engines.values():
                engine.dispose()


def _admin_client(bundle):
    app, admin_id = bundle
    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(admin_id)
        session["_fresh"] = True
    return client


def test_connection_test_route_ledgers_every_provider_send(admin_app, usage_db, monkeypatch):
    monkeypatch.setenv("OPENROUTER_MAX_RETRIES", "1")
    monkeypatch.setattr("app.llm_service.adapter.llm_openrouter.time.sleep", lambda *_a: None)
    sends = _fake_requests(monkeypatch, 503)

    response = _admin_client(admin_app).post("/api/llm/connection/test", json={
        "vendor": "openrouter", "api_key": "or-test-not-real", "model_name": "fake/model",
    })

    assert response.status_code == 500
    rows = _rows(usage_db)
    assert len(sends) == 2
    assert len(rows) == len(sends), (
        f"/connection/test 送出 {len(sends)} 次 provider request，帳本只有 {len(rows)} 筆"
    )
    assert {r["task_id"] for r in rows} == {"llm_connection_test"}
    assert [r["attempt"] for r in rows] == [1, 2]
    assert all(r["usage_unknown"] == 1 and r["outcome"] == "provider_error" for r in rows)


def test_connection_test_route_ledgers_success_usage(admin_app, usage_db, monkeypatch):
    sends = _fake_requests(
        monkeypatch, 200,
        b'{"choices":[{"message":{"content":"OK"}}],'
        b'"usage":{"prompt_tokens":11,"completion_tokens":1,"total_tokens":12}}',
    )

    response = _admin_client(admin_app).post("/api/llm/connection/test", json={
        "vendor": "openrouter", "api_key": "or-test-not-real", "model_name": "fake/model",
    })

    assert response.status_code == 200
    rows = _rows(usage_db)
    assert len(sends) == 1 and len(rows) == 1
    assert rows[0]["outcome"] == "success" and rows[0]["total_tokens"] == 12


def test_openrouter_generate_content_is_ledgered(usage_db, monkeypatch):
    from app.llm_service.adapter import llm_openrouter

    sends = _fake_requests(monkeypatch, 503)
    client = llm_openrouter.OpenRouterClient(api_key="or-test-not-real", model="fake/model")
    with pytest.raises(RuntimeError):
        client.generate_content("system", "prompt")

    rows = _rows(usage_db)
    assert len(sends) == 1
    assert len(rows) == 1, "generate_content 打了 provider 卻沒有帳本紀錄"
    assert rows[0]["outcome"] == "provider_error"


def test_ledger_direct_call_inside_dispatcher_collector_does_not_double_count(usage_db):
    with llm_usage.collect_provider_attempts() as outer:
        with llm_usage.ledger_direct_call("inner", "openrouter", "m") as inner:
            assert inner is None
            llm_usage.report_provider_attempt(llm_usage.OUTCOME_SUCCESS, latency_ms=1,
                                              usage={"total_tokens": 3})
    assert len(outer) == 1
    assert _rows(usage_db) == []
