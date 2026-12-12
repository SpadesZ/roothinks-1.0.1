# 檔案路徑: test/unit/test_study_layout_guard.py
# 產生時間: 2026-08-06 19:00 +08:00
# 版本: v1.0
# 模組定位:
#   Study 頁版面修正的回歸護欄（原始碼層級）。
# 背景:
#   2026-08-06 使用者回報四件事：
#     1. Idle 狀態顯示「等待任務啟動...」純屬雜訊。
#     2. 破圖 —— 工具列擠爆後壓到 aux-pane 上，「重跑解說」被壓成直書。
#     3. AI 家教／研究筆記寫死 h-50，拉不動。
#     4. 分割拉不小，minSize [400,300] 加 gutter 就吃掉 708px。
#   實測（真實 study.css + 原樣 markup，pane 拉到 300px）：
#     修正前「重跑解說」按鈕是 32×136（直書），修正後 92×31 且溢出 0px。
#     根因是 .matrix-toolbar 為了讓維度篩選的 dropdown 能溢出而設
#     overflow:visible，卻沒有 flex-wrap —— 擠不下就直接壓到隔壁 pane。
#     解法不是改 hidden（dropdown 會被剪掉），是讓工具列會換行。
# 主要責任:
#   守住四項修正不被無聲改回去，外加 study.css 的 cache-bust 版號。
# 呼叫來源:
#   pytest。不被應用程式碼 import。
# 輸入輸出契約:
#   純文字斷言，證明不了「畫出來對不對」—— 那部分靠實際量測，
#   見上面背景記錄的數字。這裡只擋「有人把設定改回去」。
# 安全邊界:
#   - 只讀檔，不啟動應用程式。
# 維護提醒:
#   - 改 study.css 一定要 bump study.html 裡的 ?v=，否則瀏覽器吃舊樣式表，
#     看起來就像「CSS 改了沒生效」。test_study_css_is_cache_busted 擋這個。
# 驗證方式:
#   python -m pytest test/unit/test_study_layout_guard.py -q
# ------------------------------------------------------------------------------
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

HTML = (PROJECT_ROOT / "app" / "templates" / "study.html").read_text(encoding="utf-8")
CSS = (PROJECT_ROOT / "app" / "static" / "css" / "study.css").read_text(encoding="utf-8")

# 註解不會被畫出來。修正的註解本身就會提到舊字串「等待任務啟動」，
# 不剝掉的話這道測試會咬到自己的說明文字。
HTML_RENDERED = re.sub(r"<!--.*?-->|\{#.*?#\}", "", HTML, flags=re.S)


# --- 1. Idle 佔位字串 ------------------------------------------------------

def test_matrix_title_has_no_idle_placeholder():
    assert "等待任務啟動" not in HTML_RENDERED
    assert re.search(r'<span id="matrix-title"[^>]*>\s*</span>', HTML_RENDERED), (
        "matrix-title 必須預設為空，靠 #matrix-title:empty 隱藏"
    )


def test_empty_matrix_title_is_hidden_by_css():
    assert re.search(r"#matrix-title:empty\s*\{[^}]*display:\s*none", CSS)


def test_no_orphan_vr_before_matrix_title():
    """分隔線要做成 title 的 border-left，否則 title 隱藏後會留一根孤兒直線。"""
    assert not re.search(r'<div class="vr[^"]*"></div>\s*<span id="matrix-title"', HTML)
    assert re.search(r"#matrix-title:not\(:empty\)\s*\{[^}]*border-left", CSS)


# --- 2. 破圖 ---------------------------------------------------------------

def test_toolbar_wraps_instead_of_overflowing():
    """核心：工具列必須會換行。

    overflow 要維持 visible（維度篩選的 dropdown 得溢出），
    所以唯一能避免壓到 aux-pane 的辦法就是不產生水平溢出。
    """
    block = re.search(r"\.matrix-toolbar\s*\{(.*?)\}", CSS, re.S)
    assert block, "找不到 .matrix-toolbar 規則"
    body = block.group(1)
    assert re.search(r"flex-wrap:\s*wrap", body), (
        "工具列沒有 flex-wrap:wrap —— 擠不下時會直接壓到 aux-pane 上"
    )
    assert re.search(r"overflow:\s*visible", body), (
        "改成 hidden 會把維度篩選的 dropdown 剪掉"
    )


def test_toolbar_buttons_do_not_shrink_to_vertical_text():
    """按鈕不得被壓縮成逐字斷行（32×136 的直書破圖就是這樣來的）。"""
    assert re.search(
        r"\.matrix-toolbar \.btn,.*?\{[^}]*white-space:\s*nowrap[^}]*flex-shrink:\s*0",
        CSS,
        re.S,
    )


def test_matrix_pane_clips_its_own_overflow():
    """最後一道封口：任何東西都不准畫到 matrix-pane 之外。

    flex-wrap 只解決「擠成直書」，解決不了「pane 比最寬那一項還窄」——
    子元素有 flex-shrink:0 又碰上工具列的 overflow:visible，pane 拉到 25px
    時整條工具列仍會照原尺寸畫出去、蓋掉 AI 家教標題。
    實測（elementFromPoint 在 pane 右緣外取樣 99 點）：
      有這條規則 → 命中 0；拿掉 → 命中 4（「Fulltext (Block)」畫到 x=332~362）。
    """
    assert re.search(r"#matrix-pane\s*\{[^}]*overflow:\s*hidden", CSS), (
        "#matrix-pane 少了 overflow:hidden —— 工具列會畫到 aux-pane 上"
    )


def test_placeholder_hint_does_not_go_vertical():
    """pane 拉窄時佔位提示不得逐字折成直書。

    Fix 6（審查 r3c L5）刻意改變做法：原本用 white-space: nowrap 守住，但整句單行在側欄打開時左右被切掉；
    現在照常換行、用 min-width（至少 8 個字寬）守住「不會直書」。不變的要求是「不直書」，所以兩種寫法都接受；
    「不被切掉」由 test/e2e/test_e2e_states.py::test_study_empty_hint_is_not_cut_off_when_the_paper_sidebar_is_open 驗。"""
    assert "matrix-placeholder-hint" in HTML_RENDERED
    block = re.search(r"\.matrix-placeholder-hint\s*\{([^}]*)\}", CSS)
    assert block, "找不到 .matrix-placeholder-hint 的樣式"
    body = block.group(1)
    min_width = re.search(r"min-width:\s*([0-9.]+)em", body)
    assert re.search(r"white-space:\s*nowrap", body) or (min_width and float(min_width.group(1)) >= 8), (
        "佔位提示既不是單行、也沒有至少 8em 的最小寬度：pane 拉窄時會逐字折成直書")


# --- 3 & 4. 分割 -----------------------------------------------------------

def test_aux_panes_have_ids_and_no_fixed_half_height():
    """h-50 是寫死的一半高度，Split.js 拉不動它。"""
    assert 'id="aux-chat-pane"' in HTML
    assert 'id="aux-notes-pane"' in HTML
    for pane_id in ("aux-chat-pane", "aux-notes-pane"):
        tag = re.search(rf'<div id="{pane_id}"[^>]*>', HTML)
        assert tag, pane_id
        assert "h-50" not in tag.group(0), f"{pane_id} 仍寫死 h-50，拉不動"


def test_vertical_split_is_initialised():
    assert re.search(
        r"Split\(\s*\['#aux-chat-pane',\s*'#aux-notes-pane'\].*?direction:\s*'vertical'",
        HTML,
        re.S,
    ), "AI 家教／研究筆記沒有建立上下分割"


def test_split_min_sizes_allow_shrinking():
    """minSize 原本 [400,300]，兩邊加 gutter 就要 708px，視窗一窄就拉不動。"""
    sizes = [
        [int(n) for n in m.split(",")]
        for m in re.findall(r"minSize:\s*\[([\d,\s]+)\]", HTML)
    ]
    assert sizes, "找不到 minSize 設定"
    for pair in sizes:
        for value in pair:
            assert value <= 50, f"minSize {value} 太大，分割會拉不小"


# --- 6. 分割位置持久化 -----------------------------------------------------

def test_split_sizes_are_persisted():
    """拉好的版面每次重整都跳回預設值等於白拉。

    實測（真實 study_split_prefs.js + 真實 localStorage，模擬拖曳）：
      70% → 拖曳後 36% → 整頁重載後仍是 36%。
    """
    assert "study_split_prefs.js" in HTML, "study.html 沒有載入持久化模組"
    assert HTML.count("onDragEnd:") >= 2, "兩個 Split 都要在拖曳結束時存檔"
    assert HTML.count("loadSizes(") >= 2, "兩個 Split 都要從儲存值還原"


def test_split_prefs_reject_corrupt_stored_values():
    """localStorage 是使用者可竄改的儲存區，壞值會讓版面每次重整都壞掉。

    實測：塞入 [-999, 0.5] 後重載，版面回到預設 70/30 而非爛掉。
    """
    prefs = (
        PROJECT_ROOT / "app" / "static" / "js" / "study_split_prefs.js"
    ).read_text(encoding="utf-8")
    # 四道驗證缺一不可：型別、有限值、非負、總和
    assert "Array.isArray(raw)" in prefs
    assert "isFinite(n)" in prefs
    assert "n < 0" in prefs
    assert re.search(r"Math\.abs\(total - 100\)", prefs)
    # 存檔失敗不得讓拖曳失敗
    assert re.search(r"function saveSplitSizes.*?try\s*\{.*?catch", prefs, re.S)


# --- 5. cache-bust ---------------------------------------------------------

def test_study_css_is_cache_busted():
    """改了 study.css 卻沒 bump 版號，瀏覽器會吃舊樣式表。"""
    m = re.search(r"filename='css/study\.css'\s*\)\s*\}\}\?v=([\d.]+)", HTML)
    assert m, "study.css 的 <link> 沒有 ?v= 版號"
