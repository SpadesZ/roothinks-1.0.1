# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_manuscript.py
# 建立時間: 2026-12-12 +08:00；版本: v1.3（Fix 8 r3e L2：放進全文後沒存全文就離開要先問）v1.2（Round 3 審查 r3a H1、M6；v1.2 過濾後的圖片都有網址與 alt；v1.1 存檔訊息與面板標題用中文）
# 目的: 寫論文（Manuscript）的主要任務在真的瀏覽器裡走一遍（真 app、假模型、合成資料）：
#   1. 儲存型 XSS（H1）：使用者在 AI 起草對話打的 HTML、模型回覆夾帶的 HTML、別人存進章節／全文的 HTML，
#      送出當下、重新整理後、以及「另一位成員（reader，檢視者）」開啟時都只能顯示成文字，不能執行。
#   2. 寫作任務（M6）：請 AI 起草 → 草稿卡（不是原始 JSON）→ 放進章節編輯 → 存成新版（章節版本出現 V0.1）
#      → 取得引用建議並採用（只記錄，不改正文）。
# 本機 CDN 被擋（Socket.IO／Bootstrap 載不到）時整支跳過並說明；CI（ROOTHINKS_REQUIRE_E2E=1）一定要跑。
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

import browser as B

USER_PAYLOAD = '請幫我寫引言 xss-probe <img src=x onerror="window.__xss=11"><b onmouseover="window.__xss=12">粗</b>'


def _open_manuscript(drv, site):
    drv.get(site["url"] + f"/manuscript/?pid={site['pid']}")
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    gap = B.local_cdn_gap(drv)
    if gap:
        pytest.skip(f"manuscript：{gap}")
    B.wait_for(drv, lambda d: d.execute_script(
        "return !!(window.wsApp && wsApp.socket && wsApp.socket.connected)"), 30)
    time.sleep(1.5)  # 初次載入：章節最新版、主論文最新版、對話紀錄


def _xss(drv):
    return drv.execute_script("return window.__xss === undefined ? null : window.__xss")


def _no_live_markup(drv, where):
    """畫面上沒有任何會執行的標籤或屬性（img[src=x]、on* 屬性、javascript: 連結、script）。"""
    bad = drv.execute_script("""
        var roots = ['chatCanvas', 'editorCanvas', 'fusionCanvas'].map(function (id) { return document.getElementById(id); })
            .filter(Boolean);
        var out = [];
        roots.forEach(function (r) {
            r.querySelectorAll('*').forEach(function (el) {
                if (el.tagName === 'SCRIPT') out.push(r.id + ': <script>');
                if (el.tagName === 'IMG' && /(^|\\/)x$/.test(el.getAttribute('src') || '')) out.push(r.id + ': <img src=x>');
                Array.prototype.forEach.call(el.attributes, function (a) {
                    if (/^on/i.test(a.name)) out.push(r.id + ': ' + el.tagName + '[' + a.name + ']');
                    if (/^\\s*javascript:/i.test(a.value || '')) out.push(r.id + ': ' + el.tagName + '[' + a.name + '=javascript:]');
                });
            });
        });
        return out;""")
    assert not bad, f"{where}：不可信內容變成了會執行的標籤或屬性：{bad[:6]}"
    assert _xss(drv) is None, f"{where}：不可信內容被當成 HTML 執行（XSS），window.__xss={_xss(drv)}"


def _set_drafter_section(drv, section):
    drv.execute_script(
        "var s = document.getElementById('drafterTargetSection'); s.value = arguments[0];"
        "s.dispatchEvent(new Event('change', {bubbles: true}));", section)
    label = section.capitalize()
    B.wait_for(drv, lambda d: d.execute_script(
        "return document.getElementById('chatCanvas').innerText.indexOf(arguments[0]) >= 0", f"「{label}」的對話紀錄"), 15)
    time.sleep(0.5)


def _chat_text(drv):
    return drv.execute_script("return document.getElementById('chatCanvas').innerText")


def test_stored_section_and_paper_html_is_not_executed(site, driver):
    """別人存的章節與主論文（合成站放了 <img onerror>、onmouseover、javascript: 連結）載入後只剩文字。"""
    B.login(driver, site, email=site["reader_email"])
    _open_manuscript(driver, site)
    B.wait_for(driver, lambda d: "合成摘要" in d.execute_script(
        "return (document.getElementById('fusionCanvas') || {}).innerText || ''"), 20)
    _no_live_markup(driver, "主論文（全文）載入")
    B.wait_for(driver, lambda d: "合成摘要" in d.execute_script(
        "return (document.getElementById('editorCanvas') || {}).innerText || ''"), 20)
    _no_live_markup(driver, "章節編輯載入")
    bad_imgs = driver.execute_script(
        "return Array.from(document.querySelectorAll('#fusionCanvas img, #editorCanvas img'))"
        ".filter(i => !i.getAttribute('src') || !i.hasAttribute('alt')).map(i => i.outerHTML)")
    assert not bad_imgs, f"過濾後留下沒有網址或沒有 alt 的圖片（axe image-alt）：{bad_imgs}"
    B.assert_no_js_errors(driver, "manuscript 檢視者")


def test_drafter_chat_is_text_live_after_reload_and_for_another_member(site, driver):
    drv = driver
    B.login(drv, site)
    _open_manuscript(drv, site)
    _set_drafter_section(drv, "introduction")

    box = drv.find_element(By.ID, "chatInput")
    box.send_keys(USER_PAYLOAD)
    box.send_keys(Keys.ENTER)
    B.wait_for(drv, lambda d: d.execute_script("return !!document.querySelector('#chatCanvas .draft-card-btn')"), 40)
    time.sleep(0.5)
    text = _chat_text(drv)
    assert '<img src=x onerror="window.__xss=11">' in text, f"使用者打的文字沒有照原樣顯示：{text[-400:]!r}"
    assert 'onerror="window.__xss=22"' in text, "模型回覆裡夾帶的 HTML 沒有照原樣顯示成文字"
    assert '{"' not in text and '"draft_content"' not in text, f"對話裡出現原始 JSON：{text[-400:]!r}"
    _no_live_markup(drv, "送出當下")

    # 重新整理：對話紀錄從伺服器重播
    _open_manuscript(drv, site)
    _set_drafter_section(drv, "introduction")
    B.wait_for(drv, lambda d: "xss-probe" in _chat_text(d), 15)
    _no_live_markup(drv, "重新整理後（對話紀錄重播）")
    assert '<img src=x onerror="window.__xss=11">' in _chat_text(drv)

    # 另一位成員（檢視者）開同一章的對話紀錄
    drv.delete_all_cookies()
    B.login(drv, site, email=site["reader_email"])
    _open_manuscript(drv, site)
    _set_drafter_section(drv, "introduction")
    B.wait_for(drv, lambda d: "xss-probe" in _chat_text(d), 15)
    _no_live_markup(drv, "另一位成員開啟對話紀錄")
    B.assert_no_js_errors(drv, "manuscript 起草對話")


def test_writing_task_draft_import_save_and_cite(site, driver):
    """寫作主要任務（UX_TASKS T9）：起草 → 放進章節編輯 → 存成新版 → 引用建議 → 採用（只記錄）。"""
    drv = driver
    B.login(drv, site)
    _open_manuscript(drv, site)
    _set_drafter_section(drv, "discussion")
    box = drv.find_element(By.ID, "chatInput")
    box.send_keys("請幫我寫討論的第一段")
    box.send_keys(Keys.ENTER)
    # 進行中有狀態文字，而且有「中止」可按
    card_btn = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "#chatCanvas .draft-card-btn"), 40)
    body = drv.execute_script("return arguments[0].parentNode.innerText", card_btn)
    assert "Perovskite films" in body and "[1]" in body, f"草稿卡內容不對：{body!r}"
    assert card_btn.get_attribute("aria-label"), "草稿卡的匯入按鈕沒有名稱"

    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", card_btn)
    card_btn.click()
    B.wait_for(drv, lambda d: "Perovskite films" in d.execute_script(
        "return document.getElementById('editorCanvas').innerText"), 15)
    label = drv.find_element(By.ID, "sectionDropdownBtn").text
    assert "Discussion" in label, f"草稿沒有放進目標章節（目前章節：{label!r}）"

    save = drv.find_element(By.ID, "btnSaveSection")
    assert "存成新版" in save.text
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", save)
    save.click()
    B.wait_for(drv, lambda d: d.execute_script(
        "return Array.from(document.querySelectorAll('#sectionVersion option')).some(o => /V0\\.1/.test(o.textContent))"), 20)
    status = drv.find_element(By.ID, "saveStatus").text
    assert "saved as" not in status.lower() and "V0.1" in status, f"存檔後的狀態不是中文或沒寫版本：{status!r}"

    # 引用：點正文段落 → 「引用」→ 建議卡 → 採用（只記錄，不改正文）
    before = drv.execute_script("return document.getElementById('editorCanvas').innerText")
    drv.execute_script("""
        var p = document.querySelector('#editorCanvas .card-content');
        var r = document.createRange(); r.selectNodeContents(p); r.collapse(true);
        var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);""")
    cite = drv.find_element(By.CSS_SELECTOR, "button[onclick*='manuscriptCitation.open']")
    cite.click()
    B.wait_for(drv, lambda d: d.execute_script(
        "var h = document.getElementById('citSuggestions'); return h && !h.querySelector('.spinner-border') && h.innerText.trim().length > 0"), 20)
    title = drv.find_element(By.ID, "citationOffcanvasLabel").text
    heading = drv.execute_script("return document.body.innerText")
    assert "(Citation)" not in title and "(Manuscript)" not in heading, f"面板或頁首仍是中英混排：{title!r}"
    accept = drv.find_elements(By.CSS_SELECTOR, "#citSuggestions .cit-accept")
    assert accept, "引用建議沒有任何可採用的文獻：" + drv.execute_script(
        "return document.getElementById('citSuggestions').innerText")
    accept[0].click()
    B.wait_for(drv, lambda d: "已記錄：採用" in d.execute_script(
        "return document.getElementById('citSuggestions').innerText"), 15)
    assert drv.execute_script("return document.getElementById('editorCanvas').innerText") == before, \
        "採用引用不應自動改動正文"
    B.assert_no_js_errors(drv, "寫作任務")


# ---------------------------------------------------------------------------
# Fix 7（Round 3 審查 d H1）：寫 → 存 → 放進全文 → 匯出 Word，只用鍵盤也走得完，而且 docx 裡是使用者眼前的新內容。
# ---------------------------------------------------------------------------

_CAPTURE_DOCX_JS = """
window.__rtDocx = null;
if (!window.__rtFetchWrapped) {
    window.__rtFetchWrapped = true;
    var orig = window.fetch;
    window.fetch = function (url, opts) {
        return orig.apply(this, arguments).then(function (res) {
            if (String(url).indexOf('/manuscript/api/export/docx/') >= 0 && res.ok) {
                res.clone().arrayBuffer().then(function (buf) {
                    var bytes = new Uint8Array(buf), bin = '';
                    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
                    window.__rtDocx = btoa(bin);
                });
            }
            return res;
        });
    };
}
"""


def _docx_text(drv, timeout=30):
    """等 _CAPTURE_DOCX_JS 收到伺服器回的 .docx，回傳 word/document.xml 裡的純文字。"""
    import base64
    import io
    import re
    import zipfile
    b64 = B.wait_for(drv, lambda d: d.execute_script("return window.__rtDocx"), timeout)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(b64))) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    return re.sub(r"<[^>]+>", "", xml)


def _active(drv):
    return drv.execute_script(
        "var a = document.activeElement; if (!a) return '';"
        "return (a.id ? '#' + a.id : a.tagName.toLowerCase()) + (a.getAttribute('data-card-action') ? '[' + a.getAttribute('data-card-action') + ']' : '')"
        " + (a.className && typeof a.className === 'string' ? '.' + a.className.split(' ').join('.') : '')")


def _tab_until(drv, predicate_js, what, limit=160, reverse=False):
    """只按 Tab（或 Shift+Tab）直到焦點落在 predicate_js（以 el 為參數）為真的元素；到不了就失敗並說按了幾次。"""
    from selenium.webdriver.common.action_chains import ActionChains
    check = "var el = document.activeElement; return !!(el && (" + predicate_js + "));"
    seen = []
    for i in range(limit):
        if drv.execute_script(check):
            return i
        chain = ActionChains(drv)
        if reverse:
            chain.key_down(Keys.SHIFT).send_keys(Keys.TAB).key_up(Keys.SHIFT)
        else:
            chain.send_keys(Keys.TAB)
        chain.perform()
        time.sleep(0.05)
        seen.append(_active(drv))
    if drv.execute_script(check):
        return limit
    raise AssertionError(f"只用鍵盤按了 {limit} 次 {'Shift+' if reverse else ''}Tab 都到不了{what}；"
                         f"焦點走過：{sorted(set(seen))[:60]}")


def _press(drv, key):
    from selenium.webdriver.common.action_chains import ActionChains
    ActionChains(drv).send_keys(key).perform()


def test_keyboard_only_write_save_push_export_puts_the_new_text_in_the_docx(site, driver):
    """H1：章節卡片的「推送到全文」鍵盤到得了（不是只在滑鼠懸停時才出現），匯出的 docx 是剛寫、剛推送的內容。"""
    drv = driver
    B.login(drv, site)
    _open_manuscript(drv, site)
    B.wait_for(drv, lambda d: "合成摘要" in d.execute_script("return document.getElementById('editorCanvas').innerText"), 20)
    drv.execute_script(_CAPTURE_DOCX_JS)
    drv.execute_script("document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0);")
    marker = "KBDONLY7731 鍵盤寫的新句子。"

    # 寫：Tab 到章節編輯，插入點要在卡片內文裡（打的字才會被存、被放進全文），直接打字
    # WebKit 的焦點落在外層編輯根 #editorCanvas；Chrome 把卡片內文（內層 contenteditable）當成自己的編輯根，
    # 焦點直接落在 .card-content。兩種都算到了，要求不變：焦點在章節編輯裡，插入點在卡片內文裡。
    _tab_until(drv, "(el.id === 'editorCanvas' || (el.matches && el.matches('#editorCanvas .card-content'))) && (function () { var s = getSelection(); if (!s.rangeCount) return false;"
                    " var n = s.getRangeAt(0).commonAncestorContainer; n = n.nodeType === 3 ? n.parentNode : n;"
                    " return !!(n && n.closest && n.closest('#editorCanvas .card-content')); })()",
               "章節編輯（插入點在卡片內文裡）")
    _press(drv, marker)
    B.wait_for(drv, lambda d: "KBDONLY7731" in d.execute_script("return document.getElementById('editorCanvas').innerText"), 10)

    # 存：Tab 到「存成新版」，Enter
    _tab_until(drv, "el.id === 'btnSaveSection'", "「存成新版」", reverse=True)
    _press(drv, Keys.ENTER)
    B.wait_for(drv, lambda d: "V0." in (d.find_element(By.ID, "saveStatus").text or ""), 20)

    # 放進全文：章節卡片上的「推送到全文」要鍵盤到得了，而且看得到（不是 display:none／只在 hover 時出現）
    _tab_until(drv, "el.matches && el.matches('#editorCanvas .editor-card [data-card-action=\"push\"]')", "章節卡片的「推送到全文」")
    # 也不能是鍵盤陷阱：從卡片按鈕繼續按 Tab，要能離開章節編輯
    _tab_until(drv, "!(el.closest && el.closest('#editorCanvas')) && el !== document.body", "章節編輯之後的元素（Tab 被困在章節編輯裡）", limit=12)
    _tab_until(drv, "el.matches && el.matches('#editorCanvas .editor-card [data-card-action=\"push\"]')", "章節卡片的「推送到全文」",
               reverse=True, limit=12)
    visible = drv.execute_script(
        "var el = document.activeElement, r = el.getBoundingClientRect(), cs = getComputedStyle(el.parentNode);"
        "return r.width >= 24 && r.height >= 24 && cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.5")
    assert visible, "「推送到全文」拿到焦點時看不到（小於 24 px 或被隱藏）"
    _press(drv, Keys.ENTER)
    B.wait_for(drv, lambda d: "KBDONLY7731" in d.execute_script("return document.getElementById('fusionCanvas').innerText"), 10)

    # 另外一定要有一顆一直看得到的「放進全文」（觸控使用者沒有 hover）
    always = drv.execute_script(
        "var b = document.getElementById('btnPushToFusion'); if (!b) return null;"
        "var r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(b).visibility !== 'hidden'")
    assert always, "章節編輯的工具列沒有一直看得到的「放進全文」按鈕（#btnPushToFusion）"

    # 匯出：Shift+Tab 回到「匯出 Word」，Enter。Abstract 已放進全文，提醒裡不能再說 Abstract 比全文新；
    # 同一個合成站前面的測試存過 Discussion 卻沒放進全文，所以可能會提醒那一章——用鍵盤選「照目前全文匯出」。
    _tab_until(drv, "el.id === 'btnExportWord'", "「匯出 Word」", reverse=True, limit=200)
    _press(drv, Keys.ENTER)
    B.wait_for(drv, lambda d: d.execute_script("return window.__rtDocx") or d.find_elements(By.CSS_SELECTOR, ".rt-dialog"), 20)
    dialogs = drv.find_elements(By.CSS_SELECTOR, ".rt-dialog")
    if dialogs:
        assert "Abstract" not in dialogs[0].text, f"Abstract 已放進全文，提醒卻還說它比全文新：{dialogs[0].text!r}"
        _tab_until(drv, "el.getAttribute('data-rt-choice') === 'as_is'", "提醒裡的「照目前全文匯出」", limit=6)
        _press(drv, Keys.ENTER)
    text = _docx_text(drv)
    assert "KBDONLY7731" in text, f"匯出的 docx 沒有剛寫、剛推送的內容：{text[:300]!r}"
    B.assert_no_js_errors(drv, "鍵盤寫→推送→匯出")


def test_export_warns_when_a_section_is_newer_than_the_full_text_and_can_merge_first(site, driver):
    """H1：章節存了新版卻還沒放進全文時，按「匯出 Word」要先提醒；選「先放進全文再匯出」，docx 裡就是新內容。"""
    drv = driver
    B.login(drv, site)
    _open_manuscript(drv, site)
    B.wait_for(drv, lambda d: "合成摘要" in d.execute_script("return document.getElementById('editorCanvas').innerText"), 20)
    drv.execute_script(_CAPTURE_DOCX_JS)
    # 這支測的是匯出前的提醒，不是鍵盤操作：用滑鼠的方式把插入點放進卡片內文尾端再打字
    drv.execute_script(
        "var c = document.querySelector('#editorCanvas .card-content'); c.scrollIntoView({block: 'center', behavior: 'instant'});"
        "(c.getAttribute('tabindex') !== null ? c : document.getElementById('editorCanvas')).focus();"
        "var r = document.createRange(); r.selectNodeContents(c); r.collapse(false);"
        "var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);")
    _press(drv, "STALE5512 還沒放進全文的新句子。")
    B.wait_for(drv, lambda d: "STALE5512" in d.execute_script(
        "return document.querySelector('#editorCanvas .card-content').innerText"), 10)
    save = drv.find_element(By.ID, "btnSaveSection")
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", save)
    save.click()
    B.wait_for(drv, lambda d: "V0." in (d.find_element(By.ID, "saveStatus").text or ""), 20)
    assert "STALE5512" not in drv.execute_script("return document.getElementById('fusionCanvas').innerText")

    export = drv.find_element(By.ID, "btnExportWord")
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", export)
    export.click()
    dialog = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, ".rt-dialog[role=alertdialog]"), 10)
    assert "全文" in dialog.text and "Abstract" in dialog.text, f"提醒沒有說出哪一章比全文新：{dialog.text!r}"
    assert drv.execute_script("return window.__rtDocx") is None, "還沒回答提醒就已經匯出了"
    merge = dialog.find_element(By.CSS_SELECTOR, "[data-rt-choice='merge']")
    assert merge == drv.switch_to.active_element, "提醒的預設焦點應該在「先放進全文再匯出」"
    merge.click()
    text = _docx_text(drv)
    assert "STALE5512" in text, f"選了「先放進全文再匯出」，docx 卻沒有新內容：{text[:300]!r}"
    assert "STALE5512" in drv.execute_script("return document.getElementById('fusionCanvas').innerText")
    B.assert_no_js_errors(drv, "匯出前提醒全文過舊")


def _type_into_card(drv, text):
    """把插入點放進章節卡片內文尾端（像滑鼠點進去那樣）再打字。"""
    drv.execute_script(
        "var c = document.querySelector('#editorCanvas .card-content'); c.scrollIntoView({block: 'center', behavior: 'instant'});"
        "(c.getAttribute('tabindex') !== null ? c : document.getElementById('editorCanvas')).focus();"
        "var r = document.createRange(); r.selectNodeContents(c); r.collapse(false);"
        "var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);")
    _press(drv, text)
    B.wait_for(drv, lambda d: text.split()[0] in d.execute_script(
        "return document.querySelector('#editorCanvas .card-content').innerText"), 10)


def _ask_draft_and_import(drv, prompt):
    before = len(drv.find_elements(By.CSS_SELECTOR, "#chatCanvas .draft-card-btn"))
    box = drv.find_element(By.ID, "chatInput")
    box.send_keys(prompt)
    box.send_keys(Keys.ENTER)
    B.wait_for(drv, lambda d: len(d.find_elements(By.CSS_SELECTOR, "#chatCanvas .draft-card-btn")) > before, 40)
    btn = drv.find_elements(By.CSS_SELECTOR, "#chatCanvas .draft-card-btn")[-1]
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", btn)
    btn.click()


def _editor_text(drv):
    return drv.execute_script("return document.getElementById('editorCanvas').innerText")


def test_importing_an_ai_draft_never_silently_wipes_unsaved_section_text(site, driver):
    """M1：章節裡有還沒存成新版的文字時，「放進章節編輯」要先問（預設插在游標處），取代之後也要能復原。"""
    drv = driver
    B.login(drv, site)
    _open_manuscript(drv, site)
    B.wait_for(drv, lambda d: "合成摘要" in _editor_text(d), 20)
    _set_drafter_section(drv, "abstract")
    _type_into_card(drv, "UNSAVED8841 我還沒存的段落。")

    _ask_draft_and_import(drv, "請幫我改寫摘要")
    dialog = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, ".rt-dialog[role=alertdialog]"), 10)
    assert "UNSAVED8841" in _editor_text(drv), "還沒回答就已經清掉了使用者的文字"
    insert = dialog.find_element(By.CSS_SELECTOR, "[data-rt-choice='insert']")
    assert insert == drv.switch_to.active_element, "預設應該是「插在游標處」（不會丟掉文字的那一個）"
    insert.click()
    B.wait_for(drv, lambda d: "Perovskite films" in _editor_text(d), 10)
    assert "UNSAVED8841" in _editor_text(drv), "選了「插在游標處」，原本的文字卻不見了"

    # 取代也可以，但取代後要能一鍵復原
    _ask_draft_and_import(drv, "請再給我一版摘要")
    dialog = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, ".rt-dialog[role=alertdialog]"), 10)
    dialog.find_element(By.CSS_SELECTOR, "[data-rt-choice='replace']").click()
    B.wait_for(drv, lambda d: "UNSAVED8841" not in _editor_text(d), 10)
    undo = B.wait_for(drv, lambda d: [b for b in d.find_elements(By.CSS_SELECTOR, "[data-rt-notice] .rt-notice-actions button")
                                      if "復原" in b.text], 10)[0]
    undo.click()
    B.wait_for(drv, lambda d: "UNSAVED8841" in _editor_text(d), 10)
    B.assert_no_js_errors(drv, "匯入 AI 草稿不丟未存文字")


def _leaving_is_blocked(drv):
    """送一個可取消的 beforeunload 給頁面：頁面的守衛呼叫 preventDefault 就代表瀏覽器會問「要離開嗎」。"""
    return drv.execute_script(
        "var e = new Event('beforeunload', {cancelable: true}); window.dispatchEvent(e); return e.defaultPrevented;")


def _click_el(drv, el):
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def test_leaving_after_push_to_full_text_without_saving_it_asks_first(site, driver):
    """Fix 8（審查 r3e L2）：「放進全文」之後沒有存全文新版就離開，全文的變更會安靜消失。
    離開前要讓瀏覽器問一次；存好全文新版之後就不再擋。"""
    drv = driver
    B.login(drv, site)
    _open_manuscript(drv, site)
    B.wait_for(drv, lambda d: "合成摘要" in _editor_text(d), 20)
    assert _leaving_is_blocked(drv) is False, "什麼都沒改就離開也被擋（會讓使用者每次都多按一次）"
    _click_el(drv, drv.find_element(By.ID, "btnPushToFusion"))
    B.wait_for(drv, lambda d: "合成摘要" in d.execute_script("return document.getElementById('fusionCanvas').innerText"), 10)
    assert _leaving_is_blocked(drv) is True, "放進全文、還沒存全文新版就離開，頁面沒有提醒（全文的變更會消失）"
    _click_el(drv, drv.find_element(By.ID, "btnSaveGlobal"))
    B.wait_for(drv, lambda d: _leaving_is_blocked(d) is False, 20)
    B.assert_no_js_errors(drv)
