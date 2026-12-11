# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_csrf_redirect.py
# 模組定位: R2-7（審查 F11）回歸測試：表單 CSRF 失敗時的導回位置不能由 Referer 決定站外目的地。
# 主要責任: 舊版 `redirect(request.referrer or ...)` 原樣使用用戶端送來的 Referer；現在只接受同 host 的站內路徑，
#           並經過與登入 next= 相同的 safe_next_url。
# 驗證: python -m pytest test/unit/test_csrf_redirect.py -q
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

    application = create_app({
        "TESTING": True, "AUTH_MODE": "none", "WTF_CSRF_ENABLED": True, "RATELIMIT_ENABLED": False,
        "SECRET_KEY": "csrf-redirect-test-secret",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'csrf.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'csrf_manu.db'}"},
    })
    yield application
    with application.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


def _post_without_token(app, referer):
    headers = {"Referer": referer} if referer is not None else {}
    return app.test_client().post("/study", data={"x": "1"}, headers=headers)


@pytest.mark.parametrize("referer", [
    "https://evil.example/phish",
    "http://evil.example/study",
    "//evil.example/study",
    "javascript:alert(1)",
    "http://localhost//evil.example/x",
    "http://localhost/\\evil.example",
    "http://localhost.evil.example/study",
])
def test_csrf_failure_never_redirects_offsite(app, referer):
    resp = _post_without_token(app, referer)
    assert resp.status_code == 303
    location = resp.headers["Location"]
    assert "evil.example" not in location, f"CSRF 失敗導向 {location!r}（Referer={referer!r}）"
    assert not location.lower().startswith("javascript:")


def test_csrf_failure_returns_to_same_site_page(app):
    resp = _post_without_token(app, "http://localhost/study?pid=P1-p")
    assert resp.status_code == 303
    assert resp.headers["Location"].endswith("/study?pid=P1-p")


def test_csrf_failure_without_referer_goes_home(app):
    resp = _post_without_token(app, None)
    assert resp.status_code == 303
    assert resp.headers["Location"] in ("/", "http://localhost/")
