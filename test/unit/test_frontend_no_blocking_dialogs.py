# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_frontend_no_blocking_dialogs.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U4/U6、benchmark P0「alert/confirm」）
# 模組定位: 前端不得再用會凍住整個分頁的原生 alert()／confirm()／prompt()。
# 主要責任:
#   1. 掃 app/static/js/*.js 與 app/templates/**/*.html（去掉註解後），找原生對話框呼叫；
#      允許 RtUI.confirm(...) 這種成員呼叫，以及共用元件 rt_ui.js 本身。
#   2. 確認每個用到 RtUI 的頁面都會載入 rt_ui.js（_header.html 與 manuscript_workspace.html）。
# 維護邊界: 只讀原始碼；行為面（焦點、Esc、復原）由 test/js/test_rt_ui.cjs 與 test/e2e 驗證。
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JS_DIR = ROOT / "app" / "static" / "js"
TPL_DIR = ROOT / "app" / "templates"

NATIVE = re.compile(r"(?<![\w$.])(?:window\s*\.\s*)?(alert|confirm|prompt)\s*\(")
WINDOW_NATIVE = re.compile(r"\bwindow\s*\.\s*(alert|confirm|prompt)\s*\(")


def _strip_js_comments(src: str) -> str:
    """去掉 /* */ 區塊註解與 // 行尾註解（`://` 這種網址不算註解）。

    刻意不做完整的 JS 詞法分析：正規表示式字面值裡的引號會讓「追蹤字串狀態」的做法整段失準。
    註解裡寫到 confirm() 的說明（例如「這裡不能用原生 confirm()」）因此不會誤判。
    """
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    return re.sub(r"(?<![:\\'\"])//[^\n]*", "", src)


def _strip_html_comments(src: str) -> str:
    src = re.sub(r"<!--.*?-->|\{#.*?#\}", "", src, flags=re.S)
    return re.sub(r"\{#.*?#\}", "", src, flags=re.S)


def _hits(text: str):
    found = []
    for m in NATIVE.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        ctx = text[max(0, m.start() - 20): m.end() + 20].replace("\n", " ")
        # 函式定義（function confirm(...)）不是呼叫
        if re.search(r"function\s+$", text[max(0, m.start() - 12): m.start()]):
            continue
        found.append((line, ctx))
    return found


def test_no_native_blocking_dialogs_in_static_js():
    bad = {}
    for path in sorted(JS_DIR.glob("*.js")):
        if path.name == "rt_ui.js":
            continue
        hits = _hits(_strip_js_comments(path.read_text(encoding="utf-8")))
        if hits:
            bad[path.name] = hits[:3] + ([f"... 共 {len(hits)} 處"] if len(hits) > 3 else [])
    assert not bad, f"仍在用原生 alert/confirm/prompt（會凍住分頁，改用 RtUI.notify/confirm/prompt）：{bad}"


def test_no_native_blocking_dialogs_in_templates():
    bad = {}
    for path in sorted(TPL_DIR.rglob("*.html")):
        text = _strip_html_comments(path.read_text(encoding="utf-8"))
        hits = _hits(_strip_js_comments(text)) if "<script" in text or "onclick" in text else []
        if hits:
            bad[str(path.relative_to(ROOT))] = hits[:3]
    assert not bad, f"模板裡仍有原生 alert/confirm/prompt：{bad}"


def test_every_page_that_uses_rtui_loads_the_shared_component():
    users = {p.name for p in JS_DIR.glob("*.js")
             if p.name != "rt_ui.js" and "RtUI." in p.read_text(encoding="utf-8")}
    assert users, "沒有任何模組使用 RtUI？"
    for tpl in ("_header.html", "manuscript_workspace.html"):
        text = (TPL_DIR / tpl).read_text(encoding="utf-8")
        assert "js/rt_ui.js" in text, f"{tpl} 沒有載入 rt_ui.js"
        assert text.index("js/rt_ui.js") < text.index("</head>"), f"{tpl} 要在 <head> 就載入 rt_ui.js"
    # 每個載入這些模組的模板，都要經由 _header.html 或自己載入 rt_ui.js
    for tpl in TPL_DIR.rglob("*.html"):
        text = tpl.read_text(encoding="utf-8")
        used = [u for u in users if f"js/{u}" in text]
        if used:
            assert "_header.html" in text or "js/rt_ui.js" in text, f"{tpl.name} 用了 {used} 卻沒載入 rt_ui.js"
