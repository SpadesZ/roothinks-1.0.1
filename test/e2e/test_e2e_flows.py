# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_flows.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U1/U5/U6、F1/F5）
# 目的: 在真的瀏覽器裡走使用者的主要動作（對 e2e_server 的合成站，假 LLM）：
#   確認框可用鍵盤操作並把焦點還回去、文獻篩選可用單鍵＋復原＋批次、文獻解析可按停止、
#   PAQ 全新生成先預覽（採用／捨棄／再試一次＋復原）、Study 比較進行中可停止且保留原表、投稿頁誠實指路。
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

import browser as B


def _open(drv, site, path):
    drv.get(site["url"] + path.format(pid=site["pid"], temp=site["temp_pid"]))
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)


def _click(drv, el):
    """先捲到畫面中央再點（WebKitDriver 不會自己捲動到畫面外的元素）。"""
    drv.execute_script("arguments[0].scrollIntoView({block: 'center'})", el)
    time.sleep(0.2)
    el.click()


def _dialog(drv):
    return B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[role=alertdialog]"), 10)


def _notice_text(drv):
    return drv.execute_script("return Array.from(document.querySelectorAll('[data-rt-notice]')).map(n => n.innerText).join(' | ')")


def test_confirm_dialog_is_keyboard_operable(logged_in, site):
    drv = logged_in
    _open(drv, site, "/")
    drv.execute_script(
        "var b = document.createElement('button'); b.id = 'e2e-opener'; b.textContent = 'open'; document.body.prepend(b); b.focus();"
        "window.__answer = 'pending'; RtUI.confirm('刪除這個研究？', {danger: true, confirmLabel: '刪除'}).then(v => window.__answer = v);")
    box = _dialog(drv)
    assert box.get_attribute("aria-modal") == "true"
    focused = drv.switch_to.active_element
    assert focused.get_attribute("data-rt-dialog") == "cancel", "危險動作的確認框，預設焦點應該在「取消」"
    focused.send_keys(Keys.TAB)
    assert drv.switch_to.active_element.get_attribute("data-rt-dialog") == "confirm"
    drv.switch_to.active_element.send_keys(Keys.TAB)
    assert drv.switch_to.active_element.get_attribute("data-rt-dialog") == "cancel", "Tab 跑出確認框外面（焦點沒有鎖在框內）"
    drv.switch_to.active_element.send_keys(Keys.ESCAPE)
    B.wait_for(drv, lambda d: d.execute_script("return window.__answer") is False, 5)
    assert not drv.find_elements(By.CSS_SELECTOR, "[role=alertdialog]")
    assert drv.switch_to.active_element.get_attribute("id") == "e2e-opener", "關閉確認框後焦點沒有回到原本的按鈕"


def _rows(drv):
    return drv.execute_script(
        "return Array.from(document.querySelectorAll('#libraryTableBody tr.lib-row')).map(r => [r.dataset.entry, r.dataset.status])")


def test_literature_fast_screening_with_keys_undo_and_batch(logged_in, site):
    drv = logged_in
    _open(drv, site, "/literature?pid={pid}")
    B.wait_for(drv, lambda d: len(_rows(d)) >= 7, 30)
    first = next(e for e, s in _rows(drv) if s == "candidate")
    row = drv.find_element(By.CSS_SELECTOR, f'tr.lib-row[data-entry="{first}"]')
    drv.execute_script("arguments[0].focus()", row)
    drv.switch_to.active_element.send_keys("i")
    B.wait_for(drv, lambda d: dict(_rows(d)).get(first) == "included", 15)
    assert drv.switch_to.active_element.get_attribute("data-entry") != first, "按 I 之後焦點沒有移到下一篇"
    assert "復原" in _notice_text(drv), "決定之後沒有提供復原"
    drv.switch_to.active_element.send_keys("z")
    B.wait_for(drv, lambda d: dict(_rows(d)).get(first) == "candidate", 15)

    # 批次：勾兩篇（X 鍵）→ 批次排除 → 一次復原
    cands = [e for e, s in _rows(drv) if s == "candidate"][:2]
    for entry in cands:
        r = drv.find_element(By.CSS_SELECTOR, f'tr.lib-row[data-entry="{entry}"]')
        drv.execute_script("arguments[0].focus()", r)
        drv.switch_to.active_element.send_keys("x")
    counter = drv.find_element(By.ID, "libScreenCounter").text
    assert counter, "沒有顯示篩選進度"
    btn = drv.find_element(By.CSS_SELECTOR, '[data-lib-batch="excluded"]')
    assert btn.is_enabled(), "勾選後批次排除按鈕仍不能按"
    _click(drv, btn)
    B.wait_for(drv, lambda d: all(dict(_rows(d)).get(e) == "excluded" for e in cands), 15)
    drv.execute_script("Array.from(document.querySelectorAll('[data-rt-notice] button')).find(b => b.textContent.includes('復原')).click()")
    B.wait_for(drv, lambda d: all(dict(_rows(d)).get(e) == "candidate" for e in cands), 15)
    assert not B.js_errors(drv)


def test_literature_processing_can_be_stopped(logged_in, site):
    drv = logged_in
    _open(drv, site, "/literature?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!window.literatureApp"), 20)
    stop = drv.find_element(By.ID, "btnStopProcessing")
    assert not stop.is_displayed(), "沒有在處理時不該顯示停止鈕"
    drv.execute_script("literatureApp.paperStatusMap = {synthetic0: 'processing_A'}; literatureApp.updateStopButton();")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btnStopProcessing").is_displayed(), 5)
    drv.execute_script("clearInterval(literatureApp.refreshInterval)")  # 合成站沒有真的在跑，避免輪詢把按鈕藏掉
    _click(drv, drv.find_element(By.ID, "btnStopProcessing"))
    _dialog(drv)
    _click(drv, drv.find_element(By.CSS_SELECTOR, "[data-rt-dialog=confirm]"))
    B.wait_for(drv, lambda d: "停止" in _notice_text(d), 15)
    assert not B.js_errors(drv)


def test_paq_fresh_generation_previews_before_replacing(logged_in, site):
    drv = logged_in
    _open(drv, site, "/paq/{temp}")
    label_x = B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x"), 20)
    label_x.clear()
    label_x.send_keys("我自己的軸")
    _click(drv, drv.find_element(By.ID, "btn-tax-fresh"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-discard").is_displayed(), 30)
    assert drv.find_element(By.ID, "label-x").get_attribute("value") == "我自己的軸", "還沒按採用就覆蓋了使用者的軸向"
    preview = drv.find_element(By.ID, "taxonomy-preview").text
    assert "退火方法" in preview and "再試一次" in preview
    _click(drv, drv.find_element(By.ID, "btn-tax-preview-discard"))
    assert drv.find_element(By.ID, "label-x").get_attribute("value") == "我自己的軸"
    _click(drv, drv.find_element(By.ID, "btn-tax-fresh"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
    _click(drv, drv.find_element(By.ID, "btn-tax-preview-accept"))
    B.wait_for(drv, lambda d: "退火方法" in d.find_element(By.ID, "label-x").get_attribute("value"), 15)
    drv.execute_script("Array.from(document.querySelectorAll('[data-rt-notice] button')).find(b => b.textContent.includes('復原')).click()")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value") == "我自己的軸", 15)
    assert not B.js_errors(drv)


def test_study_compare_shows_progress_and_stop_keeps_old_table(logged_in, site):
    drv = logged_in
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    # 比較本身要解析好的全文；這裡只把 /api/study/compare 換成「一直不回」，測前端的進度與停止。
    drv.execute_script("""
        const c = document.getElementById('matrixContainer');
        c.style.display = 'block'; c.closest('[hidden]') && c.closest('[hidden]').removeAttribute('hidden');
        c.innerHTML = '<p id="e2e-old-matrix">原本的比較表</p>';
        window.__cancelBodies = [];
        const realFetch = window.fetch;
        window.fetch = (url, opts) => {
            const u = String(url);
            if (u.includes('/api/study/compare')) return new Promise(res => { window.__finishCompare = res; });
            if (u.includes('/api/study/cancel')) {
                window.__cancelBodies.push(opts && opts.body);
                setTimeout(() => window.__finishCompare({json: async () => ({ok: false, cancelled: true})}), 50);
                return Promise.resolve({json: async () => ({ok: true, cancelled: true})});
            }
            return realFetch(url, opts);
        };
        window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0');
    """)
    stop = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[data-rt-progress-cancel]"), 10)
    panel = drv.find_element(By.CSS_SELECTOR, "[data-rt-progress]").text
    assert "2 篇" in panel and "停止比較" in panel, f"進度面板沒有說明在做什麼：{panel!r}"
    _click(drv, stop)
    B.wait_for(drv, lambda d: d.execute_script("return window.__cancelBodies.length") >= 1, 10)
    assert "request_id" in drv.execute_script("return window.__cancelBodies[0]")
    B.wait_for(drv, lambda d: d.find_elements(By.ID, "e2e-old-matrix"), 10)
    assert not drv.find_elements(By.CSS_SELECTOR, "[data-rt-progress]")
    assert "已停止比較" in _notice_text(drv)


def test_submit_page_points_to_the_real_export(logged_in, site):
    drv = logged_in
    _open(drv, site, "/submit?pid={pid}")
    link = drv.find_element(By.ID, "submit-word-export")
    assert "/manuscript" in link.get_attribute("href")
    body = drv.find_element(By.TAG_NAME, "body").text
    assert "Word" in body and "待接線" not in body
    assert not drv.find_elements(By.CSS_SELECTOR, "button:disabled.btn-primary"), "投稿頁仍有按了沒反應的主要按鈕"
