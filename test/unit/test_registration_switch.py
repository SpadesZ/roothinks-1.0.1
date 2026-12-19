# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_registration_switch.py
# 建立時間: 2026-12-19；版本: v1.0（Fix 8／Round 3 審查 e M3）
# 目的: 開放註冊要有開關，正式部署預設不是「任何人都能註冊並用共用的付費模型」：
#   1. ROOTHINKS_REGISTRATION=open｜invite｜closed；看不懂的值一律當 closed（fail-closed）；沒設定＝open（dev/測試照舊）。
#   2. closed：註冊頁說明「目前不開放註冊」、送出也不會建立帳號；登入頁不顯示「立即註冊」。
#   3. invite：要填對 ROOTHINKS_INVITE_CODE 才能註冊；沒設定邀請碼＝等於關閉。
#   4. 註冊失敗不透露某個 Email 是否已註冊（訊息不含「已被使用」，也不把 Email 寫進錯誤）。
#   5. 正式的 docker-compose.yml 預設 invite；本機開發 overlay 預設 open。
# 讀寫: 只用 in-memory sqlite；不呼叫任何模型。
# 驗證: python -m pytest test/unit/test_registration_switch.py -q
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _app(monkeypatch, mode=None, code=None):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    for key, value in (("ROOTHINKS_REGISTRATION", mode), ("ROOTHINKS_INVITE_CODE", code)):
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, value)
    from app import create_app, db
    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                      "SQLALCHEMY_BINDS": {"manuscript": "sqlite:///:memory:"}})
    with app.app_context():
        db.create_all()
    return app


def _register(client, email="new@example.com", invite=None):
    data = {"email": email, "password": "password123", "confirm_password": "password123"}
    if invite is not None:
        data["invite_code"] = invite
    return client.post("/auth/register", data=data, follow_redirects=False)


def _count(app, email="new@example.com"):
    from app.models import User
    with app.app_context():
        return User.query.filter_by(email=email).count()


def test_mode_parsing_fails_closed():
    from app.env_flags import registration_mode
    assert registration_mode({}) == "open"
    assert registration_mode({"ROOTHINKS_REGISTRATION": " Invite "}) == "invite"
    assert registration_mode({"ROOTHINKS_REGISTRATION": "closed"}) == "closed"
    assert registration_mode({"ROOTHINKS_REGISTRATION": "yes-please"}) == "closed"
    assert registration_mode({"ROOTHINKS_REGISTRATION": ""}) == "open"


def test_closed_registration_creates_no_account_and_says_so(monkeypatch):
    app = _app(monkeypatch, mode="closed")
    c = app.test_client()
    page = c.get("/auth/register").get_data(as_text=True)
    assert "目前不開放註冊" in page, "註冊關閉時，註冊頁沒有說明"
    assert 'name="password"' not in page, "註冊關閉時還顯示註冊表單"
    r = _register(c)
    assert r.status_code == 403, f"註冊關閉時送出表單回 {r.status_code}"
    assert _count(app) == 0, "註冊關閉時還是建立了帳號"
    login = c.get("/auth/login").get_data(as_text=True)
    assert "立即註冊" not in login, "註冊關閉時登入頁還顯示「立即註冊」"


def test_invite_mode_needs_the_right_code(monkeypatch):
    app = _app(monkeypatch, mode="invite", code="lab-2026-secret")
    c = app.test_client()
    page = c.get("/auth/register").get_data(as_text=True)
    assert 'name="invite_code"' in page, "邀請制的註冊頁沒有邀請碼欄位"
    for wrong in (None, "", "lab-2026"):
        r = _register(c, invite=wrong)
        assert r.status_code == 200 and _count(app) == 0, f"邀請碼 {wrong!r} 也註冊成功"
        assert "邀請碼不正確" in r.get_data(as_text=True)
    r = _register(c, invite="lab-2026-secret")
    assert r.status_code == 302 and _count(app) == 1, "邀請碼正確卻不能註冊"


def test_invite_mode_without_a_code_is_closed(monkeypatch):
    app = _app(monkeypatch, mode="invite", code=None)
    c = app.test_client()
    assert "目前不開放註冊" in c.get("/auth/register").get_data(as_text=True)
    assert _register(c, invite="").status_code == 403 and _count(app) == 0


def test_open_mode_still_registers_like_before(monkeypatch):
    app = _app(monkeypatch, mode=None)
    c = app.test_client()
    assert _register(c).status_code == 302 and _count(app) == 1
    assert "立即註冊" in app.test_client().get("/auth/login").get_data(as_text=True)


def test_duplicate_email_does_not_reveal_that_the_account_exists(monkeypatch):
    app = _app(monkeypatch, mode=None)
    c = app.test_client()
    assert _register(c, email="taken@example.com").status_code == 302
    c2 = app.test_client()
    body = _register(c2, email="Taken@Example.com").get_data(as_text=True)
    assert "已被使用" not in body, "註冊訊息透露了這個 Email 已經註冊過"
    assert "taken@example.com" not in body.split('value="')[0], "錯誤訊息裡寫出了 Email"
    assert "無法用這個 Email 註冊" in body, body[:400]
    assert _count(app, "taken@example.com") == 1


def _deploy_helpers():
    spec = importlib.util.spec_from_file_location("deploy_helpers", ROOT / "test" / "unit" / "test_deploy_entries_safe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_production_compose_defaults_to_invite_and_dev_overlay_to_open():
    d = _deploy_helpers()
    prod = d._merge(d.COMPOSE_COMBOS["plain_up"])["roothinks-paq"]["environment"]
    assert prod.get("ROOTHINKS_REGISTRATION") == "${ROOTHINKS_REGISTRATION:-invite}", prod.get("ROOTHINKS_REGISTRATION")
    assert prod.get("ROOTHINKS_INVITE_CODE") == "${ROOTHINKS_INVITE_CODE:-}"
    dev = d._merge(d.COMPOSE_COMBOS["dev"])["roothinks-paq"]["environment"]
    assert dev.get("ROOTHINKS_REGISTRATION") == "${ROOTHINKS_REGISTRATION:-open}", dev.get("ROOTHINKS_REGISTRATION")
