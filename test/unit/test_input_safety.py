# Roothinks source maintenance contract
# 目的：R0-2 掃描找到的問題之回歸測試（不需要 Flask；以檔案路徑載入純函式模組）。
#   1. 登入後 next 參數：/\evil、//evil、控制字元、絕對網址一律拒絕（舊 _safe_next 放行 /\evil.example）。
#   2. UniMERNet 指令：不經 shell，文件來的 seq_id／路徑不能注入指令（舊碼 shell=True）。
#   3. docx 附件：解壓大小超過上限就拒讀（舊碼 zf.read 無上限，zip bomb）。
#   4. SECRET_KEY：範本佔位值（compose 的 CHANGE_ME_...）在正式環境啟動即失敗；與 deploy_preflight 判斷一致。
# 驗證：python -m pytest test/unit/test_input_safety.py -q
import importlib.util
import io
from pathlib import Path
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def safety():
    return _load("app/input_safety.py", "roothinks_input_safety_under_test")


@pytest.fixture(scope="module")
def flags():
    return _load("app/env_flags.py", "roothinks_env_flags_under_test2")


# ---- 1. open redirect -------------------------------------------------------

@pytest.mark.parametrize("value", ["/", "/dashboard", "/study/project/P1-p?pid=P1-p", "/a/b#c"])
def test_safe_next_allows_same_site_paths(safety, value):
    assert safety.safe_next_url(value) == value


@pytest.mark.parametrize("value", [
    None, "", "//evil.example", "/\\evil.example", "\\\\evil.example", "/\t/evil.example", "/\n/evil.example",
    "https://evil.example/", "javascript:alert(1)", "evil.example", " /dashboard", "/x\x00y", "/\x7f",
])
def test_safe_next_rejects_offsite_and_obfuscated_targets(safety, value):
    assert safety.safe_next_url(value) is None


def test_auth_routes_delegate_to_safe_next_url():
    text = (ROOT / "app" / "auth" / "routes.py").read_text(encoding="utf-8")
    assert "return safe_next_url(next_url)" in text


# ---- 2. no shell for the UniMERNet command ---------------------------------

def test_command_argv_keeps_injected_fields_as_single_arguments(safety):
    evil = 'eq1"; touch /tmp/pwned; echo "'
    argv = safety.build_command_argv("python run.py --image {image} --seq {seq_id}", "/tmp/x.png",
                                     image="/tmp/a b.png", seq_id=evil, page=1, bbox="[1,2]", page_w=1, page_h=1)
    assert argv == ["python", "run.py", "--image", "/tmp/a b.png", "--seq", evil]


def test_command_argv_without_placeholder_appends_image(safety):
    assert safety.build_command_argv("unimernet --json", "/tmp/$(id).png") == ["unimernet", "--json", "/tmp/$(id).png"]


def test_command_argv_rejects_empty_template(safety):
    with pytest.raises(ValueError):
        safety.build_command_argv("   ", "/tmp/x.png")


def test_latex_ocr_no_longer_uses_shell():
    text = (ROOT / "app" / "core_pro" / "literature" / "literature_latex_ocr.py").read_text(encoding="utf-8")
    assert "shell=True" not in text and "build_command_argv(" in text


def test_no_shell_true_in_app_package():
    offenders = [str(p.relative_to(ROOT)) for p in (ROOT / "app").rglob("*.py")
                 if "shell=True" in p.read_text(encoding="utf-8", errors="ignore")]
    assert offenders == []


# ---- 3. zip bomb -----------------------------------------------------------

def _zip(**members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return zipfile.ZipFile(io.BytesIO(buf.getvalue()))


def test_read_zip_member_limited_reads_small_member(safety):
    zf = _zip(**{"word/document.xml": b"<w:t>hi</w:t>"})
    assert safety.read_zip_member_limited(zf, "word/document.xml", 1024) == b"<w:t>hi</w:t>"


def test_read_zip_member_limited_rejects_bomb(safety):
    zf = _zip(**{"word/document.xml": b"\0" * (2 * 1024 * 1024)})  # 壓縮後只有幾 KB
    with pytest.raises(safety.ZipMemberTooLarge):
        safety.read_zip_member_limited(zf, "word/document.xml", 1024 * 1024)


def test_read_zip_member_limited_does_not_trust_declared_size(safety):
    zf = _zip(**{"a.xml": b"x" * 4096})
    zf.getinfo("a.xml").file_size = 10  # 偽造標頭的宣告大小：不能因此讀出超過上限的資料
    with pytest.raises((safety.ZipMemberTooLarge, zipfile.BadZipFile)):
        safety.read_zip_member_limited(zf, "a.xml", 100)


def test_docx_reader_uses_size_limited_reads():
    text = (ROOT / "app" / "llm_service" / "matching_tasks" / "task_8drafter.py").read_text(encoding="utf-8")
    assert "zf.read(" not in text and "read_zip_member_limited(" in text


# ---- 4. placeholder SECRET_KEY ---------------------------------------------

@pytest.mark.parametrize("value", ["", "CHANGE_ME_fixed_secret_key", "change_me", "changeme123", "dev-only-change-me",
                                   "<strong-random>", "replace_me", "placeholder"])
def test_placeholder_secrets_are_detected(flags, value):
    assert flags.is_placeholder_secret(value) is True


@pytest.mark.parametrize("value", ["9f2c4e1a7b3d6e8f0a1b2c3d4e5f60718293a4b5c6d7e8f9", "s3cr3t-Value-From-Vault"])
def test_real_secrets_are_not_placeholders(flags, value):
    assert flags.is_placeholder_secret(value) is False


@pytest.mark.parametrize("value", ["", "CHANGE_ME_fixed_secret_key", "change_me", "dev-only-change-me", "<x>",
                                   "replace-me-now", "https://your-domain.example", "abc", "9f2c4e1a7b3d6e8f"])
def test_placeholder_rule_matches_deploy_preflight(flags, value):
    sys.path.insert(0, str(ROOT))
    import deploy_preflight as dp
    assert flags.is_placeholder_secret(value) is dp._is_placeholder(value)


def test_create_app_rejects_placeholder_secret_in_every_mode():
    # R2-4（審查 F2）：舊版這裡鎖住 "not is_dev"，等於把「開發模式接受範本金鑰」寫成規格。
    # 現在範本值在任何模式都拒絕，也不再有固定的 dev 金鑰。行為測試見 test_dev_mode_protections.py。
    text = (ROOT / "app" / "__init__.py").read_text(encoding="utf-8")
    assert "if secret_key and is_placeholder_secret(secret_key):" in text
    assert "not is_dev and is_placeholder_secret" not in text
    assert 'secret_key = "dev-only-change-me"' not in text


def test_gcp_compose_has_no_secret_fallback():
    text = (ROOT / "docker-compose.gcp.yml").read_text(encoding="utf-8")
    assert "CHANGE_ME_fixed_secret_key" not in text and "${SECRET_KEY:?" in text and "${FERNET_KEY:?" in text
