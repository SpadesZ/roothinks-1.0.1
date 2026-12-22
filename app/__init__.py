# Roothinks source maintenance contract
# 上下游: main/create_app 啟動本層，再註冊 Blueprint、DB、Socket、runtime service 供 HTTP/worker 使用。
# 檔案路徑: app/__init__.py
# 產生時間: 2026-07-04 18:55 +08:00
# 版本: v1.10（Fix 9 r3f M2：註冊 flask create-user 指令）v1.9（r3a L6：CSP connect-src 只放行本站與 Google API；v1.8 Round 3 review a M2：模組權限頁依原因說明、不存在的專案回 404、沒有專案的說明頁；v1.7 Round 3 U4：非 API 頁面錯誤改用白話錯誤頁；v1.6 第二輪審查 L5：正式環境拒絕太弱的 SECRET_KEY）
# 模組定位:
#   Roothinks Flask app factory 與啟動期 DB/runtime 初始化。
# 主要責任: 建立 Flask app、DB、Login、Socket.IO 與各 Blueprint 的唯一組裝入口，按設定初始化 schema/runtime。
#   1. create_app 工廠；初始化 SQLAlchemy、CSRF、SocketIO、LoginManager 等擴充。
#   2. [Batch A] 新增 AUTH_MODE config（none / session）；控制 session 登入守衛。
#   3. [Batch A] _auth_guard 統一處理 CSRF + session 守衛 + Bearer token 守衛。
# 維護提醒:
#   - AUTH_MODE 判定順序：test_config dict > 環境變數 AUTH_MODE > 自動推算
#     （只有 TESTING → "none"；開發模式也預設 "session"，v1.5，R2-4）。
#   - 開發模式（v1.5，R2-4）不再跳過正式環境保護：SECRET_KEY／FERNET_KEY 必須設定、
#     不得是範本佔位值；不再有固定的 "dev-only-change-me"。只有 test_config 帶 TESTING
#     時可省略（此時用每次隨機產生的臨時金鑰）。網址參數 token 與開發模式無關，一律預設關閉。
#   - SECRET_KEY 強度（v1.6，審查 L5）：非 dev、非 TESTING 時要 ≥32 字元且 ≥10 種字元
#     （env_flags.weak_secret_reason，deploy_preflight 共用）；dev 只記警告。
#   - CSRF 失敗導回（v1.5，R2-7）：只導回同 host 的站內路徑（safe_next_url），不再原樣用 Referer。
#   - AUTH_MODE=none：行為與 Batch A 前完全一致（零影響）。
#   - AUTH_MODE=session：未登入訪問非白名單路由 → API 回 401 JSON，
#     其餘 redirect /auth/login?next=...。
#   - 已有 session user 時跳過 Bearer 守衛（session 即身分）；
#     無 session 時 Bearer 邏輯照舊（機器對機器相容）。
#   - 白名單 endpoint：auth.*、static、favicon.ico、/api/auth/*。
# 驗證方式:
#   python -m pytest test -q
# -----------------------------------------------------------------------------
import json
import logging
import os
import re
import secrets
import sqlite3
import sys
import tempfile
import time
import weakref
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager, current_user
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect
from PIL import Image
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool
from werkzeug.exceptions import HTTPException

from app.env_flags import INVITE_CODE_ENV, is_placeholder_secret, query_token_allowed, registration_mode, weak_secret_reason
from app.security import is_api_request_path, parse_allowed_origins, require_request_auth, require_system_admin
from app.status import ProcessStatus
from app.system_runtime import apply_cpu_thread_limit_env, setup_system_logging, start_system_monitor

LOGGER = logging.getLogger("roothinks.app")

# Optional schema fixer import.
try:
    import fix_db_schema
except ImportError:
    fix_db_schema = None

db = SQLAlchemy()
# 全域預設 600/min:一次頁面載入會產生多個資源/API 請求,舊值 60/min 在
# 正常瀏覽下即觸發 429 整站鎖死(UI 走查實測)。login/register 等敏感端點
# 另以 @limiter.limit 個別收緊防爆破。可用 env RATE_LIMIT_DEFAULT 覆寫。
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[os.environ.get("RATE_LIMIT_DEFAULT", "600 per minute")],
)
# ponytail: Socket.IO applies this ceiling globally; 15 MiB is the smallest
# bound that carries the existing 10 MiB image contract after base64 overhead.
# Move gallery uploads to multipart before supporting larger binary payloads.
socketio = SocketIO(
    ping_interval=25,
    ping_timeout=120,
    max_http_buffer_size=15 * 1024 * 1024,
)
csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "請先登入。"
login_manager.login_message_category = "warning"


def _to_bool(raw: str, default: bool = False) -> bool:
    if raw is None:
        return default
    v = str(raw).strip().lower()
    if v in {"1", "true", "yes", "y", "on"}:
        return True
    if v in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _is_development() -> bool:
    env = (os.environ.get("FLASK_ENV") or os.environ.get("APP_ENV") or "").strip().lower()
    if env in {"dev", "development", "local"}:
        return True
    return _to_bool(os.environ.get("FLASK_DEBUG"), False)


def _parse_tokens(raw: str) -> list[str]:
    out = []
    for seg in str(raw or "").split(","):
        token = seg.strip()
        if token:
            out.append(token)
    return out


def _parse_json_env(key: str, fallback):
    raw = (os.environ.get(key) or "").strip()
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        LOGGER.warning("Invalid JSON in env %s", key)
        return fallback


def _env_int(key: str, default: int, minimum: int | None = None, maximum: int | None = None) -> int:
    raw = (os.environ.get(key) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except Exception:
        LOGGER.warning("Invalid int env %s=%r, fallback=%s", key, raw, default)
        return default
    if minimum is not None and value < minimum:
        value = minimum
    if maximum is not None and value > maximum:
        value = maximum
    return value


def _default_lock_root() -> str:
    if os.name == "nt":
        return os.path.join(tempfile.gettempdir(), "roothinks-locks")
    return "/tmp/roothinks-locks"


def _ensure_lock_root(lock_root: str) -> str:
    target = os.path.abspath(str(lock_root or "").strip() or _default_lock_root())
    os.makedirs(target, exist_ok=True)
    probe = os.path.join(target, ".probe_write")
    with open(probe, "w", encoding="utf-8") as f:
        f.write("ok")
    try:
        os.remove(probe)
    except FileNotFoundError:
        # Multi-worker boot can race on shared probe file; file is still writable so treat as success.
        pass
    return target


def _build_engine_options(db_uri: str) -> dict:
    uri = str(db_uri or "")
    is_sqlite = uri.startswith("sqlite:///")

    # SQLite should avoid connection reuse to survive transient bind-mount glitches.
    pool_size_default = 5
    max_overflow_default = 10
    pool_timeout_default = 30
    pool_recycle_default = 1800
    connect_timeout_default = 30

    if is_sqlite:
        return {
            "poolclass": NullPool,
            "connect_args": {
                "check_same_thread": False,
                "timeout": _env_int("DB_CONNECT_TIMEOUT_SEC", connect_timeout_default, minimum=5),
            },
        }

    return {
        "pool_pre_ping": True,
        "pool_size": _env_int("DB_POOL_SIZE", pool_size_default, minimum=1),
        "max_overflow": _env_int("DB_MAX_OVERFLOW", max_overflow_default, minimum=0),
        "pool_timeout": _env_int("DB_POOL_TIMEOUT", pool_timeout_default, minimum=5),
        "pool_recycle": _env_int("DB_POOL_RECYCLE", pool_recycle_default, minimum=30),
    }


def _configured_sqlite_path(app) -> str | None:
    """這個 app 實際要用的 sqlite 檔案絕對路徑；不是 sqlite 就回 None。"""
    uri = str(app.config.get("SQLALCHEMY_DATABASE_URI") or "")
    prefix = "sqlite:///"
    if not uri.startswith(prefix):
        return None
    return os.path.abspath(uri[len(prefix):])


def _should_run_schema_fix(app) -> bool:
    """
    只有在「migration 要改的那顆 DB」就是「這個 app 要用的那顆 DB」時才跑。

    NOTE(NOTE-016)：含未解決的範圍限制 —— test/integration_smoke/* 沒有覆寫
    DB 設定，它們「設定的」就是正式 DB，本判斷會正確地放行 migration。

    為什麼需要這道判斷：fix_db_schema.target_db_path() 是相對該檔位置寫死的
    repo/data/roothinks.db，**完全不看 SQLALCHEMY_DATABASE_URI**。於是每一個
    把 DB 指到 tmp 的測試，在 create_app() 時仍然會對正式資料庫跑一次 migration
    ——而那支 migration 自己的檔頭寫著「安全邊界：破壞性操作（DROP TABLE／重建表）」。
    跑一次完整測試套件就是 700 多次。這不是效能問題，是資料安全問題。

    兩種情況維持原行為（回 True）：
      - 不是 sqlite（未來換 DB 時不該被這道判斷擋住）。
      - target_db_path() 抛例外（找不到檔案）——交給 _run_schema_fix 走既有的
        「開不起來也不要帶著壞 schema 跑」路徑，不要在這裡吞掉。
    """
    configured = _configured_sqlite_path(app)
    if configured is None:
        return True
    try:
        target = os.path.abspath(fix_db_schema.target_db_path())
    except Exception:
        return True
    return os.path.normcase(configured) == os.path.normcase(target)


def _run_schema_fix(max_retries: int = 3):
    if not fix_db_schema or not hasattr(fix_db_schema, "fix_schema"):
        raise RuntimeError("fix_db_schema.fix_schema is required but unavailable")
    for attempt in range(1, max_retries + 1):
        try:
            fix_db_schema.fix_schema()
            return
        except sqlite3.OperationalError as exc:
            msg = str(exc).lower()
            if "unable to open database file" not in msg or attempt >= max_retries:
                raise
            wait_sec = min(2.0, 0.5 * attempt)
            LOGGER.warning(
                "Schema fix sqlite open failed (attempt %s/%s): %s; retrying in %.1fs",
                attempt,
                max_retries,
                exc,
                wait_sec,
            )
            time.sleep(wait_sec)


def _sqlite_uri_from_path(path: str) -> str:
    abs_path = os.path.abspath(path)
    if os.name == "nt":
        abs_path = abs_path.replace("\\", "/")
    return f"sqlite:///{abs_path}"


def _normalize_sqlite_uri(sqlalchemy_uri: str) -> str:
    uri = str(sqlalchemy_uri or "").strip()
    if not uri.startswith("sqlite:///"):
        return uri
    raw_path = uri.replace("sqlite:///", "", 1)
    if not raw_path:
        return uri
    return _sqlite_uri_from_path(raw_path)


def _sqlite_path(sqlalchemy_uri: str) -> str:
    if not str(sqlalchemy_uri).startswith("sqlite:///"):
        return ""
    path = sqlalchemy_uri.replace("sqlite:///", "", 1)
    return os.path.abspath(path)


def _enable_sqlite_wal(sqlalchemy_uri: str):
    db_path = _sqlite_path(sqlalchemy_uri)
    if not db_path or db_path == ":memory:" or not os.path.exists(db_path):
        return
    with sqlite3.connect(db_path, timeout=30) as conn:
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.execute("PRAGMA synchronous=NORMAL;")
        cur.execute("PRAGMA busy_timeout=5000;")
        conn.commit()


def _reset_stale_papers():
    from app.models import Paper

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    # [Fix Bug5] 同時重置 analyzing / t5_running / t5_queued
    # t5_running/t5_queued 在 thread 意外死亡後會永久卡住，必須一起納入 stale 偵測
    stale_statuses = {Paper.STATUS_ANALYZING, Paper.STATUS_T5_RUNNING, Paper.STATUS_T5_QUEUED}
    stale = Paper.query.filter(Paper.interpretation_status.in_(list(stale_statuses))).all()
    changed = 0
    for row in stale:
        updated = row.updated_at
        if updated is None:
            is_stale = True
        else:
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            is_stale = updated < cutoff
        if not is_stale:
            continue
        row.interpretation_status = Paper.STATUS_FAILED
        row.process_status = ProcessStatus.FAILED.value
        row.process_log = (row.process_log or "") + "\n[startup-recover] stale running task reset."
        changed += 1

    if changed:
        db.session.commit()
        LOGGER.warning("Reset %s stale running paper jobs on startup.", changed)


def _configure_logging():
    """讓 logger.info() 真的輸出到 stdout。

    這個 repo 從來沒有設定過 root logger。Python 的預設是 level=WARNING 且只有
    lastResort handler，於是**所有 logger.info() 都被無聲丟棄**，只有 warning
    以上出得來。

    後果比「少了一些日誌」嚴重得多：診斷 drafter 無聲卡死時，前一輪是以
    「容器日誌裡 `manu_chat` 出現 0 次」推論 handler 從未被呼叫 —— 但那 0 次
    只是因為 `[manu_chat] job_queued` 那幾行全是 logger.info。**觀察是對的，
    訊號本身是壞的**，於是推論必然錯。看起來像證據的空值比完全沒有日誌更危險。

    等級由 LOG_LEVEL 控制（預設 INFO）；gunicorn 會把 stdout 收進容器日誌。
    """
    level_name = str(os.environ.get("LOG_LEVEL", "INFO")).strip().upper()
    root = logging.getLogger()
    root.setLevel(getattr(logging, level_name, logging.INFO))
    # 只掛一次。create_app 在測試裡會被呼叫很多次，重複 addHandler 會讓
    # 每一行日誌印很多份。
    if not any(getattr(h, "_roothinks_stdout", False) for h in root.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s")
        )
        handler._roothinks_stdout = True
        root.addHandler(handler)


def _same_site_referrer_path():
    """Referer 若指向本站，回傳其路徑（含 query）；否則 None。"""
    from urllib.parse import urlsplit

    from app.input_safety import safe_next_url

    ref = request.referrer
    if not ref:
        return None
    try:
        parts = urlsplit(ref)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    if parts.netloc.lower() != (request.host or "").lower():
        return None
    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    return safe_next_url(path)


def create_app(test_config=None):
    _configure_logging()
    app = Flask(__name__, instance_relative_config=True)
    is_dev = _is_development()
    root_dir = os.path.abspath(os.path.join(app.root_path, ".."))

    # R2-4：開發模式（FLASK_ENV=development／FLASK_DEBUG=1）不能當成跳過金鑰檢查的後門。
    # 正式機曾以 dev override 運行；只要誤設一個環境變數，就會用公開的固定金鑰簽 session。
    # 「沒設」只有程式內 test_config 帶 TESTING 才豁免（環境變數無法打開這個豁免）；
    # 「設了範本值」在任何模式都拒絕。
    _testing_flag = bool((test_config or {}).get("TESTING", False))
    secret_key = (os.environ.get("SECRET_KEY") or "").strip()
    if not secret_key and not _testing_flag:
        raise RuntimeError("SECRET_KEY must be set (development mode included); generate a random value")
    if secret_key and is_placeholder_secret(secret_key):
        # 範本值（例如 compose 的 CHANGE_ME_...）是公開的：沿用就能偽造 session cookie。
        raise RuntimeError("SECRET_KEY is a template placeholder; generate a random value")
    # 第二輪審查 L5：正式環境（非 dev、非程式內 TESTING）也拒絕太弱的非範本值（dev、secret、x*40）。
    weak = weak_secret_reason(secret_key) if secret_key else None
    if weak and not is_dev and not _testing_flag:
        raise RuntimeError(f"SECRET_KEY {weak}; generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\"")
    if weak and is_dev:
        logging.getLogger(__name__).warning("SECRET_KEY %s; acceptable only on a developer machine", weak)
    if not secret_key:
        # 只在 TESTING：每個 app 隨機產生，沒有任何人能事先知道的固定值。
        secret_key = secrets.token_urlsafe(48)
    fernet_key = (os.environ.get("FERNET_KEY") or "").strip()
    if not fernet_key and not _testing_flag:
        raise RuntimeError("FERNET_KEY must be set (development mode included); generate one with Fernet.generate_key()")
    if fernet_key:
        try:
            Fernet(fernet_key.encode("utf-8"))
        except Exception as exc:
            raise RuntimeError("FERNET_KEY must be a valid 32-byte url-safe base64 key") from exc

    default_db_uri = _sqlite_uri_from_path(os.path.join(app.root_path, "../data/roothinks.db"))
    db_uri = _normalize_sqlite_uri(os.environ.get("DATABASE_URL", default_db_uri))
    manuscript_db_uri = _sqlite_uri_from_path(os.path.join(app.root_path, "../data/manu_core.db"))
    max_mb = int(os.environ.get("MAX_CONTENT_MB", "50"))
    api_auth_enabled = _to_bool(os.environ.get("API_AUTH_ENABLED"), not is_dev)
    tokens = _parse_tokens(os.environ.get("API_BEARER_TOKENS") or os.environ.get("API_BEARER_TOKEN"))
    if api_auth_enabled and not tokens:
        raise RuntimeError("API auth enabled but API_BEARER_TOKENS is empty")

    # [Batch A] AUTH_MODE: env 變數預設；test_config 可覆寫。
    # 舊版：TESTING 或 dev 預設 "none"；v1.5 起只剩 TESTING。
    # R2-4：開發模式也預設 session 登入；要免登入必須明確設 AUTH_MODE=none（只該在本機 loopback 用）。
    _auth_mode_default = "none" if _testing_flag else "session"
    auth_mode = str(os.environ.get("AUTH_MODE") or _auth_mode_default).strip().lower()

    cors_origins = parse_allowed_origins(os.environ.get("CORS_ALLOWED_ORIGINS"))
    if not cors_origins and is_dev:
        cors_origins = ["http://127.0.0.1:10000", "http://localhost:10000"]
    if not cors_origins and not is_dev:
        raise RuntimeError("CORS_ALLOWED_ORIGINS must be set in non-development environments")

    socketio_async_mode = os.environ.get("SOCKETIO_ASYNC_MODE", "eventlet").strip().lower() or "eventlet"
    socketio_message_queue = (os.environ.get("SOCKETIO_MESSAGE_QUEUE") or "").strip() or None
    ratelimit_storage = (os.environ.get("RATELIMIT_STORAGE_URI") or "").strip() or "memory://"
    lock_root = (os.environ.get("LOCK_ROOT") or "").strip() or _default_lock_root()
    engine_options = _build_engine_options(db_uri)

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        SQLALCHEMY_DATABASE_URI=db_uri,
        SQLALCHEMY_BINDS={"manuscript": manuscript_db_uri},
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS=engine_options,
        MAX_CONTENT_LENGTH=max_mb * 1024 * 1024,
        # session cookie 是否僅限 HTTPS。生產預設 True,但 HTTP 部署(如 GCP VM
        # 直連 IP 的 demo)必須設 SESSION_COOKIE_SECURE=0,否則 cookie 送不出去,
        # 會導致「CSRF token missing」且完全無法登入。可用 env 覆寫。
        SESSION_COOKIE_SECURE=_to_bool(os.environ.get("SESSION_COOKIE_SECURE"), not is_dev),
        # 網址參數 token（?access_token=／?token=）會進入存取日誌與 Referer：預設拒絕，
        # 只有 API_QUERY_TOKEN_ALLOWED=1 明確打開（舊用戶端過渡用，見 RUNBOOK_QUERY_TOKEN_SHUTOFF）。
        API_QUERY_TOKEN_ALLOWED=query_token_allowed(os.environ),
        # Fix 8（r3e M3）：註冊開關 open／invite／closed（app/env_flags.registration_mode）與邀請碼。
        REGISTRATION_MODE=registration_mode(os.environ),
        REGISTRATION_INVITE_CODE=(os.environ.get(INVITE_CODE_ENV) or "").strip(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        API_AUTH_ENABLED=api_auth_enabled,
        API_BEARER_TOKENS=tokens,
        TOKEN_ACL_MAP=_parse_json_env("TOKEN_ACL_MAP_JSON", {}),
        RATELIMIT_STORAGE_URI=ratelimit_storage,
        SOCKETIO_ASYNC_MODE=socketio_async_mode,
        SOCKETIO_MESSAGE_QUEUE=socketio_message_queue,
        CORS_ALLOWED_ORIGINS=cors_origins,
        LOCK_ROOT=lock_root,
        WTF_CSRF_ENABLED=True,
        WTF_CSRF_CHECK_DEFAULT=False,
        AUTH_MODE=auth_mode,
        # 僅限可公開的 browser key／OAuth client ID；不得放 client secret 或 access token。
        GOOGLE_DRIVE_BROWSER_API_KEY=os.environ.get('GOOGLE_DRIVE_BROWSER_API_KEY', '').strip(),
        GOOGLE_DRIVE_CLIENT_ID=os.environ.get('GOOGLE_DRIVE_CLIENT_ID', '').strip(),
        GOOGLE_DRIVE_APP_ID=os.environ.get('GOOGLE_DRIVE_APP_ID', '').strip(),
    )

    if test_config:
        app.config.from_mapping(test_config)
    # Re-resolve AUTH_MODE after test_config override so dict override wins.
    # If test_config explicitly sets AUTH_MODE, it's now in app.config.
    # If test_config sets TESTING=True but not AUTH_MODE, keep computed value.
    if test_config and "AUTH_MODE" not in test_config and test_config.get("TESTING"):
        app.config["AUTH_MODE"] = "none"
    if app.config.get("TESTING") and not os.environ.get("SOCKETIO_ASYNC_MODE"):
        app.config["SOCKETIO_ASYNC_MODE"] = "threading"

    # 在 schema／runtime 寫入前登記生命週期鎖；停機快照與新 app 啟動互斥。
    # ponytail: 保證只涵蓋同一資料根目錄與配合此版本的單機程序；外部 DB 明確拒絕完整備份。
    main_path = _configured_sqlite_path(app)
    if main_path and not str(app.config.get('SQLALCHEMY_DATABASE_URI','')).endswith(':memory:'):
        from app.research_backup import acquire_runtime_lease
        root = os.path.dirname(main_path)
        database_paths = [main_path]
        for bind in app.config.get('SQLALCHEMY_BINDS',{}).values():
            uri = str(bind.get('url') if isinstance(bind,dict) else bind)
            database_paths.append(os.path.abspath(uri[len('sqlite:///'):]) if uri.startswith('sqlite:///') and not uri.endswith(':memory:')
                                  else os.path.dirname(root))
        lease = acquire_runtime_lease(root,database_paths=database_paths)
        app.extensions['research_runtime_lease'] = lease
        weakref.finalize(app,lease.release)

    # Runtime logging + CPU limits (available to Flow A / translation workers).
    log_info = setup_system_logging(root_dir)
    cpu_limit_info = apply_cpu_thread_limit_env()
    monitor_info = start_system_monitor(root_dir)
    LOGGER.info(
        "[Runtime] system_log=%s cpu_limit=%s monitor=%s",
        log_info.get("log_file"),
        cpu_limit_info.get("cpu_limit"),
        monitor_info,
    )

    os.makedirs(app.instance_path, exist_ok=True)
    app.config["LOCK_ROOT"] = _ensure_lock_root(app.config.get("LOCK_ROOT"))
    try:
        Image.MAX_IMAGE_PIXELS = int(os.environ.get("PIL_MAX_IMAGE_PIXELS", "89478485"))
    except Exception:
        Image.MAX_IMAGE_PIXELS = 89478485

    # Block startup when schema fix fails.
    # 但先確認要修的就是這次要用的那顆 DB —— 見 _should_run_schema_fix。
    with app.app_context():
        if _should_run_schema_fix(app):
            _run_schema_fix()
        else:
            LOGGER.info(
                "[schema] 跳過 migration：設定的 DB (%s) 不是 migration 的目標",
                _configured_sqlite_path(app),
            )

    db.init_app(app)
    limiter.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def _load_user(user_id):
        from app.models import User
        try:
            return db.session.get(User, int(user_id))
        except Exception:
            return None

    # socketio.init_app 刻意延後到路由模組匯入之後才呼叫，見下方 [socketio 註冊順序]。

    @app.context_processor
    def _inject_module_access():
        """給模板一個 can_show_module()，讓導覽列只列出進得去的模組。

        注意：這只是**不顯示**，不是防護。真正的把關在 _auth_guard 的
        模組守衛——藏起連結擋不住直接打網址的人。兩層都要有：
        沒有前者使用者會一直點到 403，沒有後者則根本沒擋住。
        """
        def can_show_module(module: str) -> bool:
            try:
                if not current_user.is_authenticated:
                    return True
                from app.security import can_access_module, request_pid

                return can_access_module(current_user.id, request_pid(), module)
            except Exception:
                return True   # 導覽列不該因為判斷失敗就整條消失

        return {"can_show_module": can_show_module}

    @app.before_request
    def _auth_guard():
        # ── 1. CSRF guard（非 API 的寫入請求）─────────────────────────────
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and (not is_api_request_path(request.path) or (
                app.config.get('AUTH_MODE')=='session' and (
                    current_user.is_authenticated or request.path.startswith('/api/auth/'))))
            and app.config.get("WTF_CSRF_ENABLED", True)
        ):
            csrf.protect()

        # ── 2. [Batch A] Session 登入守衛 ────────────────────────────────
        _auth_mode = app.config.get("AUTH_MODE", "none")
        if _auth_mode == "session":
            from app.security import auth_session_ref,auth_session_revoked
            if current_user.is_authenticated and auth_session_revoked(current_user.id,auth_session_ref()):
                # 清除被撤銷的 cookie 身分，再套用既有白名單／登入守衛；否則連重新登入都會被舊 session 擋住。
                from flask_login import logout_user
                logout_user()
            _path = request.path
            _endpoint = request.endpoint or ""

            # 白名單：auth blueprint、api/auth、static、favicon
            _is_whitelisted = (
                _endpoint.startswith("auth.")
                or _path.startswith("/api/auth/")
                or _endpoint == "static"
                or _path == "/favicon.ico"
            )

            if not _is_whitelisted and not current_user.is_authenticated:
                if is_api_request_path(_path):
                    return jsonify({"success": False, "error": "login_required"}), 401
                return redirect(url_for("auth.login", next=_path))

            # ── 2b. 模組層存取控制 ──────────────────────────────────────
            # 放在全域守衛而不是逐條路由加裝飾器：模組頁面與 API 加起來
            # 有數十個進入點，散著加一定會漏掉一兩個，而漏掉的那個就是洞。
            # 這裡是唯一咽喉，新增路由不必記得補。
            #
            # 擋的是「限定編輯(coauthor)進到 Manuscript 以外的模組」——
            # enforce_project_ownership 對 GET 用 min_role=viewer，
            # 而 coauthor 在 ROLE_ORDER 上高於 viewer 會直接通過，
            # 但它的讀取範圍其實比 viewer 還窄（見 models.ROLE_ORDER 註解）。
            if current_user.is_authenticated and not _is_whitelisted:
                try:
                    from app.security import (
                        can_access_module, module_of_path, request_pid,
                    )

                    _module = module_of_path(_path)
                    if _module == "setup":
                        denied = require_system_admin()
                        # Round 3 U4：設定「頁面」權限不足時給白話說明頁；API 仍回 JSON。
                        if denied is not None and not is_api_request_path(_path):
                            return app.render_page_error(403)
                        return denied
                    if _module and not can_access_module(
                        current_user.id, request_pid(), _module
                    ):
                        app.logger.warning(
                            "[perm] 擋下模組存取 user_id=%s module=%s path=%s",
                            current_user.id, _module, _path,
                        )
                        if is_api_request_path(_path):
                            return jsonify({
                                "success": False, "error": "forbidden",
                                "message": "你的角色沒有此模組的存取權",
                            }), 403
                        # Round 3 review a M2：依原因說明，不替使用者編造角色；不存在的專案給 404。
                        from app.security import module_denial_reason
                        _reason = module_denial_reason(current_user.id, request_pid())
                        if _reason == "not_found":
                            return app.render_page_error(404)
                        return render_template("errors/403_module.html",
                                               module=_module, reason=_reason), 403
                except Exception:
                    # 守衛本身壞掉不可以變成「全部放行」——那會把洞開得更大。
                    app.logger.exception("[perm] 模組守衛失敗，保守擋下 path=%s", _path)
                    return jsonify({"success": False, "error": "forbidden"}), 403

            # 已有 session user → 跳過 Bearer 守衛（session 即身分）
            if current_user.is_authenticated:
                return None

        # ── 3. Bearer token 守衛（機器對機器相容）────────────────────────
        result = require_request_auth()
        if result is not None:
            return result
        return None

    @app.after_request
    def _apply_security_headers(resp):
        # Round 3 review a L6：connect-src 原本是 'self' https: wss:（任何 https／wss 主機都能連）。
        # 只放行：本站（含同主機的 Socket.IO websocket；舊瀏覽器的 'self' 不涵蓋 ws/wss，所以明列）
        # 與 Google Drive 匯入用到的 Google API 主機。Host 只取合法字元，避免把請求標頭原樣拼進 CSP。
        _host = request.host if re.fullmatch(r"[A-Za-z0-9.\-]+(:[0-9]{1,5})?", request.host or "") else ""
        _ws = f"ws://{_host} wss://{_host} " if _host else ""
        csp = (
            os.environ.get("CONTENT_SECURITY_POLICY")
            or "default-src 'self'; "
            "script-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://cdn.plot.ly https://apis.google.com https://accounts.google.com 'unsafe-inline'; "
            "style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
            "img-src 'self' data: blob:; "
            "font-src 'self' https://cdn.jsdelivr.net data:; "
            f"connect-src 'self' {_ws}https://www.googleapis.com https://content.googleapis.com https://accounts.google.com; "
            "frame-src 'self' https://content.googleapis.com https://accounts.google.com; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'"
        )
        resp.headers.setdefault("Content-Security-Policy", csp)
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    # Round 3 U4：非 API 頁面的錯誤用白話頁面（errors/page_error.html），不是 Werkzeug 英文頁或純文字。
    _PAGE_ERRORS = {
        400: ("請求內容不完整", "這個網址缺少必要的資訊。請從選單重新進入。", "bi-question-circle"),
        403: ("沒有權限開啟這一頁", "你的帳號沒有這一頁的權限。如果需要，請聯絡專案負責人或系統管理者。", "bi-shield-lock"),
        404: ("找不到這一頁", "網址可能打錯了，或這個項目已被移除。", "bi-signpost-split"),
        405: ("這個操作不能直接開啟", "請從頁面上的按鈕操作，不要直接開啟這個網址。", "bi-hand-index"),
        413: ("檔案太大", "上傳的檔案超過大小上限，請縮小後再試。", "bi-file-earmark-x"),
        429: ("操作太頻繁", "請稍等一分鐘再試。", "bi-hourglass-split"),
        500: ("系統暫時出了問題", "我們已記錄這個錯誤。請稍後再試；若一直發生，請聯絡系統管理者。", "bi-tools"),
    }

    def render_page_error(code: int):
        title, message, icon = _PAGE_ERRORS.get(code) or _PAGE_ERRORS[500 if code >= 500 else 400]
        try:
            return render_template("errors/page_error.html", code=code, title=title, message=message, icon=icon), code
        except Exception:
            return f"{title}（錯誤代碼 {code}）", code

    app.render_page_error = render_page_error

    def render_no_project_page():
        """Round 3 review a M2：沒帶 pid、自己也沒有可進的正式研究時的說明頁（不是錯誤，回 200）。"""
        return render_template(
            "errors/page_error.html", code=None, icon="bi-folder2-open",
            title="還沒有可以開啟的研究",
            message="你還沒有加入任何已定案的研究。請回「我的研究」建立或選擇一個研究，或請專案負責人把你加入。",
        )

    app.render_no_project_page = render_no_project_page

    @app.errorhandler(HTTPException)
    def _handle_http_error(err: HTTPException):
        if request.path.startswith("/api/") or request.path.startswith("/manuscript/api/"):
            return jsonify({"success": False, "message": err.description}), err.code
        if (err.code or 0) >= 400 and request.accept_mimetypes.accept_html:
            return render_page_error(err.code)
        return err

    @app.errorhandler(CSRFError)
    def _handle_csrf_error(err: CSRFError):
        if request.path.startswith("/api/") or request.path.startswith("/manuscript/api/"):
            return jsonify({"success": False, "message": "CSRF token missing or invalid"}), 403
        # 表單頁 CSRF 失敗(多半是頁面停太久 token 過期):不吐純文字,
        # 導回登入頁並帶友善提示,讓使用者直接重登。
        if request.path.startswith("/auth/"):
            flash("表單已過期,請重新登入。", "warning")
            return redirect(url_for("auth.login")), 303
        flash("操作已過期,請重新整理頁面後再試。", "warning")
        # R2-7（審查 F11）：Referer 由用戶端決定，不能原樣拿來導向。只接受同一個 host 的站內路徑，
        # 並經過 safe_next_url（與登入 next= 同一套規則）；其他一律回首頁。
        return redirect(_same_site_referrer_path() or url_for("main.index")), 303

    @app.errorhandler(Exception)
    def _handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled exception", exc_info=err)
        if request.path.startswith("/api/") or request.path.startswith("/manuscript/api/"):
            return jsonify({"success": False, "message": "Internal server error"}), 500
        return render_page_error(500)

    from app.project_portfolio import project_routes
    from app.project_portfolio import member_routes  # noqa: F401  # [Batch B] 成員管理路由
    from app.core_pro.paq import paq_routes
    from app.core_pro.literature import literature_routes
    from app.core_pro.study import study_routes
    from app.core_pro.manuscript import manuscript_routes
    from app.core_pro.manuscript import chapter_routes  # noqa: F401  # [collab] 章節指派與留言
    from app.core_pro.manuscript import scientific_routes  # noqa: F401  # 建議式證據對照，沒有稿件阻擋權
    from app.llm_service import llm_routes
    from app.routes import main_bp
    from app.auth import auth_bp, auth_api_bp
    from app.mentor import mentor_bp, mentor_api_bp

    # ── [socketio 註冊順序] 必須在上面的路由模組匯入之後才 init_app ──────────
    # flask_socketio 的 @socketio.on 裝飾器行為是：
    #   if self.server:  直接註冊到當前 server
    #   else:            存進 self.handlers，留待 init_app 時註冊
    # 而 init_app 每次都會重建 self.server，並只從 self.handlers 還原 handler。
    #
    # 若在匯入 manuscript_routes 之前就 init_app，第一次建立 app 時 server 已存在，
    # 所有 @socketio.on 只會掛在「那一個」server 上、完全不進 self.handlers；
    # 之後任何再次 create_app（測試、部分 WSGI 部署方式）重建 server 後，
    # /manu_ws 命名空間會沒有任何 handler，連線一律被拒，手稿即時協作整組失效。
    socketio.init_app(
        app,
        cors_allowed_origins=app.config["CORS_ALLOWED_ORIGINS"],
        async_mode=app.config["SOCKETIO_ASYNC_MODE"],
        message_queue=app.config["SOCKETIO_MESSAGE_QUEUE"],
    )

    app.register_blueprint(project_routes.bp)
    app.register_blueprint(paq_routes.bp)
    app.register_blueprint(literature_routes.literature_bp)
    app.register_blueprint(study_routes.study_bp)
    app.register_blueprint(manuscript_routes.bp)
    app.register_blueprint(llm_routes.bp)
    app.register_blueprint(main_bp)

    # [Batch A] auth blueprints
    # auth_bp  — HTML 表單路由（url_prefix="/auth"）
    # auth_api_bp — JSON API 路由（url_prefix="/api/auth"）
    app.register_blueprint(auth_bp)
    app.register_blueprint(auth_api_bp)
    # Fix 9（審查 r3f M2）：`flask create-user EMAIL [--admin]`——邀請制／關閉註冊時建立帳號與第一個管理者。
    from app.auth.cli import register_cli
    register_cli(app)

    # [mentor] mentor_bp  — 儀表板頁面（url_prefix="/mentor"）
    #          mentor_api_bp — JSON API（url_prefix="/api/mentor"）
    app.register_blueprint(mentor_bp)
    app.register_blueprint(mentor_api_bp)

    from app.project_portfolio.collaboration import bp as collaboration_bp
    app.register_blueprint(collaboration_bp)

    from app import models
    from app.llm_service.llm_model import LLMModel
    from app.core_pro.manuscript import model_manu
    from app.core_pro.manuscript import model_section

    with app.app_context():
        try:
            db.create_all()
            _enable_sqlite_wal(app.config["SQLALCHEMY_DATABASE_URI"])
            _enable_sqlite_wal(app.config["SQLALCHEMY_BINDS"]["manuscript"])
            LLMModel.init_db()

            # 學術署名不授權；啟動不補發已撤銷的專案存取。

            # Re-apply persisted runtime settings from ConfigKV.
            try:
                saved_cpu = str(models._get_kv("LECTURE_CPU_CORES", "") or "").strip().lower()
                if saved_cpu in {"auto", "default", "system", ""}:
                    os.environ.pop("LECTURE_CPU_CORES", None)
                else:
                    if int(saved_cpu) > 0:
                        os.environ["LECTURE_CPU_CORES"] = str(int(saved_cpu))
            except Exception:
                os.environ.pop("LECTURE_CPU_CORES", None)

            try:
                saved_workers = str(models._get_kv("LECTURE_PAGE_WORKERS", "") or "").strip()
                if saved_workers and int(saved_workers) > 0:
                    os.environ["LECTURE_PAGE_WORKERS"] = str(int(saved_workers))
                    os.environ["LITERATURE_MAX_WORKERS"] = str(int(saved_workers))
            except Exception:
                os.environ.pop("LECTURE_PAGE_WORKERS", None)

            reapplied = apply_cpu_thread_limit_env()
            LOGGER.info("[Runtime] reapplied CPU limit from DB setting: %s", reapplied.get("cpu_limit"))

            _reset_stale_papers()
            LOGGER.info("Database initialization completed.")
        except sqlite3.OperationalError as db_err:
            if "locked" in str(db_err).lower():
                LOGGER.warning("Database locked by another worker during startup; skip duplicate init.")
            else:
                raise
        except OperationalError as op_err:
            LOGGER.warning("OperationalError during startup initialization: %s", op_err)

    return app
