# Roothinks source maintenance contract
# 檔案路徑: app/auth/cli.py
# 建立時間: 2026-12-22；版本: v1.0（Fix 9／審查 r3f M2）
# 模組定位: 維運指令（Flask CLI）。註冊是邀請制或關閉時，管理者用它建立帳號與第一個系統管理者。
# 主要責任:
#   flask create-user EMAIL [--admin] [--password-stdin]
#     - 建立帳號（規則和網頁註冊相同：Email 格式、密碼至少 8 字、Email 不分大小寫唯一）。
#     - --admin：給 system_role=admin（/setup 需要）。Email 已有帳號時加 --admin＝把它升成管理者（不改密碼）。
#     - 密碼：預設互動輸入兩次（不顯示）；--password-stdin 從標準輸入讀一行（給 docker exec -T 或腳本用）。
# 呼叫方式: 在 app 的環境裡（Docker 映像已設 FLASK_APP=main.py）：
#   docker compose exec roothinks-paq flask create-user boss@example.com --admin
# 安全邊界: 密碼不能寫在命令列參數（會留在 shell 歷史與程序列表）；指令不印密碼；失敗時不寫入任何東西、exit code 1。
# 驗證: python -m pytest test/unit/test_create_user_cli.py -q
import sys

import click
from flask import Flask
from flask.cli import with_appcontext

from app import db
from app.models import SYSTEM_ROLE_ADMIN, SYSTEM_ROLE_USER, User


def _fail(message: str) -> None:
    click.echo(f"沒有建立：{message}")
    sys.exit(1)


@click.command("create-user")
@click.argument("email")
@click.option("--admin", "make_admin", is_flag=True, help="給系統管理者權限（可以開 /setup 設定模型連線）。")
@click.option("--password-stdin", is_flag=True, help="從標準輸入讀密碼（一行），不互動詢問。")
@with_appcontext
def create_user_command(email: str, make_admin: bool, password_stdin: bool) -> None:
    """建立帳號（或用 --admin 建立／升級系統管理者）。密碼不從命令列參數拿。"""
    # 用網頁註冊同一份規則（Email 格式、密碼最短長度），兩邊不會各寫一套而走樣。
    # 為什麼密碼不能是命令列參數、為什麼這樣問密碼：EVIDENCE.md §RT-R3F-M2。
    from app.auth.routes import _PASSWORD_MIN_LEN, is_valid_email

    if not is_valid_email(email):
        _fail(f"「{email[:80]}」不是有效的 Email。")
    normalized = User.normalize_email(email)
    existing = User.find_by_email(normalized)
    if existing is not None:
        if not make_admin:
            _fail(f"{normalized} 已經有帳號了。要讓它成為管理者，加上 --admin。")
        if existing.system_role == SYSTEM_ROLE_ADMIN:
            click.echo(f"{normalized} 已經是系統管理者，沒有改動。")
            return
        existing.system_role = SYSTEM_ROLE_ADMIN
        db.session.commit()
        click.echo(f"已把 {normalized} 升成系統管理者（密碼沒有改）。")
        return

    if password_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        password = click.prompt("密碼", hide_input=True, confirmation_prompt="再輸入一次密碼", err=True)
    if len(password) < _PASSWORD_MIN_LEN:
        _fail(f"密碼至少需 {_PASSWORD_MIN_LEN} 個字元。")

    user = User(email=normalized, username=User.derive_username(normalized),
                system_role=SYSTEM_ROLE_ADMIN if make_admin else SYSTEM_ROLE_USER)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    role = "系統管理者" if make_admin else "一般使用者"
    click.echo(f"已建立帳號 {normalized}（{role}）。請把登入方式用安全的管道告訴本人。")


def register_cli(app: Flask) -> None:
    app.cli.add_command(create_user_command)
