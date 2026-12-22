# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_create_user_cli.py
# 建立時間: 2026-12-22；版本: v1.0（Fix 9／審查 r3f M2）
# 模組定位: 註冊是邀請制或關閉時，管理者要有辦法建立帳號與第一個系統管理者（/setup 需要 system_role=admin）。
# 主要責任:
#   1. `flask create-user EMAIL [--admin] [--password-stdin]`：建立帳號；--admin 給系統管理者；已有帳號加 --admin＝升成管理者。
#   2. 和網頁註冊相同的規則：Email 格式、密碼至少 8 字、Email 不分大小寫唯一；失敗時不建立任何東西、exit code 非 0。
#   3. 密碼不從命令列參數拿（會進 shell 歷史），也不印出來。
#   4. 文件與「不開放註冊」的頁面說的是真的：HANDOFF 寫怎麼建立第一個管理者；關閉模式不叫人去拿不存在的邀請碼。
# 安全邊界: tmp DB、假帳號、假密碼；不連任何外部服務。
# 驗證: python -m pytest test/unit/test_create_user_cli.py -q
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "Synthetic-pass-123"


@pytest.fixture
def cli_app(tmp_path, monkeypatch):
    monkeypatch.setenv("FLASK_ENV", "development")
    from app import create_app, db

    app = create_app({
        "TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False, "RATELIMIT_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'main.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'manu.db'}"},
        "REGISTRATION_MODE": "closed",
    })
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


def _user(app, email):
    from app.models import User

    with app.app_context():
        u = User.find_by_email(email)
        return None if u is None else {"role": u.system_role, "ok": u.check_password(PASSWORD), "active": u.is_active}


def _run(app, *args, stdin=PASSWORD + "\n"):
    return app.test_cli_runner().invoke(args=list(args), input=stdin)


def test_create_first_admin_from_the_command_line(cli_app):
    res = _run(cli_app, "create-user", "Boss@Example.invalid", "--admin", "--password-stdin")
    assert res.exit_code == 0, f"建立第一個管理者失敗：{res.output!r}"
    assert _user(cli_app, "boss@example.invalid") == {"role": "admin", "ok": True, "active": True}
    assert PASSWORD not in res.output, "指令把密碼印出來了"
    assert "boss@example.invalid" in res.output and "管理者" in res.output

    # 管理者能用這個帳號登入，並打開 /setup（需要 system_role=admin）。
    client = cli_app.test_client()
    r = client.post("/auth/login", data={"email": "boss@example.invalid", "password": PASSWORD})
    assert r.status_code in (302, 303)
    assert client.get("/api/llm/connection/list").status_code == 200


def test_create_regular_user_and_prompted_password(cli_app):
    res = _run(cli_app, "create-user", "member@example.invalid", stdin=f"{PASSWORD}\n{PASSWORD}\n")
    assert res.exit_code == 0, res.output
    assert _user(cli_app, "member@example.invalid") == {"role": "user", "ok": True, "active": True}
    assert PASSWORD not in res.output


@pytest.mark.parametrize("email,password,why", [
    ("not-an-email", PASSWORD, "Email"),
    ("short@example.invalid", "short", "8"),
])
def test_bad_input_creates_nothing(cli_app, email, password, why):
    res = _run(cli_app, "create-user", email, "--password-stdin", stdin=password + "\n")
    assert res.exit_code != 0, f"錯誤的輸入卻建立成功：{res.output!r}"
    assert why in res.output
    from app.models import User

    with cli_app.app_context():
        assert User.query.count() == 0


def test_existing_email_is_refused_unless_promoting_to_admin(cli_app):
    assert _run(cli_app, "create-user", "someone@example.invalid", "--password-stdin").exit_code == 0
    res = _run(cli_app, "create-user", "SOMEONE@example.invalid", "--password-stdin")
    assert res.exit_code != 0 and "已經有" in res.output, f"重複的 Email 沒有被擋：{res.output!r}"
    res = _run(cli_app, "create-user", "someone@example.invalid", "--admin", stdin="")
    assert res.exit_code == 0, res.output
    assert _user(cli_app, "someone@example.invalid")["role"] == "admin", "已有帳號加 --admin 沒有升成管理者"


def test_password_is_never_a_command_line_argument(cli_app):
    res = _run(cli_app, "create-user", "x@example.invalid", "--password", PASSWORD)
    assert res.exit_code != 0, "密碼可以直接寫在命令列（會留在 shell 歷史）"


def test_docs_and_closed_page_tell_the_truth():
    handoff = (ROOT / "docs/commercial-grade/HANDOFF.md").read_text(encoding="utf-8")
    assert "flask create-user" in handoff and "--admin" in handoff, "HANDOFF 沒有寫怎麼建立帳號與第一個管理者"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "flask create-user" in readme, "README 沒有寫第一次部署怎麼建立管理者"
    page = (ROOT / "app/templates/auth/register.html").read_text(encoding="utf-8")
    closed = page.split("{% if registration_mode == 'closed' %}", 1)[1].split("{% else %}", 1)[0]
    assert "邀請碼" not in closed, "關閉註冊的頁面叫人去拿邀請碼，但關閉模式根本不收邀請碼"
