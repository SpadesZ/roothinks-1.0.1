# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_setup_masked_key.py
# 建立時間: 2026-12-22；版本: v1.0（Fix 9／審查 r3f M1）
# 模組定位: /setup 的模型連線：遮罩過的 API key（例如 "****…abcd"）不能被存回去，也不能被拿去呼叫 provider。
# 主要責任:
#   1. /connection/update 收到遮罩或空白的 api_key：保留原本存的 key（換供應商／換模型不會毀掉 key）。
#   2. /connection/test、/connection/fetch_models 收到遮罩或空白的 api_key 但有 conn_id：用存著的 key。
#   3. 真的輸入新 key 時照樣換掉。
#   4. 前端（lava_setup.js）不把 key（遮罩或明文）放進輸入框，只在使用者輸入新 key 時才送出 api_key。
# 安全邊界: 假 provider 類別，不送任何 HTTP；key 是假字串；資料只在 tmp。
# 驗證: python -m pytest test/unit/test_setup_masked_key.py -q
import re
from pathlib import Path

import pytest

REAL = "sk-fix9-FAKE-key-0123456789abcd"
NEW = "sk-fix9-FAKE-new-key-9876wxyz"
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def setup_app(tmp_path, monkeypatch):
    from cryptography.fernet import Fernet

    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("FLASK_ENV", "development")
    from app import create_app, db
    from app.llm_service.llm_model import LLMModel
    from app.models import User

    monkeypatch.setattr(LLMModel, "get_db_path", staticmethod(lambda: str(tmp_path / "llm.db")))
    app = create_app({
        "TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False, "RATELIMIT_ENABLED": False,
        "API_AUTH_ENABLED": False, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'm.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'u.db'}"},
    })
    with app.app_context():
        db.create_all()
        user = User(username="admin", email="admin@example.invalid", system_role="admin")
        user.set_password("synthetic-password-only")
        db.session.add(user)
        db.session.commit()
        uid = user.id
    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(uid)
        session["_fresh"] = True
    yield app, client
    with app.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


def _stored_key(app, cid):
    from app.llm_service.llm_model import LLMModel

    with app.app_context():
        row = LLMModel.execute_query("SELECT * FROM llm_connections WHERE id=?", (cid,), fetch_one=True)
        return LLMModel.decrypt_api_key_value(row["api_key"], bool(row["is_encrypted"]), conn_id=cid)


def _make_connection(client):
    cid = client.post("/api/llm/connection/create").get_json()["connection"]["id"]
    body = client.post("/api/llm/connection/update", json={
        "id": cid, "vendor": "openai", "api_key": REAL, "model_name": "gpt-x", "status": "fetched"}).get_json()
    assert body["success"]
    rows = client.get("/api/llm/connection/list").get_json()["connections"]
    shown = [r for r in rows if r["id"] == cid][0]["api_key"]
    assert shown != REAL and shown.endswith("abcd"), "清單應該只回遮罩過的 key"
    return cid, shown


class _FakeClient:
    """假 provider：記下拿到的 key，不送任何 HTTP。"""
    seen = []

    def __init__(self, api_key=None, model=None, **_kw):
        type(self).seen.append(("init", api_key))
        self.api_key = api_key
        self.model = model

    @classmethod
    def get_available_models(cls, api_key):
        cls.seen.append(("models", api_key))
        return ["gpt-x"]

    def generate_content(self, *_a, **_kw):
        return True, {"text": "OK"}, "Success"

    def send_message(self, *_a, **_kw):
        return True, {"text": "OK"}, "Success"


@pytest.fixture
def fake_driver(monkeypatch):
    from app.llm_service import llm_bus
    from app.llm_service.llm_bus import LlmBus

    _FakeClient.seen = []
    bus = llm_bus.get_bus()
    monkeypatch.setattr(type(bus), "_load_driver", lambda self, vendor: (_FakeClient, None))
    monkeypatch.setattr(LlmBus, "send_message", lambda self, *a, **k: (True, {"text": "OK"}, "Success"))
    return _FakeClient


@pytest.mark.parametrize("change", ["vendor", "model"])
def test_masked_key_sent_back_by_the_setup_page_keeps_the_stored_key(setup_app, change):
    app, client = setup_app
    cid, shown = _make_connection(client)
    payload = {"id": cid, "vendor": "google" if change == "vendor" else "openai", "api_key": shown,
               "model_name": "gpt-y" if change == "model" else "gpt-x", "status": "draft"}
    assert client.post("/api/llm/connection/update", json=payload).get_json()["success"]
    assert _stored_key(app, cid) == REAL, (
        f"換{('供應商' if change == 'vendor' else '模型')}後，存著的 API key 被換成頁面上的遮罩文字")


def test_empty_key_keeps_the_stored_key_and_a_new_key_replaces_it(setup_app):
    app, client = setup_app
    cid, _ = _make_connection(client)
    assert client.post("/api/llm/connection/update", json={
        "id": cid, "vendor": "openai", "api_key": "", "model_name": "gpt-x", "status": "fetched"}).get_json()["success"]
    assert _stored_key(app, cid) == REAL, "沒有輸入新 key（空白）卻把存著的 key 清掉了"
    assert client.post("/api/llm/connection/update", json={
        "id": cid, "vendor": "openai", "api_key": NEW, "model_name": "gpt-x", "status": "fetched"}).get_json()["success"]
    assert _stored_key(app, cid) == NEW, "輸入了新的 key 卻沒有換掉"


@pytest.mark.parametrize("sent", ["masked", "empty"])
def test_connection_test_and_fetch_models_use_the_stored_key_not_the_mask(setup_app, fake_driver, sent):
    app, client = setup_app
    cid, shown = _make_connection(client)
    key = shown if sent == "masked" else ""
    r = client.post("/api/llm/connection/test", json={"vendor": "openai", "api_key": key, "model_name": "gpt-x",
                                                      "conn_id": cid})
    assert r.status_code == 200, r.get_json()
    r = client.post("/api/llm/connection/fetch_models", json={"vendor": "openai", "api_key": key, "conn_id": cid})
    assert r.status_code == 200, r.get_json()
    keys = [k for _kind, k in fake_driver.seen]
    assert keys and all(k == REAL for k in keys), f"送去 provider 的不是存著的 key：{keys}"


def test_masked_or_empty_key_without_a_connection_is_refused(setup_app, fake_driver):
    _app, client = setup_app
    r = client.post("/api/llm/connection/test", json={"vendor": "openai", "api_key": "****abcd", "model_name": "gpt-x"})
    assert r.status_code == 400
    assert fake_driver.seen == [], "遮罩文字被當成 key 送去 provider"


def test_setup_page_never_puts_the_key_into_the_input_and_sends_only_a_typed_key():
    js = (ROOT / "app/static/js/lava_setup.js").read_text(encoding="utf-8")
    assert not re.search(r"inputKey\.value\s*=\s*conn\.api_key", js), "設定頁把（遮罩過的）key 放進輸入框"
    assert not re.search(r"api_key:\s*inputKey\.value\b", js), "設定頁把輸入框的內容（可能是遮罩）原封不動送出"
