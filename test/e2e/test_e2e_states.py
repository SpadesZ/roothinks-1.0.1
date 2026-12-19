# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_states.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 5／審查 r3b M3、M5、M6、L9）
# 目的:
#   - M5：axe-core 不只掃頁面剛打開的樣子，也掃「載入之後」的狀態：Study 比較矩陣已載入、Dashboard「正式研究」分頁、
#     建立研究對話框打開；WCAG 2.0／2.1／2.2 A＋AA 不得有 critical／serious。另外跑兩條 best-practice
#     （aria-dialog-name、label-title-only：審查 r3b L9 抓到的對話框沒有名稱、選單只有 title）。
#   - M3：匯入引用資料貼錯時，錯誤寫在欄位旁、白話（沒有 SyntaxError 之類的瀏覽器例外字串）、欄位標 aria-invalid
#     並拿到焦點；成功匯入後錯誤消失。
#   - M6：手機寬度（390）文獻庫的標題欄要讀得到（舊版被擠到約 25 px，標題一個字一行）。
# 本機 CDN 被擋（非必跑模式）時跳過依賴 Bootstrap 的檢查；CI（ROOTHINKS_REQUIRE_E2E=1）一定跑。
import json
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

import browser as B


def _open(drv, site, path, settle=1.5):
    drv.get(site["url"] + path.format(pid=site["pid"], temp=site["temp_pid"]))
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(settle)
    gap = B.local_cdn_gap(drv)
    if gap:
        pytest.skip(gap)


def _click(drv, el):
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def _axe_clean(drv, where, rules=None):
    found = B.run_axe(drv, rules=rules)
    if found is None:
        if B.REQUIRED:
            pytest.fail("必跑模式卻沒有 axe-core")
        pytest.skip("沒有 axe-core（設定 ROOTHINKS_AXE_JS）")
    assert not found, f"{where}: axe critical/serious：{found}"


def _study_matrix_loaded(drv, site):
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    drv.execute_script("window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0');")
    B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 60)
    B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#matrixContainer .rt-ask"), 20)
    time.sleep(1)


def _study_sidebar_picked_here(drv):
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView && window.studyView)"), 30)
    _click(drv, drv.find_element(By.CSS_SELECTOR, "#sidebar-pane .sidebar-mini button[title='文獻選取']"))
    B.wait_for(drv, lambda d: len([c for c in d.find_elements(By.CSS_SELECTOR, "#paperListContainer .paper-checkbox")
                                   if c.is_displayed() and c.is_enabled()]) >= 2, 30)
    time.sleep(0.8)
    boxes = [c for c in drv.find_elements(By.CSS_SELECTOR, "#paperListContainer .paper-checkbox") if c.is_enabled()]
    for box in boxes[:2]:
        _click(drv, box)
    B.wait_for(drv, lambda d: len(d.find_elements(By.CSS_SELECTOR, "#rt-matrix-setup [data-order-id]")) == 2, 10)


def _study_sidebar_open_two_picked(drv, site):
    """Fix 6（審查 r3c M1）：使用者真的會走的路：按左側「文獻選取」打開側欄、用滑鼠勾兩篇。
    舊的 _study_matrix_loaded 用 JS 直接呼叫 runCompare，側欄一直關著，axe 不掃隱藏元素，所以沒抓到側欄的問題。"""
    _open(drv, site, "/study?pid={pid}")
    _study_sidebar_picked_here(drv)


def _study_sidebar_compared(drv, site):
    """側欄打開、勾兩篇、按「生成比較矩陣」（真的點擊）→ 矩陣載入後側欄還開著。"""
    _study_sidebar_open_two_picked(drv, site)
    _click(drv, drv.find_element(By.XPATH, "//div[@id='tab-papers']//button[contains(., '生成比較矩陣')]"))
    B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 60)
    B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#matrixContainer .rt-ask"), 20)
    time.sleep(1)


def _dashboard_formal(drv, site):
    _open(drv, site, "/")
    _click(drv, drv.find_element(By.ID, "tab-formal"))
    B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#view-formal [data-workflow-card] > span"), 20)
    B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#view-formal [data-progress-card] .rt-progress-list, "
                                                                "#view-formal [data-progress-card] .text-muted"), 20)
    time.sleep(1)


def _dashboard_dialog(drv, site):
    _open(drv, site, "/")
    _click(drv, drv.find_element(By.ID, "btn-create-project"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "createModal").is_displayed(), 10)
    time.sleep(0.8)  # Bootstrap 的淡入動畫結束才量顏色


STATES = {
    "study-matrix-loaded": _study_matrix_loaded,
    "study-sidebar-papers-picked": _study_sidebar_open_two_picked,
    "study-sidebar-matrix-compared": _study_sidebar_compared,
    "dashboard-formal-tab": _dashboard_formal,
    "dashboard-create-dialog": _dashboard_dialog,
}


@pytest.mark.parametrize("state", list(STATES))
def test_loaded_states_have_no_serious_accessibility_issues(logged_in, site, state):
    drv = logged_in
    STATES[state](drv, site)
    _axe_clean(drv, state)
    _axe_clean(drv, f"{state}（best-practice）", rules=["aria-dialog-name", "label-title-only"])
    B.assert_no_js_errors(drv, state)


def test_study_paper_sidebar_at_phone_width_has_no_serious_accessibility_issues(site):
    """Fix 6（r3c M1）：390 寬時側欄的維度勾選框點擊區不足（axe target-size serious）。"""
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/study?pid={pid}")
        B.emulate_width(drv, 390)
        time.sleep(0.3)
        drv.execute_script("window.scrollTo(0, 0)")
        _study_sidebar_picked_here(drv)
        _axe_clean(drv, "study-sidebar-390")
        B.assert_no_js_errors(drv, "study-sidebar-390")
    finally:
        drv.quit()


def test_study_empty_hint_is_not_cut_off_when_the_paper_sidebar_is_open(driver):
    """Fix 6（r3c L5）：側欄打開時，中間「還沒有比較矩陣…」的提示整句要在矩陣區裡看得到（舊版單行、左右被切掉）。
    用自己的全新合成站：同模組的其他測試會產生比較矩陣，Study 會自動載入最近的矩陣，空狀態就不見了（不靠執行順序）。"""
    info, proc = B.start_server()
    try:
        B.login(driver, info)
        _empty_hint_check(driver, info)
    finally:
        B.stop_server(proc)


def _empty_hint_check(drv, site):
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyView)"), 30)
    # Fix 7（r3d L11）：側欄只有圖示，提示不能只叫人「按左側『文獻選取』」；提示裡要有一個看得到、能用鍵盤按的按鈕直接打開它。
    opener = [b for b in drv.find_elements(By.CSS_SELECTOR, "#matrixContainer .matrix-placeholder-hint button")
              if b.is_displayed()]
    assert opener, "空狀態提示只有文字，沒有可以直接打開「文獻選取」的按鈕（側欄只有圖示）"
    assert "文獻選取" in opener[0].text, opener[0].text
    opener[0].send_keys(Keys.ENTER)
    B.wait_for(drv, lambda d: d.execute_script(
        "var s = document.getElementById('sidebar-pane'); var t = document.getElementById('tab-papers');"
        "return !!(s && !s.classList.contains('collapsed') && t && t.classList.contains('active'))"), 10)
    time.sleep(1)
    box = drv.execute_script(
        "var h = document.querySelector('#matrixContainer .matrix-placeholder-hint');"
        "var p = document.getElementById('matrix-pane').getBoundingClientRect();"
        "if (!h) return null; var r = h.getBoundingClientRect();"
        "return {left: r.left, right: r.right, paneLeft: p.left, paneRight: p.right, width: r.width};")
    assert box, "沒有找到空狀態提示"
    assert box["left"] >= box["paneLeft"] - 1 and box["right"] <= box["paneRight"] + 1, f"提示被矩陣區左右切掉：{box}"


def test_manuscript_version_menus_have_real_labels(logged_in, site):
    drv = logged_in
    _open(drv, site, "/manuscript/?pid={pid}", settle=2.5)
    _axe_clean(drv, "manuscript（best-practice）", rules=["aria-dialog-name", "label-title-only"])


def test_citation_import_error_is_plain_and_next_to_the_field(logged_in, site):
    drv = logged_in
    _open(drv, site, "/literature?pid={pid}", settle=2.5)
    box = drv.find_element(By.ID, "libImportText")
    button = drv.find_element(By.XPATH, "//button[contains(., '匯入引用資料')]")
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", box)
    box.clear()
    box.send_keys("this is not json")
    _click(drv, button)
    # 先等「有任何回應」（欄位旁的錯誤或提示條），再判斷回應長什麼樣：舊版只有右上角的提示條。
    B.wait_for(drv, lambda d: [e for e in d.find_elements(By.ID, "libImportError") if e.is_displayed()]
               or d.execute_script("return document.querySelectorAll('[data-rt-notice]').length"), 10)
    toasts = drv.execute_script("return Array.from(document.querySelectorAll('[data-rt-notice]')).map(n => n.innerText).join(' | ')")
    assert "SyntaxError" not in toasts and "JSON 解析失敗" not in toasts, f"錯誤仍以原始例外的提示條出現：{toasts!r}"
    shown = [e for e in drv.find_elements(By.ID, "libImportError") if e.is_displayed()]
    assert shown, f"欄位旁沒有錯誤訊息（提示條：{toasts!r}）"
    err = shown[0]
    text = err.text
    assert "CSL JSON" in text, f"錯誤沒有說要貼什麼：{text!r}"
    for bad in ("SyntaxError", "JSON Parse error", "Unexpected", "unknown"):
        assert bad not in text, f"錯誤顯示瀏覽器的例外字串 {bad!r}：{text!r}"
    assert box.get_attribute("aria-invalid") == "true", "欄位沒有標 aria-invalid"
    assert drv.execute_script("return document.activeElement && document.activeElement.id") == "libImportText", "焦點沒有回到欄位"
    # 錯誤在欄位正下方（不在右上角）：垂直距離很近、水平有重疊。
    near = drv.execute_script(
        "var a = arguments[0].getBoundingClientRect(), b = arguments[1].getBoundingClientRect();"
        "return b.top >= a.bottom - 2 && b.top - a.bottom < 40 && b.left < a.right && b.right > a.left;", box, err)
    assert near, "錯誤訊息不在欄位旁"

    box.clear()
    box.send_keys(json.dumps([{"title": "Fix5 import probe", "DOI": "10.5555/fix5.import"}]))
    _click(drv, button)
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "libImportError").is_displayed(), 10)
    B.wait_for(drv, lambda d: "Fix5 import probe" in d.find_element(By.ID, "libraryTableBody").text, 20)
    assert drv.find_element(By.ID, "libImportText").get_attribute("aria-invalid") is None
    B.assert_no_js_errors(drv)


def test_literature_library_titles_are_readable_at_phone_width(site):
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/literature?pid={pid}", settle=2.5)
        width = B.emulate_width(drv, 390)
        B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#libraryTableBody tr.lib-row"), 20)
        time.sleep(0.5)
        cells = drv.execute_script(
            "return Array.from(document.querySelectorAll('#libraryTableBody tr.lib-row')).slice(0, 4).map(function (r) {"
            "  var td = r.children[1]; return td ? Math.round(td.getBoundingClientRect().width) : 0; });")
        assert cells, "文獻庫沒有列"
        assert min(cells) >= 200, f"手機寬度 {width} 時文獻標題欄只有 {cells} px（標題會一個字一行）"
        problems = B.key_controls_problems(drv, ["#libraryTableBody .lib-pick", "#libraryTableBody .btn-group button"], width)
        assert not problems, f"手機寬度 {width} 時文獻庫的勾選或決策按鈕點不到：{problems}"
        assert B.no_horizontal_scroll(drv), "文獻頁在手機寬度會左右捲動"
    finally:
        drv.quit()


def test_literature_step4_fits_a_phone_width(site):
    """Fix 7（審查 r3d M3）：390 px 寬時，步驟 4（解析與翻譯全文）的工具列與文件表不能一字一行、不能左右捲、刪除鈕不能被切掉。"""
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/literature?pid={pid}", settle=2.5)
        gap = B.local_cdn_gap(drv)
        if gap:
            pytest.skip(gap)
        width = B.emulate_width(drv, 390)
        B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#pipelineTableBody .btn-outline-danger"), 20)
        time.sleep(0.5)
        m = drv.execute_script("""
            var card = document.getElementById('step4-parse');
            var wrap = card.querySelector('.table-responsive');
            var btns = Array.from(card.querySelectorAll('.card-body > div:first-child > .btn'));
            var ids = Array.from(card.querySelectorAll('#pipelineTableBody tr td:nth-child(2) > div:first-child'));
            return {
                cardOverflow: card.scrollWidth - card.clientWidth,
                tableOverflow: wrap ? wrap.scrollWidth - wrap.clientWidth : 0,
                toolbarButtons: btns.map(function (b) { return [b.innerText.trim(), Math.round(b.getBoundingClientRect().height)]; }),
                idWidths: ids.map(function (d) { return Math.round(d.getBoundingClientRect().width); })
            };""")
        assert m["cardOverflow"] <= 1 and m["tableOverflow"] <= 1, f"手機寬度 {width} 時步驟 4 要左右捲動：{m}"
        tall = [b for b in m["toolbarButtons"] if b[1] > 44]
        assert not tall, f"手機寬度 {width} 時步驟 4 工具列的按鈕被擠成好幾行（一字一行）：{tall}"
        assert m["idWidths"] and min(m["idWidths"]) >= 150, f"手機寬度 {width} 時文件名稱欄只有 {m['idWidths']} px（一字一行）"
        problems = B.key_controls_problems(drv, ["#pipelineTableBody .btn-outline-danger", "#pipelineTableBody .btn-trigger-ai"], width)
        assert not problems, f"手機寬度 {width} 時步驟 4 的操作按鈕點不到：{problems}"
        assert B.no_horizontal_scroll(drv), "文獻頁在手機寬度會左右捲動"
    finally:
        drv.quit()


@pytest.mark.parametrize("width", [1280, 390])
def test_paq_header_labels_do_not_overlap_their_values(site, width):
    """R3b L1：PAQ 標頭的小標籤（研究代碼、研究名稱、負責人）不得壓在值上。"""
    drv = B.make_driver(max(width, 1024), 900)
    try:
        B.login(drv, site)
        _open(drv, site, "/paq?pid={temp}", settle=2.5)
        if width < 1024:
            B.emulate_width(drv, width)
        B.wait_for(drv, lambda d: "載入" not in d.find_element(By.ID, "header-pname").text, 20)
        time.sleep(0.5)
        pairs = drv.execute_script(
            "var out = [];"
            "['header-pid', 'header-pname', 'header-pi'].forEach(function (id) {"
            "  var v = document.getElementById(id); if (!v) return;"
            "  var label = v.parentElement.querySelector('small');"
            "  if (!label) return;"
            # 量文字本身（Range 的字形框），不量元素框：line-height: 1 時元素框不重疊，字卻會畫出框外壓到下一行。
            "  function ink(el) { var r = document.createRange(); r.selectNodeContents(el); return r.getBoundingClientRect(); }"
            "  var a = ink(label), b = ink(v);"
            "  out.push([label.textContent.trim(), Math.round(a.bottom * 10) / 10, Math.round(b.top * 10) / 10]);"
            "});"
            "return out;")
        assert len(pairs) == 3, f"找不到標頭的三組標籤：{pairs}"
        overlaps = [p for p in pairs if p[1] > p[2] + 0.5]
        assert not overlaps, f"寬度 {width}：標籤壓在值上（標籤底, 值頂）：{overlaps}"
    finally:
        drv.quit()


def test_paq_panel_header_buttons_are_at_least_24px(logged_in, site):
    """CI 的 axe 加了 wcag22aa 之後，Chrome 抓到 PAQ 三個區塊標頭的放大／收合／全螢幕按鈕小於 24×24（target-size，WCAG 2.5.8）。
    WebKitGTK 的版面剛好落在「間距足夠」的例外裡，axe 不報；所以這裡直接量按鈕大小，兩種瀏覽器都一樣嚴。"""
    drv = logged_in
    _open(drv, site, "/paq?pid={temp}", settle=2.5)
    sizes = drv.execute_script(
        "return Array.from(document.querySelectorAll('button[onclick^=\"toggleMaximize\"], button[onclick^=\"togglePanel\"],"
        " button[onclick=\"requestCubeFullscreen()\"]')).map(function (b) {"
        "  var r = b.getBoundingClientRect(); return [b.getAttribute('aria-label'), Math.round(r.width), Math.round(r.height)]; });")
    assert len(sizes) >= 7, f"找不到 PAQ 區塊標頭的按鈕：{sizes}"
    small = [s for s in sizes if s[1] < 24 or s[2] < 24]
    assert not small, f"PAQ 區塊標頭按鈕小於 24×24 px（名稱, 寬, 高）：{small}"


def test_floating_ai_search_button_is_icon_only_at_phone_width(site):
    """Fix 6（r3c L6）：390 寬時右下角浮動的「AI 找文獻」只留 44×44 的圖示鈕（仍有名稱），少蓋住文獻庫的批次按鈕。"""
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/literature?pid={pid}", settle=2.5)
        B.emulate_width(drv, 390)
        time.sleep(0.5)
        fab = drv.find_element(By.ID, "btnLitChatOpen")
        size = drv.execute_script("var r = arguments[0].getBoundingClientRect(); return [r.width, r.height];", fab)
        assert size[0] <= 48 and size[1] <= 48, f"手機寬度的浮動鈕仍是整條文字鈕：{size}"
        assert size[0] >= 24 and size[1] >= 24, f"浮動鈕小於 24×24：{size}"
        assert fab.get_attribute("aria-label") == "AI 找文獻"
    finally:
        drv.quit()


def test_study_notes_header_save_stays_on_one_line_and_hint_is_plain(logged_in, site):
    """Fix 6（r3c L8）：筆記面板的「儲存」不斷成兩行；筆記欄提示字不中英混雜。"""
    import re

    drv = logged_in
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!window.studyCore"), 30)
    save = drv.find_element(By.XPATH, "//div[@id='aux-notes-pane']//button[normalize-space()='儲存']")
    lines = drv.execute_script(
        "var b = arguments[0], cs = getComputedStyle(b), lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.5;"
        "return b.getBoundingClientRect().height / lh;", save)
    assert lines < 1.6, f"「儲存」斷成 {lines:.1f} 行"
    hint = drv.find_element(By.ID, "study-notes").get_attribute("placeholder")
    assert not re.search(r"[A-Za-z]", hint), f"筆記欄提示字中英混雜：{hint!r}"


@pytest.mark.parametrize("width", [1280, 390])
def test_literature_notices_do_not_cover_the_current_study_or_the_ai_button(site, width):
    """Fix 6（r3c L4）：文獻頁的提示（例如「已上傳…下一步：按『文獻解析』」）不能蓋住頁首的「目前研究」，
    手機寬度也不能蓋住右下角的「AI 找文獻」浮動鈕。"""
    drv = B.make_driver(width, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/literature?pid={pid}", settle=2.5)
        if width < 1280:
            B.emulate_width(drv, width)
            time.sleep(0.5)
        B.wait_for(drv, lambda d: d.execute_script("return !!window.RtUI"), 30)
        boxes = drv.execute_script(
            # 文獻頁真的會出現的兩種提示（literature_app.js 上傳成功／失敗），長度和審查者截圖相同。
            "window.RtUI.notify('已上傳「real-paper.pdf」。下一步：在下方清單按「文獻解析」。', 'success');"
            "window.RtUI.notify('上傳失敗: 這個檔案的內容不是 PDF（只有副檔名像）。請上傳論文的 PDF 檔，或 PNG／JPEG／TIFF 等圖片。');"
            "function box(el){ if(!el) return null; var r = el.getBoundingClientRect();"
            "  return {left: r.left, top: r.top, right: r.right, bottom: r.bottom, w: r.width, h: r.height}; }"
            "var notes = Array.prototype.map.call(document.querySelectorAll('[data-rt-notice]'), box);"
            "var pid = document.getElementById('currentPid');"
            "return {notes: notes, current: box(pid && pid.parentElement),"
            "        fab: box(document.getElementById('btnLitChatOpen'))};")
        assert len(boxes["notes"]) == 2, boxes

        def overlaps(a, b):
            return a and b and b["w"] > 0 and b["h"] > 0 and not (
                a["right"] <= b["left"] or b["right"] <= a["left"] or a["bottom"] <= b["top"] or b["bottom"] <= a["top"])

        for note in boxes["notes"]:
            assert not overlaps(note, boxes["current"]), f"提示蓋住了頁首的「目前研究」：{note} vs {boxes['current']}"
            assert not overlaps(note, boxes["fab"]), f"提示蓋住了「AI 找文獻」浮動鈕：{note} vs {boxes['fab']}"
    finally:
        drv.quit()


def test_study_toolbar_is_readable_at_phone_width(site):
    """Fix 8（審查 r3e L4）：390 px 寬時 Study 工具列擠壞：「閱讀器顯示內容」下拉被擠成看不出字、矩陣標題被截成「已…」。
    工具列要換行：下拉至少 150 px 寬、矩陣標題整句看得到，而且整頁不能左右捲。"""
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _study_matrix_loaded(drv, site)
        width = B.emulate_width(drv, 390)
        time.sleep(0.5)
        drv.execute_script("document.getElementById('matrix-title').textContent = '已比較 2 篇：預設五維';")
        time.sleep(0.3)
        box = drv.execute_script(
            "var s = document.getElementById('study-content-mode-select').getBoundingClientRect();"
            "var t = document.getElementById('matrix-title');"
            "var p = document.getElementById('matrix-pane').getBoundingClientRect();"
            "return {select: Math.round(s.width), titleCut: t.scrollWidth > t.clientWidth + 1,"
            " titleRight: Math.round(t.getBoundingClientRect().right), paneRight: Math.round(p.right)};")
        assert box["select"] >= 150, f"手機寬度 {width} 時「閱讀器顯示內容」下拉只有 {box['select']} px，看不出選了什麼"
        assert not box["titleCut"], f"手機寬度 {width} 時矩陣標題被截斷：{box}"
        assert box["titleRight"] <= box["paneRight"] + 1, f"矩陣標題超出矩陣區：{box}"
        assert B.no_horizontal_scroll(drv), "Study 在手機寬度會左右捲動"
        B.assert_no_js_errors(drv, "study-toolbar-390")
    finally:
        drv.quit()


def test_dashboard_tabs_stay_on_one_row_at_phone_width(site):
    """Fix 8（審查 r3e L8）：390 px 寬時首頁「正式研究」分頁標籤掉到下一行、沒有分頁外框。兩個分頁要在同一行。"""
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/")
        width = B.emulate_width(drv, 390)
        time.sleep(0.5)
        tops = drv.execute_script(
            "return ['tab-temp', 'tab-formal'].map(function (id) {"
            "  var r = document.getElementById(id).getBoundingClientRect(); return [Math.round(r.top), Math.round(r.right)]; });")
        assert tops[0][0] == tops[1][0], f"手機寬度 {width} 時兩個分頁不在同一行：{tops}"
        assert max(r for _, r in tops) <= width + 1, f"分頁超出畫面寬度 {width}：{tops}"
        assert "研究構想" in drv.find_element(By.ID, "tab-temp").text
        assert B.no_horizontal_scroll(drv), "首頁在手機寬度會左右捲動"
        _axe_clean(drv, "dashboard-390")
    finally:
        drv.quit()
