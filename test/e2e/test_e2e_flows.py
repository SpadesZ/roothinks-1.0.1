# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_flows.py
# 建立時間: 2026-12-11 +08:00；版本: v1.2（Round 3 U1/U5/U6、F1/F5；v1.2 r3a H2／L1／L3：手機寬度比較、表單錯誤在欄位旁、復原提示不蓋按鈕；v1.1 Study 停止走真的後端）
# 目的: 在真的瀏覽器裡走使用者的主要動作（對 e2e_server 的合成站，假 LLM）：
#   確認框可用鍵盤操作並把焦點還回去、文獻篩選可用單鍵＋復原＋批次、文獻解析可按停止、
#   PAQ 全新生成先預覽（採用／捨棄／再試一次＋復原）、Study 比較進行中可停止且保留原表、投稿頁誠實指路。
import re
import time

import pytest

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

import browser as B


def _open(drv, site, path):
    drv.get(site["url"] + path.format(pid=site["pid"], temp=site["temp_pid"]))
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)


def _click(drv, el):
    """先捲到畫面中央再點（WebKitDriver 不會自己捲動到畫面外的元素）。"""
    # behavior instant：Bootstrap 開了平滑捲動，捲動動畫還沒停就點會點到別的元素。
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def _dialog(drv):
    return B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[role=alertdialog]"), 10)


def _notice_covers(drv, selectors):
    """把每個按鈕捲到畫面上方（工具列常在的位置），看提示條有沒有蓋住它。回傳被蓋住的按鈕。"""
    hits = []
    for sel in selectors:
        hit = drv.execute_script("""
            var b = document.querySelector(arguments[0]);
            if (!b || !b.offsetParent) return null;
            b.scrollIntoView({block: 'start', behavior: 'instant'});
            window.scrollBy({top: -90, left: 0, behavior: 'instant'});
            var r = b.getBoundingClientRect();
            var notes = Array.from(document.querySelectorAll('[data-rt-notice]'));
            for (var n of notes) {
                var q = n.getBoundingClientRect();
                if (q.width && r.width && q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top)
                    return (b.innerText || b.getAttribute('title') || arguments[0]).trim();
            }
            return null;""", sel)
        if hit:
            hits.append(hit)
    return hits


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


def _active_desc(drv):
    return drv.execute_script(
        "var a = document.activeElement; if (!a || a === document.body) return 'body';"
        "return (a.id ? '#' + a.id : a.tagName.toLowerCase()) + ' ' + (a.getAttribute('title') || a.textContent || '').trim().slice(0, 30);")


def test_focus_returns_to_the_button_after_a_mouse_opened_dialog_is_cancelled(logged_in, site):
    """Fix 7（r3d L3）：用滑鼠按「刪除文件」或「轉成正式研究」，再用滑鼠按取消，焦點要回到原本的按鈕，不能掉到 body。
    WebKit（Safari）用滑鼠按按鈕時不會把焦點放到按鈕上，所以只記 document.activeElement 不夠。"""
    drv = logged_in
    _open(drv, site, "/literature?pid={pid}")
    trash = B.wait_for(drv, lambda d: next((b for b in d.find_elements(By.CSS_SELECTOR, "#step4Toolbar ~ * button[title='刪除文件'], button[title='刪除文件']")
                                           if b.is_displayed()), None), 30)
    _click(drv, trash)
    _dialog(drv)
    _click(drv, drv.find_element(By.CSS_SELECTOR, "[data-rt-dialog=cancel]"))
    B.wait_for(drv, lambda d: not d.find_elements(By.CSS_SELECTOR, "[role=alertdialog]"), 5)
    time.sleep(0.3)
    assert drv.execute_script("return document.activeElement === arguments[0]", trash), (
        f"取消刪除後焦點沒有回到「刪除文件」：{_active_desc(drv)}")

    _open(drv, site, "/paq/{temp}")
    promote = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"), 20)
    _click(drv, promote)
    cancel = B.wait_for(drv, lambda d: next((b for b in d.find_elements(By.CSS_SELECTOR, "#promoteModal .modal-footer button[data-bs-dismiss=modal]")
                                            if b.is_displayed()), None), 10)
    time.sleep(0.4)  # 等 Bootstrap 的淡入結束，再按取消
    _click(drv, cancel)
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "promoteModal").is_displayed(), 10)
    time.sleep(0.4)
    assert drv.execute_script("return document.activeElement === arguments[0]", promote), (
        f"取消轉正後焦點沒有回到「轉成正式研究」：{_active_desc(drv)}")
    B.assert_no_js_errors(drv)


def test_focus_lands_on_the_step_4_title_after_a_paper_is_deleted(driver):
    """Fix 7（r3d L3）：確認刪除後，那一列和它的刪除鈕都不見了，焦點不能掉到 body。
    用自己的全新合成站（會真的刪掉一份文件，不影響同模組其他測試）。"""
    info, proc = B.start_server()
    try:
        B.login(driver, info)
        driver.get(info["url"] + f"/literature?pid={info['pid']}")
        trash = B.wait_for(driver, lambda d: next((b for b in d.find_elements(By.CSS_SELECTOR, "button[title='刪除文件']")
                                                  if b.is_displayed()), None), 30)
        before = len(driver.find_elements(By.CSS_SELECTOR, "button[title='刪除文件']"))
        _click(driver, trash)
        _dialog(driver)
        _click(driver, driver.find_element(By.CSS_SELECTOR, "[data-rt-dialog=confirm]"))
        B.wait_for(driver, lambda d: len(d.find_elements(By.CSS_SELECTOR, "button[title='刪除文件']")) < before, 20)
        time.sleep(0.5)
        assert driver.execute_script(
            "var a = document.activeElement; return !!(a && a.closest && a.closest('#step4-parse') && a.matches('h2'))"), (
            f"刪除文件後焦點沒有放回步驟 4：{_active_desc(driver)}")
        B.assert_no_js_errors(driver)
    finally:
        B.stop_server(proc)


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
    covered = _notice_covers(drv, ['button[title="匯出 CSL JSON"]', '[data-lib-batch="included"]', '[data-lib-batch="excluded"]'])
    assert not covered, f"復原提示蓋住了文獻庫的按鈕（r3a L3）：{covered}"
    row = drv.find_element(By.CSS_SELECTOR, f'tr.lib-row[data-entry="{first}"]')
    drv.execute_script("arguments[0].focus()", row)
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
    B.assert_no_js_errors(drv)


def test_literature_processing_can_be_stopped(logged_in, site):
    drv = logged_in
    _open(drv, site, "/literature?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!window.literatureApp"), 20)
    stop = drv.find_element(By.ID, "btnStopProcessing")
    assert not stop.is_displayed(), "沒有在處理時不該顯示停止鈕"
    drv.execute_script("literatureApp.paperStatusMap = {synthetic0: 'processing_A'}; literatureApp.updateStopButton();")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btnStopProcessing").is_displayed(), 5)
    drv.execute_script("clearInterval(literatureApp.refreshInterval)")  # 合成站沒有真的在跑，避免輪詢把按鈕藏掉
    # WCAG 2.4.11：用鍵盤把焦點移到「停止處理」時，右下角固定的「AI 找文獻」鈕不可以蓋住它。
    covered = drv.execute_script("""
        window.scrollTo({top: 0, behavior: 'instant'});
        const b = document.getElementById('btnStopProcessing');
        // 瀏覽器用鍵盤移動焦點時，以 nearest 對齊把元素捲進畫面（尊重 scroll-padding）；這裡照做一次。
        b.focus({preventScroll: true});
        b.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
        const r = b.getBoundingClientRect();
        const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return (hit === b || b.contains(hit)) ? null : (hit ? hit.outerHTML.slice(0, 120) : 'outside viewport');
    """)
    assert covered is None, f"鍵盤焦點移到「停止處理」時被蓋住：{covered}"
    _click(drv, drv.find_element(By.ID, "btnStopProcessing"))
    _dialog(drv)
    _click(drv, drv.find_element(By.CSS_SELECTOR, "[data-rt-dialog=confirm]"))
    B.wait_for(drv, lambda d: "停止" in _notice_text(d), 15)
    B.assert_no_js_errors(drv)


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
    B.assert_no_js_errors(drv)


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
    B.assert_no_js_errors(drv)


def _fake_llm_log(drv, site):
    return drv.execute_async_script(
        "var done = arguments[arguments.length-1];"
        "fetch(arguments[0]).then(r => r.json()).then(done).catch(e => done(String(e)));",
        site["url"] + "/__e2e/fake_llm_log")


def test_study_compare_stop_reaches_the_real_backend(slow_site, driver):
    """不攔 fetch：真的 /api/study/compare 在假 LLM 裡等 8 秒；按「停止比較」後，伺服器把進行中的模型呼叫取消，
    畫面回到原本的比較表並說明已停止，沒有存下半份結果。"""
    drv = driver
    B.login(drv, slow_site)
    _open(drv, slow_site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    drv.execute_script("""
        const c = document.getElementById('matrixContainer');
        c.style.display = 'block'; c.closest('[hidden]') && c.closest('[hidden]').removeAttribute('hidden');
        c.innerHTML = '<p id="e2e-old-matrix">原本的比較表</p>';
        window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0');
    """)
    stop = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[data-rt-progress-cancel]"), 10)
    B.wait_for(drv, lambda d: any(e.get("result") == "running" for e in _fake_llm_log(d, slow_site)), 15)
    _click(drv, stop)
    B.wait_for(drv, lambda d: d.find_elements(By.ID, "e2e-old-matrix"), 20)
    assert "已停止比較" in _notice_text(drv)
    log = _fake_llm_log(drv, slow_site)
    assert log and all(e["had_cancel_event"] for e in log), f"比較的模型呼叫沒有帶 cancel_event：{log}"
    assert any(e["result"] == "cancelled" for e in log), f"按了停止，後端的模型呼叫沒有被取消：{log}"
    assert not any(e["result"] == "running" for e in _fake_llm_log(drv, slow_site))
    B.assert_no_js_errors(drv)


def test_study_compare_from_the_sidebar_on_the_real_backend(logged_in, site):
    """真的點：側欄「文獻選取」→ 勾兩篇已解析的合成文獻 → 生成比較矩陣。後端真的跑（假模型、0 秒），
    矩陣顯示兩篇、每格有 [n] 來源編號、系統檢查說明引文都在原文中找到。"""
    drv = logged_in
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    gap = B.local_cdn_gap(drv)
    if gap:  # 側欄分頁靠 Bootstrap JS；CI 一定會跑到下面
        import pytest
        pytest.skip(gap)
    _click(drv, drv.find_element(By.CSS_SELECTOR, "button[title='文獻選取']"))
    boxes = B.wait_for(drv, lambda d: [c for c in d.find_elements(By.CSS_SELECTOR, ".paper-checkbox") if c.is_displayed()], 15)
    assert len(boxes) >= 2, "文獻選取沒有列出已解析的兩篇合成文獻"
    for cb in boxes[:2]:
        if not cb.is_selected():
            _click(drv, cb)
    _click(drv, drv.find_element(By.XPATH, "//button[contains(., '生成比較矩陣')]"))
    B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 30)
    text = drv.find_element(By.ID, "matrixContainer").text
    assert "2 篇論文" in text and "原文中找到的引文" in text, text[:400]
    assert "[1]" in text, "矩陣格子沒有 [n] 來源編號"
    assert not drv.find_elements(By.CSS_SELECTOR, "[data-rt-progress]"), "完成後進度面板沒有關掉"
    B.assert_no_js_errors(drv)


def test_study_compare_at_phone_width(site):
    """審查 r3a H2：390 px 寬時打開「文獻選取」，勾選方塊與「生成比較矩陣」都點得到，比較真的跑完。
    舊版側欄約 540 px 寬、放在 overflow:hidden 的容器裡，勾選方塊在 x=515 以外，手機上無法開始比較。"""
    drv = B.make_driver(390, 844)
    try:
        B.login(drv, site)
        _open(drv, site, "/study?pid={pid}")
        B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
        gap = B.local_cdn_gap(drv)
        if gap:
            import pytest
            pytest.skip(gap)
        width = B.emulate_width(drv, 390)
        drv.find_element(By.CSS_SELECTOR, "button[title='文獻選取']").click()
        B.wait_for(drv, lambda d: len(d.find_elements(By.CSS_SELECTOR, ".paper-checkbox")) >= 2, 15)
        time.sleep(0.8)  # 側欄展開的動畫
        problems = B.key_controls_problems(drv, [".paper-checkbox", "#tab-papers button.btn-success"], width)
        assert not problems, f"手機寬度 {width} 時文獻選取點不到：{problems}"
        for cb in [c for c in drv.find_elements(By.CSS_SELECTOR, ".paper-checkbox") if c.is_displayed()][:2]:
            if not cb.is_selected():
                cb.click()
        drv.find_element(By.CSS_SELECTOR, "#tab-papers button.btn-success").click()
        B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 30)
        assert drv.execute_script("return document.getElementById('sidebar-pane').classList.contains('collapsed')"), \
            "開始比較後側欄沒有收起來，手機上看不到進度與結果"
        problems = B.key_controls_problems(drv, ["#matrixContainer"], width)
        assert not problems, f"比較結果在手機寬度看不到：{problems}"
        B.assert_no_js_errors(drv)
    finally:
        drv.quit()


def test_study_compare_render_failure_is_not_called_a_network_error(logged_in, site):
    """結果已從伺服器回來、只是畫面顯示失敗時，不可以告訴使用者「連不上伺服器」（舊版兩種失敗同一句話）。"""
    drv = logged_in
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    drv.execute_script("""
        window.studyMatrixView.render = () => { throw new Error('e2e: forced render failure'); };
        window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0');
    """)
    B.wait_for(drv, lambda d: _notice_text(d), 30)
    text = _notice_text(drv)
    assert "連不上伺服器" not in text, f"結果已回來卻說連不上伺服器：{text!r}"
    assert "顯示" in text and "比較紀錄" in text, f"沒有說明結果已保存、去哪裡打開：{text!r}"
    assert any("render failed" in e for e in B.js_errors(drv)), "顯示失敗沒有記到 console，開發者查不到原因"


def test_study_toast_close_button_has_a_name(logged_in, site):
    """Study 的提示（toast）關閉鈕要有可讀的名稱（axe button-name；螢幕閱讀器只會念「按鈕」）。"""
    drv = logged_in
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return !!window.studyCore"), 30)
    drv.execute_script("try { window.studyCore.showToast('e2e 提示', 'info'); } catch (e) { /* 本機沒有 Bootstrap 時 Toast 不存在 */ }")
    names = drv.execute_script(
        "return Array.from(document.querySelectorAll('.toast .btn-close')).map(b => b.getAttribute('aria-label') || '')")
    assert names and all(n.strip() for n in names), f"提示的關閉鈕沒有名稱：{names}"


def test_submit_page_points_to_the_real_export(logged_in, site):
    drv = logged_in
    _open(drv, site, "/submit?pid={pid}")
    link = drv.find_element(By.ID, "submit-word-export")
    assert "/manuscript" in link.get_attribute("href")
    body = drv.find_element(By.TAG_NAME, "body").text
    assert "Word" in body and "待接線" not in body
    assert not drv.find_elements(By.CSS_SELECTOR, "button:disabled.btn-primary"), "投稿頁仍有按了沒反應的主要按鈕"
    B.assert_no_js_errors(drv)


def test_create_form_error_is_next_to_the_field_and_focused(logged_in, site):
    """Round 3 review a L1：開啟時焦點在專案名稱；沒填名稱就建立 → 錯誤在欄位旁、焦點回到欄位、aria-invalid。"""
    drv = logged_in
    _open(drv, site, "/")
    gap = B.local_cdn_gap(drv)  # 對話框靠 Bootstrap JS 開關、移焦點
    if gap:
        pytest.skip(gap)
    _click(drv, drv.find_element(By.ID, "btn-create-project"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "c_name").is_displayed(), 10)
    time.sleep(0.5)
    assert drv.execute_script("return document.activeElement && document.activeElement.id") == "c_name", \
        f"開啟表單時焦點不在專案名稱：{drv.execute_script('return document.activeElement && (document.activeElement.id || document.activeElement.className)')}"
    labels = drv.execute_script(
        "return Array.from(document.querySelectorAll('#createModal label')).map(l => l.innerText.trim())")
    mixed = [t for t in labels if re.search(r"\([A-Za-z][^)]*\)", t)]
    assert not mixed, f"建立表單的欄位名稱仍是中英並列（r3a M3／L1）：{mixed}"
    hints = drv.execute_script(
        "var m = document.getElementById('createModal');"
        "return Array.from(m.querySelectorAll('[placeholder]')).map(e => e.placeholder)"
        ".concat(Array.from(m.querySelectorAll('button')).map(b => b.innerText.trim()))")
    english = [t for t in hints if re.search(r"e\.g\.|Use comma|Add Person", t)]
    assert not english, f"建立表單的提示字或按鈕仍是英文（r3a M3）：{english}"
    _click(drv, drv.find_element(By.ID, "btn-submit-project"))
    time.sleep(0.5)
    state = drv.execute_script("""
        var f = document.getElementById('c_name');
        var fb = document.getElementById('c_name-error');
        return {focus: document.activeElement === f, invalid: f.getAttribute('aria-invalid'),
                text: fb ? fb.innerText : '', described: f.getAttribute('aria-describedby')};""")
    assert state["text"] and "專案名稱" in state["text"], f"錯誤訊息沒有出現在名稱欄位旁：{state}"
    assert state["invalid"] == "true", f"名稱欄位沒有標 aria-invalid：{state}"
    assert state["focus"], "按建立後焦點沒有移到要修正的欄位"
    assert state["described"] == "c_name-error", f"欄位沒有用 aria-describedby 指向錯誤訊息：{state}"
    B.assert_no_js_errors(drv)


def test_enter_in_the_project_name_creates_the_project(logged_in, site):
    """Fix 6（r3c L2）：在名稱欄打完按 Enter 就建立（和按「儲存專案」一樣），只用鍵盤的人不必再 Tab 到按鈕。"""
    from selenium.webdriver.common.keys import Keys

    drv = logged_in
    _open(drv, site, "/")
    gap = B.local_cdn_gap(drv)
    if gap:
        pytest.skip(gap)
    _click(drv, drv.find_element(By.ID, "btn-create-project"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "c_name").is_displayed(), 10)
    time.sleep(0.5)
    name = drv.find_element(By.ID, "c_name")
    name.send_keys("Fix6 只用鍵盤建立的研究")
    name.send_keys(Keys.ENTER)
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "createModal").is_displayed(), 15)
    B.wait_for(drv, lambda d: "Fix6 只用鍵盤建立的研究" in d.find_element(By.TAG_NAME, "body").text, 15)
    B.assert_no_js_errors(drv)
