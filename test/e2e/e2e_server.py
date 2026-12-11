# Roothinks source maintenance contract
# 檔案路徑: test/e2e/e2e_server.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 F1/F2/U3）
# 模組定位: 瀏覽器 e2e 測試與截圖用的離線合成站。真的 create_app、真的路由與 session 登入、CSRF 開著；
#   只有 LLM 在 dispatcher 這一層換成假的（不連任何供應商）。資料全部在新的暫存目錄，不碰 repo 的 data/。
# 主要責任:
#   1. 合成資料：管理者 researcher（可進 /setup）、一般使用者 member（沒有任何研究）、一個待擬研究、一個正式研究（含文獻庫候選、
#      已納入文獻、證據段落、稿件章節）。
#   2. 假的 LLM：LlmDispatcher.execute 依 task_id 回固定格式的 JSON；E2E_FAKE_LLM_DELAY 秒（預設 0）
#      之內每 0.05 秒看一次 cancel_event，讓「停止／取消」可以被測到。
#   3. 第一行輸出 JSON（url、pid、root），之後以 socketio.run 服務到行程結束。
#   4. E2E_VENDOR_DIR（選用）：沒有外網的機器上，把頁面裡的 CDN 網址改指到本機 npm 安裝的同版本套件
#      （npm 發佈的檔案和 CDN 逐位元相同，SRI integrity 照樣驗證）。CI 不設，直接用 CDN。
#   5. 每個 HTML 回應的 <head> 最前面插入 JS 錯誤收集器（window.onerror、unhandledrejection、
#      console.error、資源載入失敗），結果放在 window.__rtErrors，讓測試收集載入期間的錯誤。
# 維護邊界: 只綁 127.0.0.1；SECRET_KEY／FERNET_KEY 每次隨機產生；不得作正式服務使用。
# 用法: python test/e2e/e2e_server.py --port 8899
import argparse
import hashlib
import json
import os
import secrets
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int, default=8899)
parser.add_argument("--empty", action="store_true", help="不建立任何研究（看空狀態）")
args = parser.parse_args()

for key in ("DATABASE_URL", "SECRET_KEY", "FERNET_KEY", "APP_ENV", "AUTH_MODE", "SOCKETIO_MESSAGE_QUEUE",
            "API_BEARER_TOKEN", "API_BEARER_TOKENS", "OPENAI_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY",
            "OPENROUTER_API_KEY", "LLM_RESPONSE_CACHE_ENABLED"):
    os.environ.pop(key, None)
tmp = Path(tempfile.mkdtemp(prefix="roothinks-e2e-"))
from cryptography.fernet import Fernet  # noqa: E402

os.environ.update(
    FLASK_ENV="production", PYTHON_DOTENV_DISABLED="1", SOCKETIO_ASYNC_MODE="threading",
    API_AUTH_ENABLED="0", LOCK_ROOT=str(tmp / "locks"), LECTURE_SYSTEM_LOG_FILE=str(tmp / "runtime.log"),
    HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", EASYOCR_DOWNLOAD_ENABLED="0",
    SECRET_KEY=secrets.token_urlsafe(48), FERNET_KEY=Fernet.generate_key().decode(),
    SESSION_COOKIE_SECURE="0", DATA_ROOT=str(tmp / "data"), CORS_ALLOWED_ORIGINS=f"http://127.0.0.1:{args.port}",
)

from app.llm_service.llm_model import LLMModel  # noqa: E402

LLMModel.get_db_path = staticmethod(lambda: str(tmp / "llm.db"))
from app.llm_service import llm_usage  # noqa: E402

llm_usage.get_db_path = lambda: str(tmp / "usage.db")

from app import create_app, db, socketio  # noqa: E402
from app.models import EvidenceSegment, Project, User, WorkspaceMember  # noqa: E402

app = create_app({
    "TESTING": True, "AUTH_MODE": "session", "API_AUTH_ENABLED": False, "WTF_CSRF_ENABLED": True,
    "RATELIMIT_ENABLED": False, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp / 'app.db'}",
    "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp / 'manu.db'}"},
})
app.config["TESTING"] = False  # 錯誤頁走正式路徑

from app.core_pro.literature import literature_routes  # noqa: E402

literature_routes.DATA_ROOT = str(tmp)
literature_routes.literature_library_service = None
from app.llm_service import llm_dispatcher  # noqa: E402

FAKE_DELAY = float(os.environ.get("E2E_FAKE_LLM_DELAY", "0") or 0)
FAKE_LOG = []


def _fake_text(task_id, prompt):
    t = (task_id or "").lower()
    if "1paq" in t:
        return json.dumps({
            "axis_labels": {"x": "退火方法", "y": "材料體系", "z": "評估指標"},
            "axis_tags": {"x": ["低溫退火", "快速退火", "溶劑退火"], "y": ["鈣鈦礦", "矽"], "z": ["效率", "穩定性"]}},
            ensure_ascii=False)
    return json.dumps({"text": "Synthetic answer from the e2e fake model [1].", "answer": "Synthetic answer [1]."})


def fake_execute(self, task_id, text, images=None, max_retries=1, cancel_event=None, grounding=False,
                 use_cache=True):
    FAKE_LOG.append(task_id)
    end = time.monotonic() + FAKE_DELAY
    while time.monotonic() < end:
        if cancel_event is not None and cancel_event.is_set():
            return False, {"cancelled": True, "provider_called": True}, "LLM request cancelled"
        time.sleep(0.05)
    return True, {"text": _fake_text(task_id, text)}, "Success"


llm_dispatcher.LlmDispatcher.execute = fake_execute

# --- 測試站專用：JS 錯誤收集器與 CDN → 本機套件 ---------------------------------------------
ERROR_HOOK = """<script>(function(){var E=window.__rtErrors=[];function s(x){try{return x&&x.stack?String(x.stack):String(x)}catch(e){return'?'}}
window.addEventListener('error',function(ev){var t=ev.target;if(t&&t!==window&&(t.src||t.href)){E.push('resource: '+(t.src||t.href));return;}
E.push('error: '+(ev.message||'')+' @'+(ev.filename||'')+':'+(ev.lineno||''));},true);
window.addEventListener('unhandledrejection',function(ev){E.push('unhandledrejection: '+s(ev.reason));});
var ce=console.error;console.error=function(){E.push('console.error: '+Array.prototype.map.call(arguments,s).join(' '));return ce.apply(console,arguments);};})();</script>"""
VENDOR_DIR = os.environ.get("E2E_VENDOR_DIR", "").strip()
_CDN = [("https://cdn.jsdelivr.net/npm/", "/__e2e_vendor/"),
        ("https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.2/", "/__e2e_vendor/socket.io-client@4.7.2/dist/"),
        ("https://cdnjs.cloudflare.com/ajax/libs/split.js/1.6.0/", "/__e2e_vendor/split.js@1.6.0/dist/"),
        ("https://cdn.plot.ly/plotly-2.27.0.min.js", "/__e2e_vendor/plotly.js-dist-min@2.27.0/plotly.min.js")]


@app.after_request
def _e2e_rewrite(resp):
    if resp.mimetype in ("text/html", "application/javascript", "text/javascript") and not resp.direct_passthrough:
        body = resp.get_data(as_text=True)
        if resp.mimetype == "text/html" and "<head>" in body:
            body = body.replace("<head>", "<head>" + ERROR_HOOK, 1)
        if VENDOR_DIR:
            for a, b in _CDN:
                body = body.replace(a, b)
        resp.set_data(body)
    return resp


if VENDOR_DIR:
    from flask import abort, request, send_from_directory

    def _e2e_vendor():
        # 放在所有 before_request 最前面：登入頁本身也要載入 bootstrap，不能被登入守衛擋下。
        if not request.path.startswith("/__e2e_vendor/"):
            return None
        head, _, rest = request.path[len("/__e2e_vendor/"):].partition("/")
        pkg = head.rsplit("@", 1)[0]
        base = Path(VENDOR_DIR) / "node_modules" / pkg
        if not base.is_dir():
            abort(404)
        return send_from_directory(base, rest)

    app.before_request_funcs.setdefault(None, []).insert(0, _e2e_vendor)

PID = "E2EFORMAL1-p"
TEMP_PID = "E2ETEMP001"
with app.app_context():
    db.create_all()
    user = User(username="researcher", email="researcher@example.invalid", system_role="admin")
    user.set_password("Synthetic123!")
    db.session.add(user)
    member = User(username="member", email="member@example.invalid", system_role="user")
    member.set_password("Synthetic123!")
    db.session.add(member)
    db.session.flush()
    if not args.empty:
        db.session.add(Project(project_id=PID, name="合成研究：鈣鈦礦退火", research_title="Annealing and stability of perovskite films",
                               status="formal", context_background="Synthetic background for e2e tests."))
        db.session.add(Project(project_id=TEMP_PID, name="待擬：新材料想法", status="temp"))
        db.session.add(WorkspaceMember(user_id=user.id, pid=PID, role="owner"))
        db.session.add(WorkspaceMember(user_id=user.id, pid=TEMP_PID, role="owner"))
    db.session.commit()
    if not args.empty:
        from app.services.literature_library import LiteratureLibrary

        lib = LiteratureLibrary(str(tmp))
        cands = [{"title": f"Synthetic candidate paper {i}: annealing temperature study", "doi": f"10.1234/e2e-{i}",
                  "year": 2020 + i % 5, "abstract": f"Synthetic abstract {i} about perovskite annealing."}
                 for i in range(1, 7)]
        cands.append({"title": "<img src=x onerror=window.__xss=1> Malicious title", "doi": "10.1234/e2e-xss",
                      "abstract": "<script>window.__xss=2</script> abstract"})
        lib.merge_candidates(PID, cands)
        entries = list(lib.load(PID)["entries"].items())
        for n, (eid, _e) in enumerate(entries[:2]):
            lib.update_entry(PID, eid, {"paper_id": f"synthetic{n}", "screening_status": "included"},
                             actor="researcher@example.invalid", base_rev=0)
            db.session.add(EvidenceSegment(
                project_id=PID, source_type="paper_segment", source_id=f"synthetic{n}:p1", paper_id=f"synthetic{n}",
                segment_id="s1", text="Annealing at 150 C improved efficiency by 2% in sample A.",
                content_hash=hashlib.sha256(f"s{n}".encode()).hexdigest(),
                metadata_json=json.dumps({"page": 1, "section": "Results"})))
        db.session.commit()

print(json.dumps({"url": f"http://127.0.0.1:{args.port}", "pid": PID, "temp_pid": TEMP_PID, "root": str(tmp),
                  "user": "researcher", "email": "researcher@example.invalid", "password": "Synthetic123!",
                  "member_email": "member@example.invalid"}), flush=True)
socketio.run(app, host="127.0.0.1", port=args.port, allow_unsafe_werkzeug=True, use_reloader=False, log_output=False)
