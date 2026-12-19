# 檔案路徑: app/auth/routes.py
# 產生時間: 2026-07-26 00:35 +08:00
# 版本: v2.3（20261219 Fix 8 r3e M3：註冊開關 open／invite／closed；註冊失敗不透露 Email 是否已註冊）
#       v2.2（20261212 Fix 7 L1：註冊失敗保留 Email、錯誤標在出錯的欄位；v2.1 Round 3 U4：登入失敗保留已輸入的 Email 與 next）
# 模組定位:
#   Auth blueprint 路由：HTML 表單（register/login/logout/account）
#   與 JSON API（/api/auth/login, /api/auth/logout, /api/auth/me）。
# 主要責任:
#   1. GET/POST /auth/register — 以 email 註冊；username 由 email 前綴自動產生。
#   2. GET/POST /auth/login    — 以 email 登入，支援 next 參數防 open redirect。
#   3. POST /auth/logout       — 登出（HTML）。
#   4. GET/POST /auth/account  — 改密碼（需驗舊密碼，新密碼 >= 8 字元）。
#   5. POST /api/auth/login    — JSON 登入，供前端 JS 呼叫（auth_api_bp）。
#   6. POST /api/auth/logout   — JSON 登出（auth_api_bp）。
#   7. GET  /api/auth/me       — 回傳當前使用者 dict 或 401（auth_api_bp）。
# 呼叫來源:
#   瀏覽器表單；dashboard.js 的 /api/auth/me；test/unit/test_auth_basic.py、
#   test/unit/test_email_auth.py。
# 輸入輸出契約:
#   - /auth/register POST: email, password, confirm_password
#   - /auth/login    POST: email, password, next
#   - /api/auth/login body: {"email": str, "password": str}
#     （亦接受 "username" 鍵承載 email，供舊呼叫端相容）
# 安全邊界:
#   - 表單路由的 POST 已由 _auth_guard 的 csrf.protect() 保護；
#     API 路由（/api/*）不走 csrf.protect()，由前端帶 session cookie 驗證。
#   - next 參數只允許站內相對路徑（不以 http 起頭，不含 //），防 open redirect。
#   - 登入查詢一律經 User.find_by_email()（內含小寫正規化），避免同 email
#     以不同大小寫繞出兩個帳號。
#   - 帳號不存在與密碼錯誤回傳相同訊息，不透露 email 是否已註冊。
# 維護提醒:
#   - email 格式不符時，註冊與登入都回同一句「請使用mail格式註冊」（產品指定字串，
#     前後端一致；修改前請確認 test_email_auth.py）。
#   - username 不再由使用者輸入，改由 User.derive_username() 產生並自動去重。
#   - 密碼最短 8 字元（註冊與 account 改密碼皆強制）。
#   - auth_bp url_prefix="/auth"；auth_api_bp url_prefix="/api/auth"。
# 驗證方式:
#   python -m pytest test/unit/test_auth_basic.py test/unit/test_email_auth.py -q
# ------------------------------------------------------------------------------
import hmac
import logging
import re

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db, limiter
from app.models import User
from app.input_safety import safe_next_url

LOGGER = logging.getLogger("auth")

# 實用取向的 email 格式驗證：要求 local@domain.tld，不接受空白與多個 @。
# 不追求 RFC 5322 完整性——過度嚴格的正規表達式會誤擋合法位址。
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,}$")

# 產品指定的格式錯誤提示字串；註冊與登入共用。
EMAIL_FORMAT_ERROR = "請使用mail格式註冊"

_EMAIL_MAX_LEN = 254
_PASSWORD_MIN_LEN = 8


def is_valid_email(raw: str) -> bool:
    """email 格式是否合法。長度上限依 RFC 5321 取 254。"""
    value = str(raw or "").strip()
    if not value or len(value) > _EMAIL_MAX_LEN:
        return False
    return _EMAIL_RE.fullmatch(value) is not None


def _start_activity_session(user) -> None:
    """
    登入成功後開一筆活動紀錄，供 mentor 統計「上線次數／停留時間」。

    寫入失敗只記 log 不中斷登入 —— 統計是附加價值，不該讓使用者登不進來。
    """
    from flask import session as flask_session
    from app.models import UserSession
    from app.routes import ACTIVITY_SESSION_KEY
    from uuid import uuid4
    flask_session['_auth_session_ref'] = uuid4().hex

    try:
        row = UserSession(user_id=user.id)
        db.session.add(row)
        db.session.commit()
        flask_session[ACTIVITY_SESSION_KEY] = row.id
    except Exception:
        db.session.rollback()
        LOGGER.warning("建立活動 session 失敗 user_id=%s", user.id, exc_info=True)


def _end_activity_session() -> None:
    """登出時結算目前的活動紀錄。"""
    from flask import session as flask_session
    from app.models import UserSession,RevisionLog
    from app.security import auth_session_ref
    from app.routes import ACTIVITY_SESSION_KEY

    session_id = flask_session.pop(ACTIVITY_SESSION_KEY, None)
    if current_user.is_authenticated:
        db.session.add(RevisionLog(pid='',user_id=current_user.id,entity_type='auth_session',
            entity_ref=auth_session_ref(),action='logout',summary='Explicit session logout'))
        # 登出撤銷須持久保存，不能把統計寫入失敗當成撤銷成功。
        db.session.commit()
    if not session_id:return
    try:
        row = db.session.get(UserSession, session_id)
        if row is not None:
            row.close()
            db.session.commit()
    except Exception:
        db.session.rollback()
        LOGGER.warning("結算活動 session 失敗 id=%s", session_id, exc_info=True)

# Blueprint imported from __init__ (html routes)
from app.auth import auth_bp

# Separate blueprint for JSON API — no CSRF, url_prefix=/api/auth
auth_api_bp = Blueprint("auth_api", __name__, url_prefix="/api/auth")


def _safe_next(next_url: str | None) -> str | None:
    """只允許站內絕對路徑（單一 / 開頭），防止 open redirect。

    舊版只擋 // 與 scheme，`/\\evil.example` 會被瀏覽器正規化成 //evil.example 而放行；
    判斷移到 app/input_safety.safe_next_url（純函式，有回歸測試）。
    """
    return safe_next_url(next_url)


# ---------------------------------------------------------------------------
# HTML routes  (auth_bp, url_prefix="/auth")
# ---------------------------------------------------------------------------


# Fix 8（r3e M3）：註冊失敗統一用這句，不透露這個 Email 是否已經有帳號
#（登入本來就不透露；舊版註冊會回「Email「x」已被使用」）。
REGISTER_EMAIL_UNAVAILABLE = "無法用這個 Email 註冊。如果你已經有帳號，請直接登入；忘記密碼請聯絡管理者。"
INVITE_CODE_ERROR = "邀請碼不正確。請向管理者索取邀請碼。"


def effective_registration_mode() -> str:
    """回傳 open／invite／closed。invite 但沒設定邀請碼＝closed（沒有人能拿到碼）。"""
    mode = str(current_app.config.get("REGISTRATION_MODE") or "open").strip().lower()
    if mode not in ("open", "invite", "closed"):
        return "closed"
    if mode == "invite" and not str(current_app.config.get("REGISTRATION_INVITE_CODE") or "").strip():
        return "closed"
    return mode


def _invite_ok(raw: str) -> bool:
    expected = str(current_app.config.get("REGISTRATION_INVITE_CODE") or "").strip()
    given = str(raw or "").strip()
    return bool(expected) and hmac.compare_digest(given.encode("utf-8"), expected.encode("utf-8"))


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    mode = effective_registration_mode()
    if mode == "closed":
        # 不開放註冊：頁面說清楚，送出也不建立帳號。
        status = 403 if request.method == "POST" else 200
        return render_template("auth/register.html", registration_mode=mode, error=None,
                               error_field=None, email=""), status

    error = None
    error_field = None  # Fix 7 L1：錯誤顯示在哪一欄旁邊
    email_raw = ""
    if request.method == "POST":
        email_raw = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if mode == "invite" and not _invite_ok(request.form.get("invite_code")):
            error, error_field = INVITE_CODE_ERROR, "invite_code"
        elif not is_valid_email(email_raw):
            error, error_field = EMAIL_FORMAT_ERROR, "email"
        elif password != confirm:
            error, error_field = "兩次密碼不一致。", "confirm_password"
        elif len(password) < _PASSWORD_MIN_LEN:
            error, error_field = f"密碼至少需 {_PASSWORD_MIN_LEN} 個字元。", "password"
        elif User.find_by_email(email_raw) is not None:
            error, error_field = REGISTER_EMAIL_UNAVAILABLE, "email"
        else:
            email = User.normalize_email(email_raw)
            # username 不再由使用者輸入；以 email 前綴產生顯示名並自動去重。
            user = User(email=email, username=User.derive_username(email))
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            _start_activity_session(user)
            flash("註冊成功，歡迎！", "success")
            return redirect(url_for("main.index"))

    # 失敗時把 Email 放回表單（密碼與邀請碼一律不放回）；樣板會 escape。
    return render_template("auth/register.html", registration_mode=mode, error=error,
                           error_field=error_field, email=email_raw[:254])


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("15 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        next_url = _safe_next(request.args.get("next"))
        return redirect(next_url or url_for("main.index"))

    error = None
    email_raw = ""
    if request.method == "POST":
        email_raw = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        next_url = _safe_next(request.form.get("next") or request.args.get("next"))

        if not is_valid_email(email_raw):
            # 格式就錯的話直接指出格式問題，不必浪費一次查詢。
            error = EMAIL_FORMAT_ERROR
        else:
            user = User.find_by_email(email_raw)
            if user and user.is_active and user.check_password(password):
                login_user(user)
                _start_activity_session(user)
                return redirect(next_url or url_for("main.index"))
            # 帳號不存在與密碼錯誤共用同一訊息，不透露該 email 是否已註冊。
            error = "Email 或密碼錯誤。"

    # 失敗時把使用者打的 Email 放回表單（密碼不放），next 也照原樣帶回；樣板會 escape。
    next_val = request.form.get("next") or request.args.get("next", "")
    return render_template("auth/login.html", error=error, next=next_val, email=email_raw[:254],
                           registration_mode=effective_registration_mode())


@auth_bp.route("/logout", methods=["POST"])
def logout():
    # 先結算活動紀錄再登出，否則拿不到 session 中的 activity id。
    _end_activity_session()
    logout_user()
    flash("已登出。", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/account", methods=["GET", "POST"])
@login_required
def account():
    error = None
    error_field = None  # Fix 8（r3e L6）：錯誤放在出錯的欄位旁，不是只在頁首
    success = None
    if request.method == "POST":
        old_pw = request.form.get("old_password") or ""
        new_pw = request.form.get("new_password") or ""
        confirm = request.form.get("confirm_password") or ""

        if not current_user.check_password(old_pw):
            error, error_field = "舊密碼錯誤。", "old_password"
        elif len(new_pw) < _PASSWORD_MIN_LEN:
            error, error_field = f"新密碼至少需 {_PASSWORD_MIN_LEN} 個字元。", "new_password"
        elif new_pw != confirm:
            error, error_field = "兩次新密碼不一致。", "confirm_password"
        else:
            current_user.set_password(new_pw)
            db.session.commit()
            success = "密碼已成功更新。"

    return render_template("auth/account.html", error=error, error_field=error_field, success=success)


# ---------------------------------------------------------------------------
# JSON API routes  (auth_api_bp, url_prefix="/api/auth")
# ---------------------------------------------------------------------------


@auth_api_bp.route("/login", methods=["POST"])
@limiter.limit("15 per minute")
def api_login():
    data = request.get_json(silent=True) or {}
    # 主鍵為 "email"；仍接受舊呼叫端的 "username" 鍵承載 email 值。
    email_raw = str(data.get("email") or data.get("username") or "").strip()
    password = str(data.get("password") or "")

    if not is_valid_email(email_raw):
        return jsonify({
            "success": False,
            "error": "invalid_email_format",
            "message": EMAIL_FORMAT_ERROR,
        }), 400

    user = User.find_by_email(email_raw)
    if user and user.is_active and user.check_password(password):
        login_user(user)
        _start_activity_session(user)
        return jsonify({"success": True, "user": user.to_dict()})
    return jsonify({"success": False, "error": "invalid_credentials"}), 401


@auth_api_bp.route("/logout", methods=["POST"])
def api_logout():
    _end_activity_session()
    logout_user()
    return jsonify({"success": True})


@auth_api_bp.route("/me", methods=["GET"])
def api_me():
    if current_user.is_authenticated:
        return jsonify({"success": True, "user": current_user.to_dict()})
    return jsonify({"success": False, "error": "login_required"}), 401
