# Roothinks source maintenance contract
# 目的：R0-2 修正的端到端回歸測試（需要 Flask；本機無 Flask 時由 CI 執行）。
#   1. HTML 登入表單的 next=/\evil.example 不得導向站外（舊 _safe_next 會放行）。
#   2. 非 development 環境用範本 SECRET_KEY（CHANGE_ME_...）啟動必須失敗。
# 純函式部分見 test/unit/test_input_safety.py（不需要 Flask）。
# 驗證：python -m pytest test/unit/test_security_r0_flask.py -q
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture()
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    lock_root = tmp_path / "locks"
    lock_root.mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(lock_root))
    monkeypatch.chdir(tmp_path)
    from app import create_app, db
    from app.models import User

    application = create_app({
        "TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False, "RATELIMIT_ENABLED": False,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'r0.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'r0_manu.db'}"},
    })
    application.config["WTF_CSRF_CHECK_DEFAULT"] = False
    with application.app_context():
        db.create_all()
        u = User(username="r0user", email="r0user@test.local", system_role="user")
        u.set_password("password123")
        db.session.add(u)
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


@pytest.mark.parametrize("target", ["/\\evil.example", "//evil.example", "https://evil.example/"])
def test_login_next_cannot_redirect_offsite(app, target):
    c = app.test_client()
    r = c.post(f"/auth/login?next={target}", data={"email": "r0user@test.local", "password": "password123"})
    assert r.status_code in (302, 303)
    location = r.headers["Location"]
    assert "evil.example" not in location


def test_login_next_keeps_same_site_path(app):
    c = app.test_client()
    r = c.post("/auth/login?next=/study", data={"email": "r0user@test.local", "password": "password123"})
    assert r.status_code in (302, 303)
    assert r.headers["Location"].endswith("/study")


def test_placeholder_secret_key_rejected_outside_development(monkeypatch, tmp_path):
    for key in ("FLASK_ENV", "FLASK_DEBUG"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "CHANGE_ME_fixed_secret_key")
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    monkeypatch.chdir(tmp_path)
    from app import create_app
    with pytest.raises(RuntimeError, match="placeholder"):
        create_app({"TESTING": True})


def test_system_profile_is_for_system_admins_only(app):
    """Fix 7（r3d L5）：/api/literature/system_profile 會透露主機的 CPU 限制與工作數，一般登入者不能讀；系統管理者可以。"""
    from app import db
    from app.models import User
    with app.app_context():
        admin = User(username="r0admin", email="r0admin@test.local", system_role="admin")
        admin.set_password("password123")
        db.session.add(admin)
        db.session.commit()
    member = app.test_client()
    member.post("/auth/login", data={"email": "r0user@test.local", "password": "password123"})
    r = member.get("/api/literature/system_profile")
    assert r.status_code == 403, f"一般使用者讀到了主機資訊：{r.status_code} {r.get_data(as_text=True)[:200]}"
    assert b"cpu_limit" not in r.data
    boss = app.test_client()
    boss.post("/auth/login", data={"email": "r0admin@test.local", "password": "password123"})
    ok = boss.get("/api/literature/system_profile")
    assert ok.status_code == 200 and ok.get_json()["status"] == "success"
