# Roothinks source maintenance contract
# 目的：R0-1 回歸測試——網址參數 token（?access_token=／?token=）預設關閉，只能用環境變數明確打開。
#   1. app/env_flags.py 是純函式：未設定、空字串、無法辨識的值一律拒絕；只有明確真值才允許。
#   2. create_app 與 app/security.py 都用「預設拒絕」：設定缺漏時不會退回允許。
#   3. deploy_preflight：未設定為 PASS，明確設 1 為 WARN。
# 這個檔案不需要 Flask（以檔案路徑載入 env_flags，不經過 app/__init__.py），CI 與無 Flask 的環境都能跑。
# 驗證：python -m pytest test/unit/test_env_flags.py -q
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_env_flags():
    spec = importlib.util.spec_from_file_location("roothinks_env_flags_under_test", ROOT / "app" / "env_flags.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("environ", [{}, {"API_QUERY_TOKEN_ALLOWED": ""}, {"API_QUERY_TOKEN_ALLOWED": "0"},
                                     {"API_QUERY_TOKEN_ALLOWED": "false"}, {"API_QUERY_TOKEN_ALLOWED": "maybe"},
                                     {"API_QUERY_TOKEN_ALLOWED": " off "}])
def test_query_token_disallowed_unless_explicitly_enabled(environ):
    assert _load_env_flags().query_token_allowed(environ) is False


@pytest.mark.parametrize("raw", ["1", "true", "YES", " on "])
def test_query_token_opt_in_via_env(raw):
    assert _load_env_flags().query_token_allowed({"API_QUERY_TOKEN_ALLOWED": raw}) is True


def test_env_flags_module_does_not_import_flask():
    text = (ROOT / "app" / "env_flags.py").read_text(encoding="utf-8")
    assert "import flask" not in text.lower() and "from flask" not in text.lower()


def test_create_app_and_request_guard_default_to_reject():
    init = (ROOT / "app" / "__init__.py").read_text(encoding="utf-8")
    assert "API_QUERY_TOKEN_ALLOWED=query_token_allowed(os.environ)" in init
    assert '_to_bool(os.environ.get("API_QUERY_TOKEN_ALLOWED"), True)' not in init
    sec = (ROOT / "app" / "security.py").read_text(encoding="utf-8")
    assert 'config.get("API_QUERY_TOKEN_ALLOWED", True)' not in sec, "設定缺漏時不得退回允許網址 token"
    assert sec.count('config.get("API_QUERY_TOKEN_ALLOWED", False)') == 2  # HTTP 與 Socket 兩處


@pytest.mark.parametrize("env,level", [({}, "PASS"), ({"API_QUERY_TOKEN_ALLOWED": "0"}, "PASS"),
                                       ({"API_QUERY_TOKEN_ALLOWED": "1"}, "WARN")])
def test_deploy_preflight_reports_query_token_default_off(monkeypatch, env, level):
    sys.path.insert(0, str(ROOT))
    import deploy_preflight as dp
    for key in ("SESSION_COOKIE_SECURE", "API_QUERY_TOKEN_ALLOWED"):
        monkeypatch.delenv(key, raising=False)
    reporter = dp.Reporter()
    dp._check_security_env(reporter, dict(env, API_AUTH_ENABLED="1"))
    got = {it.name: it.level for it in reporter.items if it.name == "API_QUERY_TOKEN_ALLOWED"}
    assert got == {"API_QUERY_TOKEN_ALLOWED": level}
