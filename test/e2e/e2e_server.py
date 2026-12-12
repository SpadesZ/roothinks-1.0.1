# Roothinks source maintenance contract
# 檔案路徑: test/e2e/e2e_server.py
# 建立時間: 2026-12-11 +08:00；版本: v1.2（Round 3 F1/F2/U3；v1.1 拿掉 CDN 改道、加假 LLM 呼叫紀錄；
#   v1.2 起草／立方體的假模型、第二位成員 reader、稿件裡夾帶標籤的合成內容；
#   v1.3 Fix 7 r3d M2：E2E_FAKE_LLM=unbound 時假 LLM 回「沒綁模型」，和真的 dispatcher 一字不差）
# 模組定位: 瀏覽器 e2e 測試與截圖用的離線合成站。真的 create_app、真的路由與 session 登入、CSRF 開著；
#   只有 LLM 在 dispatcher 這一層換成假的（不連任何供應商）。資料全部在新的暫存目錄，不碰 repo 的 data/。
# 主要責任:
#   1. 合成資料：管理者 researcher（可進 /setup）、一般使用者 member（沒有任何研究）、一個待擬研究、一個正式研究（含文獻庫候選、
#      已納入文獻、證據段落、稿件章節；v1.1 起兩篇已納入文獻有合成的已解析全文，Study 比較可以真的跑）。
#   2. 假的 LLM：LlmDispatcher.execute 依 task_id 回固定格式的 JSON；E2E_FAKE_LLM_DELAY 秒（預設 0）
#      之內每 0.05 秒看一次 cancel_event，讓「停止／取消」可以被測到。
#      E2E_FAKE_LLM=unbound：每個任務都回真的 dispatcher 在「這個任務沒綁模型」時的同一組回傳值（AppError LLM_NOT_BOUND），
#      用來看剛裝好、還沒設定模型的系統在畫面上說什麼（不連任何供應商）。
#   3. 第一行輸出 JSON（url、pid、root），之後以 socketio.run 服務到行程結束。
#   4. GET /__e2e/fake_llm_log：假 LLM 被呼叫的紀錄（task_id、結果 done／cancelled），讓測試確認「停止」真的
#      傳到後端的模型呼叫。只有這支測試站有，正式 app 沒有這條路由。
#      （v1.0 有一個環境變數會把 CDN 網址改指到本機套件，等於繞過被擋的 CDN；v1.1 拿掉。CDN 載不到的
#      本機環境，頁面版面／axe／JS 錯誤由 CI 判定，見 browser.py 的 cdn_blocked。）
#   5. 每個 HTML 回應的 <head> 最前面插入 JS 錯誤收集器（window.onerror、unhandledrejection、
#      console.error、資源載入失敗），結果放在 window.__rtErrors，讓測試收集載入期間的錯誤。
# 維護邊界: 只綁 127.0.0.1；SECRET_KEY／FERNET_KEY 每次隨機產生；不得作正式服務使用。
# 用法: python test/e2e/e2e_server.py --port 8899
import argparse
import hashlib
import json
import os
import re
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


COMMON_SENTENCE = "Films were annealed on a hot plate in a nitrogen glove box for ten minutes."


def _fake_comparison(prompt):
    """task_6_comparison 的假回覆：照 prompt 裡 DIMENSIONS_JSON 的維度逐一回答，引文是兩篇合成全文都有的原句。"""
    import re as _re

    m = _re.search(r"DIMENSIONS_JSON:\s*(\[.*?\])\s*$", prompt or "", _re.M)
    dims = json.loads(m.group(1)) if m else []
    side = lambda who: {"status": "reported", "text": f"合成資料：{who}在氮氣中退火十分鐘。",  # noqa: E731
                        "quotes": [{"ref": "p1-b1", "quote": COMMON_SENTENCE}]}
    return json.dumps({"dimensions": [{"dimension_id": d.get("id"), "baseline": side("基準論文"), "target": side("對照論文"),
                                       "comparability": {"status": "comparable", "reason": ""},
                                       "relation": "合成資料：兩篇的退火條件相同。"} for d in dims],
                       "overall_summary": "合成資料：兩篇作法相同（e2e 假模型）。"}, ensure_ascii=False)


XSS_PROBE = "xss-probe"  # 使用者訊息含這個字時，假模型在回覆裡夾帶 HTML，測「模型輸出」也不會被執行
MODEL_XSS = '<img src=x onerror="window.__xss=22">'
CUBE_BAD_PROBE = "bad-format"  # 軸名稱含這個字時，假模型回不能用的立方體格式（同一台伺服器就能測錯誤訊息）


def _fake_drafter(prompt):
    """task_8drafter 的假回覆（v1.2）：意圖判斷回 0（起草）；起草回 task_8drafter 規定的 JSON（chat_message + draft_content）。
    舊版一律回 {"text": …}，意圖判斷把裡面的「1」當成「畫圖」，畫面因此只看得到原始 JSON（審查 r3a M6）。"""
    if "請判斷以下使用者的指令意圖" in (prompt or ""):
        return "0"
    probe = XSS_PROBE in (prompt or "")
    return json.dumps({
        "chat_message": "我依據已納入的兩篇文獻寫了一段引言草稿（e2e 假模型）。" + (f" {MODEL_XSS}" if probe else ""),
        "draft_content": ("Perovskite films are commonly annealed in a nitrogen glove box for ten minutes [1].\n"
                          "Annealing at 150 C improved efficiency by 2% in sample A [2]." + (f"\n{MODEL_XSS}" if probe else "")),
    }, ensure_ascii=False)


def _fake_cube(prompt):
    """task_2cubegen 的假回覆：照 prompt 裡三個軸的標籤，回兩個高潛力交點（voxels）。E2E_FAKE_CUBE=bad 時回不能用的格式，
    測「模型格式錯誤」的錯誤訊息（審查 r3a M4）；軸名稱含 CUBE_BAD_PROBE 時也一樣。"""
    if os.environ.get("E2E_FAKE_CUBE") == "bad" or CUBE_BAD_PROBE in (prompt or ""):
        return "這不是 JSON"
    tags = {}
    for axis in ("X", "Y", "Z"):
        m = re.search(axis + r" \([^)]*\): (\[.*?\])", prompt or "")
        tags[axis] = json.loads(m.group(1)) if m else ["?"]
    voxels = [{"x": tags["X"][i % len(tags["X"])], "y": tags["Y"][i % len(tags["Y"])], "z": tags["Z"][i % len(tags["Z"])],
               "val": 0.9 - 0.1 * i, "hover": f"合成交點 {i + 1}<br>e2e 假模型"} for i in range(2)]
    return json.dumps({"voxels": voxels, "summary": "合成：兩個高潛力交點"}, ensure_ascii=False)


def _fake_text(task_id, prompt):
    t = (task_id or "").lower()
    if "6_comparison" in t:
        return _fake_comparison(prompt)
    if "8drafter" in t:
        return _fake_drafter(prompt)
    if "2cubegen" in t:
        return _fake_cube(prompt)
    if "1paq" in t:
        return json.dumps({
            "axis_labels": {"x": "退火方法", "y": "材料體系", "z": "評估指標"},
            "axis_tags": {"x": ["低溫退火", "快速退火", "溶劑退火"], "y": ["鈣鈦礦", "矽"], "z": ["效率", "穩定性"]}},
            ensure_ascii=False)
    return json.dumps({"text": "Synthetic answer from the e2e fake model [1].", "answer": "Synthetic answer [1]."})


def fake_execute(self, task_id, text, images=None, max_retries=1, cancel_event=None, grounding=False,
                 use_cache=True):
    entry = {"task_id": task_id, "result": "running", "had_cancel_event": cancel_event is not None}
    FAKE_LOG.append(entry)
    if os.environ.get("E2E_FAKE_LLM") == "unbound":
        # 與 llm_dispatcher.LlmDispatcher.execute 的「沒有綁定」分支相同的回傳值。
        from app.errors import AppError, ErrorCode, ErrorSeverity
        err = AppError(ErrorCode.LLM_NOT_BOUND, f"Task '{task_id}' has no LLM binding.", ErrorSeverity.USER_ACTION_REQUIRED)
        entry["result"] = "unbound"
        return False, {"error_code": err.code.value}, str(err)
    end = time.monotonic() + FAKE_DELAY
    while time.monotonic() < end:
        if cancel_event is not None and cancel_event.is_set():
            entry["result"] = "cancelled"
            return False, {"cancelled": True, "provider_called": True}, "LLM request cancelled"
        time.sleep(0.05)
    entry["result"] = "done"
    return True, {"text": _fake_text(task_id, text)}, "Success"


llm_dispatcher.LlmDispatcher.execute = fake_execute

# --- 測試站專用：JS 錯誤收集器 ---------------------------------------------------------------
ERROR_HOOK = """<script>(function(){var E=window.__rtErrors=[];function s(x){try{return x&&x.stack?String(x.stack):String(x)}catch(e){return'?'}}
window.addEventListener('error',function(ev){var t=ev.target;if(t&&t!==window&&(t.src||t.href)){E.push('resource: '+(t.src||t.href));return;}
E.push('error: '+(ev.message||'')+' @'+(ev.filename||'')+':'+(ev.lineno||''));},true);
window.addEventListener('unhandledrejection',function(ev){E.push('unhandledrejection: '+s(ev.reason));});
var ce=console.error;console.error=function(){E.push('console.error: '+Array.prototype.map.call(arguments,s).join(' '));return ce.apply(console,arguments);};})();</script>"""


_HEAD_TAG = re.compile(r"<head\b[^>]*>", re.I)
_COMMENT = re.compile(r"<!--.*?-->", re.S)


def inject_error_hook(body):
    """把收集器插在第一個「真的」<head> 標籤後面。註解裡寫到的 <head>（_header.html 的檔頭說明就有）不算：
    v1.0 用 str.replace 插進了註解，Dashboard／PAQ／投稿／設定頁的 JS 錯誤檢查因此一直是空的。"""
    comments = [m.span() for m in _COMMENT.finditer(body)]
    for m in _HEAD_TAG.finditer(body):
        if not any(a <= m.start() < b for a, b in comments):
            return body[:m.end()] + ERROR_HOOK + body[m.end():]
    return body


@app.after_request
def _e2e_rewrite(resp):
    if resp.mimetype == "text/html" and not resp.direct_passthrough:
        resp.set_data(inject_error_hook(resp.get_data(as_text=True)))
    return resp


def _e2e_fake_llm_log():
    from flask import jsonify, request

    if request.path != "/__e2e/fake_llm_log":
        return None
    return jsonify(list(FAKE_LOG))


# 放在所有 before_request 最前面（登入守衛之前）；只回假 LLM 的呼叫紀錄，沒有任何使用者資料。
app.before_request_funcs.setdefault(None, []).insert(0, _e2e_fake_llm_log)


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
    # v1.2：第二位成員（檢視者），用來確認 A 存的內容在 B 的瀏覽器裡也不會被當成 HTML 執行（審查 r3a H1）。
    reader = User(username="reader", email="reader@example.invalid", system_role="user")
    reader.set_password("Synthetic123!")
    db.session.add(reader)
    db.session.flush()
    if not args.empty:
        db.session.add(Project(project_id=PID, name="合成研究：鈣鈦礦退火", research_title="Annealing and stability of perovskite films",
                               status="formal", context_background="Synthetic background for e2e tests."))
        db.session.add(Project(project_id=TEMP_PID, name="待擬：新材料想法", status="temp"))
        db.session.add(WorkspaceMember(user_id=user.id, pid=PID, role="owner"))
        db.session.add(WorkspaceMember(user_id=user.id, pid=TEMP_PID, role="owner"))
        db.session.add(WorkspaceMember(user_id=reader.id, pid=PID, role="viewer"))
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
        from app.core_pro.storage_layout import resolve_literature_paper_dir

        for n, (eid, _e) in enumerate(entries[:2]):
            # 已解析的合成全文（Study 閱讀器與比較矩陣讀這份）；不跑 OCR／模型。
            paper_dir = Path(resolve_literature_paper_dir(str(tmp), PID, f"synthetic{n}", for_write=True))
            fusion = paper_dir / "05_interprets" / "fusion"
            fusion.mkdir(parents=True, exist_ok=True)
            (fusion / "full_text.json").write_text(json.dumps({
                "title": f"Synthetic included paper {n}: annealing temperature study",
                "content": [{"page": 1, "blocks": [
                    {"type": "text", "content": COMMON_SENTENCE},
                    {"type": "text", "content": f"Annealing at {150 + 10 * n} C improved efficiency by {2 + n}% in sample {'AB'[n]}."}]}],
            }, ensure_ascii=False), encoding="utf-8")
            # 上傳清單的檔名來自 00_origins/metadata.json；第二篇放一個惡意檔名，測前端有沒有 escape。
            origins = paper_dir / "00_origins"
            origins.mkdir(parents=True, exist_ok=True)
            (origins / "metadata.json").write_text(json.dumps({
                "original_filename": ("synthetic-paper-0.pdf" if n == 0 else "<img src=x onerror=window.__xss=3>.pdf"),
                "upload_time": 0, "source_type": "pdf"}), encoding="utf-8")
            lib.update_entry(PID, eid, {"paper_id": f"synthetic{n}", "screening_status": "included"},
                             actor="researcher@example.invalid", base_rev=0)
            db.session.add(EvidenceSegment(
                project_id=PID, source_type="paper_segment", source_id=f"synthetic{n}:p1", paper_id=f"synthetic{n}",
                segment_id="s1", text="Annealing at 150 C improved efficiency by 2% in sample A.",
                content_hash=hashlib.sha256(f"s{n}".encode()).hexdigest(),
                metadata_json=json.dumps({"page": 1, "section": "Results"})))
        db.session.commit()
        # v1.2：稿件裡「別人存的」HTML（章節 abstract 一版、主論文 V1）夾帶會執行的標籤；畫面只能顯示文字，不能執行。
        from app.core_pro.manuscript.manuscript_io import ManuscriptIO

        stored = ('<p>合成摘要：鈣鈦礦薄膜在氮氣中退火十分鐘。</p>'
                  '<img src="data:," onerror="window.__xss=31"><p onmouseover="window.__xss=32">第二段（合成）。</p>'
                  '<a href="javascript:window.__xss=33">連結</a>')
        ManuscriptIO.save_block_version(PID, "abstract", "Synthetic", stored, updated_by="researcher@example.invalid")
        ManuscriptIO.save_paper_version(PID, "Synthetic", '<div class="fusion-block" data-section="abstract">'
                                        '<div class="fusion-body">' + stored + '</div></div>', sections={"abstract": "0.1"},
                                        updated_by="researcher@example.invalid")

print(json.dumps({"url": f"http://127.0.0.1:{args.port}", "pid": PID, "temp_pid": TEMP_PID, "root": str(tmp),
                  "user": "researcher", "email": "researcher@example.invalid", "password": "Synthetic123!",
                  "member_email": "member@example.invalid", "reader_email": "reader@example.invalid"}), flush=True)
socketio.run(app, host="127.0.0.1", port=args.port, allow_unsafe_werkzeug=True, use_reloader=False, log_output=False)
