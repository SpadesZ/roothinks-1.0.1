# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_manuscript.py
# 建立時間: 2026-12-12 +08:00；版本: v1.2（Round 3 審查 r3a H1、M6；v1.2 過濾後的圖片都有網址與 alt；v1.1 存檔訊息與面板標題用中文）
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
