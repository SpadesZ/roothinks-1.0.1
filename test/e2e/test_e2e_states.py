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
