# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_paq_manual_save.py
# 建立時間: 2026-12-22；版本: v1.0（Fix 9／審查 r3f H1）
# 目的: 自己手寫三個分類軸（不用 AI）也要能存、看得到存了沒、離開前會被提醒：
#   1. 打字後畫面顯示「未儲存」，離開頁面（beforeunload）會被擋下來問；
#   2. 有一顆白話的「儲存分類軸」，按了只存檔（不呼叫任何模型、不自動生成立方體），並說「已儲存」；
#   3. 存好後離開不再提醒，重新整理內容還在，轉正確認框不再列缺項；
#   4. 轉正確認框說「有還沒儲存的修改」時，「回去補分類軸」把焦點放在「儲存分類軸」，Ctrl+S 也能存。
# 本檔不真的轉正。假模型：e2e_server（呼叫紀錄在 /__e2e/fake_llm_log）。沒有真的 LLM 呼叫。
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

import browser as B


def _open(drv, site, path):
    drv.get(site["url"] + path)
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)
    gap = B.local_cdn_gap(drv)  # 新增標籤的對話框與轉正確認框要 Bootstrap：本機 CDN 被擋時跳過（CI 必跑）
    if gap:
        pytest.skip(f"paq：{gap}")


def _click(drv, el):
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def _type(drv, el_id, text):
    el = drv.find_element(By.ID, el_id)
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    el.clear()
    el.send_keys(text)


def _leave_is_guarded(drv):
    """送一個可取消的 beforeunload：頁面的守衛呼叫 preventDefault，瀏覽器就會問「要離開嗎」。"""
    return drv.execute_script(
        "var e = new Event('beforeunload', {cancelable: true}); window.dispatchEvent(e); return e.defaultPrevented;")


def _fake_llm_calls(drv, site):
    return drv.execute_async_script(
        "var done = arguments[arguments.length - 1];"
        "fetch('/__e2e/fake_llm_log').then(function (r) { return r.json(); }).then(done).catch(function () { done(null); });")


def _stored_taxonomy(drv, pid):
    return drv.execute_async_script(
        "var done = arguments[arguments.length - 1];"
        f"fetch('/api/paq/status/{pid}').then(function (r) {{ return r.json(); }})"
        ".then(function (b) { var s = b.survey || {}; done({labels: s.axis_labels || {}, tags: s.axis_tags || {}}); })"
        ".catch(function () { done(null); });")


def _add_tag(drv, axis, text):
    btn = next(b for b in drv.find_elements(By.CSS_SELECTOR, f"#list-{axis} button") if "新增項目" in b.text)
    _click(drv, btn)
    box = B.wait_for(drv, lambda d: next((i for i in d.find_elements(By.CSS_SELECTOR, ".rt-dialog input")
                                           if i.is_displayed()), None), 10)
    box.send_keys(text)
    box.send_keys(Keys.ENTER)
    B.wait_for(drv, lambda d: text in d.find_element(By.ID, f"list-{axis}").text, 10)


def _status_text(drv):
    els = drv.find_elements(By.ID, "tax-save-status")
    return els[0].text.strip() if els and els[0].is_displayed() else ""


def _open_promote(drv):
    drv.execute_script(
        "window.__promoteShown = false;"
        "document.getElementById('promoteModal').addEventListener('shown.bs.modal',"
        " function () { window.__promoteShown = true; }, {once: true});")
    _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"))
    B.wait_for(drv, lambda d: d.execute_script("return window.__promoteShown === true"), 10)


def _missing_texts(drv):
    box = drv.find_element(By.ID, "promote-missing")
    if not box.is_displayed():
        return []
    return [li.text.strip() for li in box.find_elements(By.CSS_SELECTOR, "li")]


def _close_promote(drv):
    _click(drv, drv.find_element(By.CSS_SELECTOR, "#promoteModal .modal-footer button[data-bs-dismiss=modal]"))
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "promoteModal").is_displayed(), 10)


def test_typed_axes_have_a_plain_save_an_unsaved_state_and_a_leave_guard(logged_in, site):
    drv = logged_in
    temp = site["temp_pid"]
    _open(drv, site, f"/paq/{temp}")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x"), 20)
    assert not _leave_is_guarded(drv), "什麼都還沒改就擋住離開"

    # 1) 打字：畫面說「未儲存」，離開會被擋下來問。
    _type(drv, "label-x", "實驗方法")
    _type(drv, "label-y", "材料種類")
    _type(drv, "label-z", "量測指標")
    assert _leave_is_guarded(drv), "手寫了分類軸還沒存，離開頁面卻沒有任何提醒（內容會不見）"
    assert "未儲存" in _status_text(drv), f"手寫了分類軸還沒存，畫面沒有說「未儲存」：{_status_text(drv)!r}"
    header = drv.find_element(By.CSS_SELECTOR, "#panel-tax .panel-header h2").text
    assert "未儲存" in header, f"分類軸區塊的標題沒有顯示「未儲存」：{header!r}"

    for axis, tag in (("x", "溶液法"), ("y", "鈣鈦礦"), ("z", "轉換效率")):
        _add_tag(drv, axis, tag)

    # 2) 白話的「儲存分類軸」：只存檔、不呼叫模型、不自動生成立方體，並說已儲存。
    save = [b for b in drv.find_elements(By.ID, "btn-tax-save") if b.is_displayed()]
    assert save, "手寫分類軸找不到「儲存分類軸」按鈕（只有標成 AI 動作的按鈕）"
    assert "儲存分類軸" in save[0].text, f"儲存按鈕的文字不是白話的「儲存分類軸」：{save[0].text!r}"
    before = len(_fake_llm_calls(drv, site) or [])
    _click(drv, save[0])
    B.wait_for(drv, lambda d: "已儲存" in _status_text(d), 10)
    time.sleep(1.5)  # 舊版存檔後會接著跑立方體：多等一下，確定沒有任何模型呼叫
    calls = (_fake_llm_calls(drv, site) or [])[before:]
    assert calls == [], f"按「儲存分類軸」卻呼叫了模型：{[c.get('task_id') for c in calls]}"
    stored = _stored_taxonomy(drv, temp)
    assert stored["labels"] == {"x": "實驗方法", "y": "材料種類", "z": "量測指標"}, f"伺服器存的軸名不對：{stored}"
    assert stored["tags"] == {"x": ["溶液法"], "y": ["鈣鈦礦"], "z": ["轉換效率"]}, f"伺服器存的標籤不對：{stored}"
    assert "未儲存" not in drv.find_element(By.CSS_SELECTOR, "#panel-tax .panel-header h2").text
    assert not _leave_is_guarded(drv), "已經存好了，離開時還在提醒"
    issues = B.run_axe(drv, context="#panel-tax")
    assert not issues, f"分類軸區塊有 axe 嚴重問題：{issues}"

    # 3) 重新整理：內容還在；轉正確認框不列缺項。
    _open(drv, site, f"/paq/{temp}")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value") == "實驗方法", 15)
    assert not _leave_is_guarded(drv), "剛載入、沒有修改，卻擋住離開"
    _open_promote(drv)
    assert _missing_texts(drv) == [], f"手寫並存好的分類軸，轉正確認框還列出缺項：{_missing_texts(drv)}"
    _close_promote(drv)
    B.assert_no_js_errors(drv)


def test_promote_dialog_unsaved_line_leads_to_the_save_button_and_ctrl_s_saves(logged_in, site):
    drv = logged_in
    temp = site["temp_pid"]
    _open(drv, site, f"/paq/{temp}")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x"), 20)
    # 先存一份完整的分類軸（不依賴上一個測試），再重新載入。
    ok = drv.execute_async_script(
        "var done = arguments[arguments.length - 1];"
        "fetch('/api/paq/save_taxonomy', {method: 'POST', headers: {'Content-Type': 'application/json'},"
        f" body: JSON.stringify({{pid: '{temp}', labels: {{x: '實驗方法', y: '材料種類', z: '量測指標'}},"
        " tags: {x: ['溶液法'], y: ['鈣鈦礦'], z: ['轉換效率']}})})"
        ".then(function (r) { done(r.ok); }).catch(function () { done(false); });")
    assert ok, "測試前置：存分類軸失敗"
    _open(drv, site, f"/paq/{temp}")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value") == "實驗方法", 15)
    _type(drv, "label-x", "實驗方法（修改）")

    _open_promote(drv)
    texts = _missing_texts(drv)
    assert any("還沒儲存" in t and "儲存分類軸" in t for t in texts), (
        f"確認框說有沒存的修改，卻沒有說怎麼存：{texts}")
    _click(drv, drv.find_element(By.ID, "btn-promote-back"))
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "promoteModal").is_displayed(), 10)
    focused = B.wait_for(drv, lambda d: d.execute_script("return document.activeElement && document.activeElement.id"), 5)
    assert focused == "btn-tax-save", f"「回去補分類軸」把焦點放在 {focused!r}，不是「儲存分類軸」"

    # Ctrl+S 存檔（不打開瀏覽器的「另存網頁」）。
    _click(drv, drv.find_element(By.ID, "label-y"))
    drv.find_element(By.ID, "label-y").send_keys(Keys.CONTROL, "s")
    B.wait_for(drv, lambda d: "已儲存" in _status_text(d), 10)
    assert _stored_taxonomy(drv, temp)["labels"].get("x") == "實驗方法（修改）"
    assert not _leave_is_guarded(drv)
    B.assert_no_js_errors(drv)


def test_ai_refine_button_really_asks_the_model_and_previews_before_saving(logged_in, site):
    """「AI 依我的修改優化」是真的 AI 補強：送出你寫的內容、先預覽，按「採用」前不改伺服器上存的分類軸。"""
    drv = logged_in
    temp = site["temp_pid"]
    _open(drv, site, f"/paq/{temp}")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value") != "", 15)
    stored_before = _stored_taxonomy(drv, temp)
    before = len(_fake_llm_calls(drv, site) or [])
    _click(drv, drv.find_element(By.ID, "btn-tax-refine"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
    calls = [c.get("task_id") for c in (_fake_llm_calls(drv, site) or [])[before:]]
    assert calls == ["task_1paqswot"], f"「AI 依我的修改優化」呼叫的不是分類模型：{calls}"
    assert "補強" in drv.find_element(By.ID, "taxonomy-preview").text
    assert _stored_taxonomy(drv, temp) == stored_before, "還沒按「採用」就改了伺服器上的分類軸"
    _click(drv, drv.find_element(By.ID, "btn-tax-preview-discard"))
    assert _stored_taxonomy(drv, temp) == stored_before
    B.assert_no_js_errors(drv)
