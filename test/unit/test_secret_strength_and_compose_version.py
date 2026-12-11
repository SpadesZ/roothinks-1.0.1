# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_secret_strength_and_compose_version.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
# 模組定位: Round 2 第二輪審查 L5（弱密鑰）與 L3（Compose 版本）的回歸測試。
# 主要責任:
#   1. 正式環境（非 dev、非程式內 TESTING）的 create_app 拒絕 `dev`、`secret`、`x`*40 這類非範本但很弱的 SECRET_KEY。
#   2. 夠強的隨機密鑰照常啟動；dev 模式只記警告（開發機）。
#   3. deploy_preflight 的 SECRET_KEY 判斷與 app 一致；Compose < 2.24 時 FAIL。
# 維護邊界: 不連網路、不寫 repo 的 data/（DATABASE_URL 指到 tmp_path）。
import secrets

import pytest
from cryptography.fernet import Fernet

import deploy_preflight as dp

WEAK = ["dev", "secret", "x" * 40, "abababababababababababababababababab", "0123456789" * 2]


@pytest.fixture
def prod_env(tmp_path, monkeypatch):
    for k in ("FLASK_ENV", "APP_ENV", "FLASK_DEBUG", "TESTING"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("FLASK_ENV", "production")
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'app.db'}")
    monkeypatch.setenv("DATA_ROOT", str(tmp_path / "data"))
    return monkeypatch


@pytest.mark.parametrize("weak", WEAK)
def test_production_refuses_weak_non_placeholder_secret(prod_env, weak):
    from app import create_app

    prod_env.setenv("SECRET_KEY", weak)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app()


@pytest.mark.parametrize("weak", WEAK)
def test_weak_secret_reason_flags_the_review_examples(weak):
    from app.env_flags import weak_secret_reason

    assert weak_secret_reason(weak)
    assert dp._is_placeholder(weak) or dp.weak_secret_reason(weak), "preflight 與 app 判斷不一致"


def test_random_secret_is_strong():
    from app.env_flags import weak_secret_reason

    for _ in range(20):
        assert weak_secret_reason(secrets.token_urlsafe(32)) is None
        assert weak_secret_reason(secrets.token_hex(32)) is None



@pytest.mark.parametrize("out,level", [("2.23.3", "FAIL"), ("v2.20.2-desktop.1", "FAIL"),
                                       ("2.24.0", "PASS"), ("5.8.1", "PASS"), ("", "FAIL")])
def test_preflight_compose_version_gate(monkeypatch, tmp_path, out, level):
    monkeypatch.setattr(dp, "_run_cmd", lambda cmd, cwd: (0 if out else 1, out, ""))
    rep = dp.Reporter()
    dp._check_compose_version(rep, tmp_path)
    item = [i for i in rep.items if i.name == "Docker Compose version"][0]
    assert item.level == level, item.detail


def test_base_compose_file_states_the_minimum_version():
    text = (dp.Path(dp.__file__).parent / "docker-compose.yml").read_text(encoding="utf-8")
    assert "required: false" in text and "v2.24" in text


def test_production_accepts_a_random_secret(prod_env):
    from app import create_app

    prod_env.setenv("SECRET_KEY", secrets.token_urlsafe(48))
    try:
        create_app()
    except RuntimeError as exc:  # 後面其他正式環境檢查（例如 API token）可以失敗，但不能是密鑰強度
        assert "SECRET_KEY" not in str(exc), exc
