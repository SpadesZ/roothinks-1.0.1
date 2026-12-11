# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_dev_mode_protections.py
# 模組定位: R2-4（審查 F2）回歸測試：開發模式不能跳過正式環境的保護。
# 主要責任:
#   1. FLASK_ENV=development 或 FLASK_DEBUG=1 時，沒設 SECRET_KEY／FERNET_KEY、或用範本值，一律拒絕啟動
#      （舊版：dev 模式改用公開的固定金鑰 "dev-only-change-me"，也接受 CHANGE_ME_ 範本值）。
#   2. 開發模式預設仍是帳號登入（AUTH_MODE=session），網址參數 token 仍預設關閉。
#   3. 只有程式內 test_config 帶 TESTING 才能省略 SECRET_KEY，且拿到的是每次不同的隨機金鑰。
#   4. main.py 直接執行時，FLASK_DEBUG=1 也只綁 127.0.0.1（舊版會綁 0.0.0.0）。
# 維護提醒: 這些測試不傳 TESTING（除第 3 點），所以用 test_config 把 DB 指到 tmp_path，避免碰正式資料。
# 驗證: python -m pytest test/unit/test_dev_mode_protections.py -q
import runpy
import sys
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

GOOD_SECRET = "r2-4-test-" + "a1b2c3d4" * 6
DEV_SWITCHES = [{"FLASK_ENV": "development"}, {"FLASK_DEBUG": "1"}, {"APP_ENV": "local"}]


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for key in ("FLASK_ENV", "FLASK_DEBUG", "APP_ENV", "SECRET_KEY", "FERNET_KEY", "AUTH_MODE",
                "API_AUTH_ENABLED", "API_QUERY_TOKEN_ALLOWED", "CORS_ALLOWED_ORIGINS", "DATABASE_URL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("SOCKETIO_ASYNC_MODE", "threading")
    lock_root = tmp_path / "locks"
    lock_root.mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(lock_root))
    monkeypatch.chdir(tmp_path)


def _db_config(tmp_path):
    return {
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'dev.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'dev_manu.db'}"},
        "RATELIMIT_ENABLED": False,
    }


def _boot(tmp_path, extra=None):
    from app import create_app, db

    cfg = _db_config(tmp_path)
    cfg.update(extra or {})
    app = create_app(cfg)
    with app.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()
    return app


def _boot_outcome(tmp_path):
    try:
        app = _boot(tmp_path)
    except RuntimeError as exc:
        return "refused", str(exc)
    return "booted", app.config.get("SECRET_KEY")


@pytest.mark.parametrize("switch", DEV_SWITCHES, ids=lambda d: next(iter(d)))
def test_dev_mode_without_secret_key_refuses_to_start(monkeypatch, tmp_path, switch):
    for k, v in switch.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    outcome, detail = _boot_outcome(tmp_path)
    assert outcome == "refused", f"開發模式沒設 SECRET_KEY 仍啟動，session 用固定金鑰 {detail!r} 簽章"
    assert "SECRET_KEY" in detail


@pytest.mark.parametrize("switch", DEV_SWITCHES, ids=lambda d: next(iter(d)))
@pytest.mark.parametrize("placeholder", ["CHANGE_ME_fixed_secret_key", "dev-only-change-me", "changeme"])
def test_dev_mode_with_placeholder_secret_key_refuses_to_start(monkeypatch, tmp_path, switch, placeholder):
    for k, v in switch.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("SECRET_KEY", placeholder)
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    outcome, detail = _boot_outcome(tmp_path)
    assert outcome == "refused", f"開發模式接受了範本 SECRET_KEY {placeholder!r}"
    assert "placeholder" in detail


@pytest.mark.parametrize("switch", DEV_SWITCHES, ids=lambda d: next(iter(d)))
def test_dev_mode_without_fernet_key_refuses_to_start(monkeypatch, tmp_path, switch):
    for k, v in switch.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("SECRET_KEY", GOOD_SECRET)
    outcome, detail = _boot_outcome(tmp_path)
    assert outcome == "refused", "開發模式沒設 FERNET_KEY 仍啟動（provider API key 會以明文存放）"
    assert "FERNET_KEY" in detail


@pytest.mark.parametrize("switch", DEV_SWITCHES, ids=lambda d: next(iter(d)))
def test_dev_mode_keeps_login_and_url_token_protections(monkeypatch, tmp_path, switch):
    for k, v in switch.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("SECRET_KEY", GOOD_SECRET)
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    app = _boot(tmp_path)
    assert app.config["AUTH_MODE"] == "session", (
        f"開發模式預設 AUTH_MODE={app.config['AUTH_MODE']!r}：沒設任何認證變數就變成免登入"
    )
    assert app.config["API_QUERY_TOKEN_ALLOWED"] is False
    assert app.config["SECRET_KEY"] == GOOD_SECRET


def test_dev_mode_login_guard_redirects_anonymous_user(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.setenv("SECRET_KEY", GOOD_SECRET)
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    app = _boot(tmp_path)
    resp = app.test_client().get("/study")
    assert resp.status_code in (301, 302, 303, 401), f"開發模式匿名請求 /study 得到 {resp.status_code}"
    if resp.status_code != 401:
        assert "/auth/login" in resp.headers["Location"]


def test_testing_without_secret_key_gets_random_ephemeral_key(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    first = _boot(tmp_path, {"TESTING": True}).config["SECRET_KEY"]
    second = _boot(tmp_path, {"TESTING": True}).config["SECRET_KEY"]
    assert first != "dev-only-change-me", "TESTING 沒設 SECRET_KEY 時仍用公開的固定值"
    assert first != second and len(first) >= 32


def test_testing_flag_from_environment_does_not_exempt_keys(monkeypatch, tmp_path):
    # TESTING 豁免只能來自程式內 test_config；環境變數 TESTING=1 不算。
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.setenv("TESTING", "1")
    outcome, _ = _boot_outcome(tmp_path)
    assert outcome == "refused"


@pytest.mark.parametrize("debug", ["0", "1"])
def test_main_entry_binds_loopback_by_default(monkeypatch, debug):
    import app as app_pkg

    monkeypatch.setenv("FLASK_DEBUG", debug)
    monkeypatch.delenv("FLASK_HOST", raising=False)
    seen = {}
    monkeypatch.setattr(app_pkg, "create_app", lambda *a, **k: object())
    monkeypatch.setattr(app_pkg.socketio, "run", lambda app, **kw: seen.update(kw))
    runpy.run_path(str(PROJECT_ROOT / "main.py"), run_name="__main__")
    assert seen.get("host") == "127.0.0.1", f"FLASK_DEBUG={debug} 時 main.py 綁在 {seen.get('host')!r}"
