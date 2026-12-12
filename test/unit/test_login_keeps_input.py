# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_login_keeps_input.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 U4）
# 目的: 登入失敗時表單保留使用者打的 Email（不保留密碼），游標移到密碼欄；回填的文字經過 escape；next 不會掉。
#   舊版失敗後 Email 欄被清空，使用者要整個重打（NN/g 錯誤訊息準則：保留使用者已輸入的內容）。
# 驗證: python -m pytest test/unit/test_login_keeps_input.py -q
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setenv("AUTH_MODE", "session")
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    monkeypatch.chdir(tmp_path)
    from app import create_app, db
    from app.models import User

    application = create_app({
        "TESTING": True, "WTF_CSRF_ENABLED": False, "RATELIMIT_ENABLED": False, "SECRET_KEY": "test-secret",
        "AUTH_MODE": "session",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'app.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'manu.db'}"},
    })
    application.config["WTF_CSRF_CHECK_DEFAULT"] = False
    with application.app_context():
        db.create_all()
        u = User(username="member", email="member@i.local", system_role="user")
        u.set_password("password123")
        db.session.add(u)
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


def _input(html, name):
    m = re.search(r'<input[^>]*name="%s"[^>]*>' % name, html, re.S)
    assert m, f"找不到 {name} 欄位"
    return m.group(0)


def test_wrong_password_keeps_the_email_and_focuses_the_password(app):
    resp = app.test_client().post("/auth/login?next=/study", data={"email": "member@i.local", "password": "wrong-one",
                                                                    "next": "/study"})
    html = resp.get_data(as_text=True)
    assert "Email 或密碼錯誤" in html
    email = _input(html, "email")
    assert 'value="member@i.local"' in email, f"登入失敗後 Email 被清空：{email}"
    assert "autofocus" not in email
    password = _input(html, "password")
    assert "wrong-one" not in html, "密碼不可以回填"
    assert "autofocus" in password, "Email 已填時游標應該在密碼欄"
    assert 'value="/study"' in _input(html, "next")


def test_returned_email_is_escaped(app):
    resp = app.test_client().post("/auth/login", data={"email": '"><script>alert(1)</script>', "password": "x"})
    html = resp.get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&#34;&gt;&lt;script&gt;" in _input(html, "email") or "&quot;&gt;&lt;script&gt;" in _input(html, "email")


def test_first_visit_focuses_the_email(app):
    html = app.test_client().get("/auth/login").get_data(as_text=True)
    assert "autofocus" in _input(html, "email") and 'value=""' in _input(html, "email")
