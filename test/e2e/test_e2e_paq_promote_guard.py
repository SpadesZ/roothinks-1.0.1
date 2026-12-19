# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_paq_promote_guard.py
# 建立時間: 2026-12-19；版本: v1.1（Fix 8／審查 r3e M1；v1.1 等確認框淡入結束再操作，修 Chrome 上的偶發失敗）
# 目的: 空的研究構想不能「定案並轉成正式研究」（轉正會固定分類軸、不能復原）：
#   1. 確認框列出缺什麼（三個軸的名稱與標籤），「定案」鈕鎖住，有「回去補分類軸」，按了焦點回到第一個缺的欄位；
#   2. 瀏覽器上看起來完整、但伺服器存的不完整時，後端擋下，缺的項目留在確認框裡（不是一閃而過的提示），沒有轉正；
#   3. 存好完整的分類軸後，確認框不列缺項、「定案」鈕可以按。
# 本檔不真的轉正（site 是 module 範圍，轉正會把待擬研究鎖成唯讀）。假模型：e2e_server。沒有真的 LLM 呼叫。
import time

import pytest
from selenium.webdriver.common.by import By

import browser as B


def _open(drv, site, path):
    drv.get(site["url"] + path)
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)
    gap = B.local_cdn_gap(drv)  # 確認框要 Bootstrap：本機 CDN 被擋時跳過（CI 必跑）
    if gap:
        pytest.skip(f"paq：{gap}")


def _click(drv, el):
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def _open_promote(drv):
    # Bootstrap 不理會淡入動畫還沒結束時的關閉（hide 在 _isTransitioning 時直接 return）：
    # 等 shown.bs.modal（動畫結束）再操作，否則在 Chrome 上偶爾「按了取消卻沒關」（CI run 50499709087）。
    drv.execute_script(
        "window.__promoteShown = false;"
        "document.getElementById('promoteModal').addEventListener('shown.bs.modal',"
        " function () { window.__promoteShown = true; }, {once: true});")
    _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"))
    B.wait_for(drv, lambda d: d.execute_script("return window.__promoteShown === true"), 10)
    return drv.find_element(By.CSS_SELECTOR, "#promoteModal .modal-footer button.btn-danger")


def _missing_texts(drv):
    boxes = drv.find_elements(By.ID, "promote-missing")
    box = boxes[0] if boxes else None
    if box is None or not box.is_displayed():
        return []
    return [li.text.strip() for li in box.find_elements(By.CSS_SELECTOR, "li")]


def _close_modal(drv):
    _click(drv, drv.find_element(By.CSS_SELECTOR, "#promoteModal .modal-footer button[data-bs-dismiss=modal]"))
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "promoteModal").is_displayed(), 10)


def test_empty_idea_promote_dialog_lists_what_is_missing_and_blocks(logged_in, site):
    drv = logged_in
    temp = site["temp_pid"]
    _open(drv, site, f"/paq/{temp}")
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x"), 20)

    # 1) 什麼都沒填就按轉正：列出 6 個缺項、定案鈕鎖住、可以回去補。
    confirm = _open_promote(drv)
    texts = _missing_texts(drv)
    assert "X 軸還沒有名稱" in texts and "Z 軸還沒有任何分類標籤" in texts and len(texts) == 6, (
        f"空的研究構想按轉正，確認框沒有列出缺什麼：{texts}")
    assert not confirm.is_enabled(), "分類軸是空的，「定案並轉成正式研究」卻可以按"
    back = drv.find_element(By.ID, "btn-promote-back")
    assert back.is_displayed() and "回去補" in back.text
    issues = B.run_axe(drv, context="#promoteModal")
    assert not issues, f"轉正確認框（缺項狀態）有 axe 嚴重問題：{issues}"
    _click(drv, back)
    B.wait_for(drv, lambda d: not d.find_element(By.ID, "promoteModal").is_displayed(), 10)
    B.wait_for(drv, lambda d: d.execute_script("return document.activeElement && document.activeElement.id") == "label-x", 5)
    assert drv.execute_script(f"return document.location.pathname") == f"/paq/{temp}", "被擋下時不該離開頁面"

    # 2) 瀏覽器上的分類軸看起來完整但沒有存：後端擋下，缺項留在確認框，沒有轉正。
    drv.execute_script(
        "localTaxonomy.axis_labels = {x: '方法', y: '對象', z: '結果'};"
        "localTaxonomy.axis_tags = {x: ['a'], y: ['b'], z: ['c']};"
        "['x','y','z'].forEach(function (a) { document.getElementById('label-' + a).value = localTaxonomy.axis_labels[a]; });"
        "taxonomyDirty = false;")
    confirm = _open_promote(drv)
    assert _missing_texts(drv) == [] and confirm.is_enabled(), "完整的分類軸還被擋在前端"
    _click(drv, confirm)
    B.wait_for(drv, lambda d: len(_missing_texts(d)) == 6, 10)
    assert f"/paq/{temp}-p" not in drv.current_url, "伺服器存的分類軸是空的，卻轉成正式研究了"
    assert drv.find_element(By.ID, "promoteModal").is_displayed(), "被後端擋下後確認框不見了，使用者看不到原因"
    assert not drv.find_element(By.CSS_SELECTOR, "#promoteModal .modal-footer button.btn-danger").is_enabled()
    _close_modal(drv)
    status = drv.execute_async_script(
        "var done = arguments[arguments.length - 1];"
        f"fetch('/api/paq/status/{temp}').then(function (r) {{ return r.json(); }}).then(function (b) {{ done(b.status || ''); }})"
        ".catch(function () { done('error'); });")
    assert status == "temp", f"被擋下的轉正把待擬研究變成 {status!r}"

    # 3) 存好完整的分類軸（AI 全新生成 → 採用）：不列缺項、定案鈕可以按（本測試不真的轉正）。
    _open(drv, site, f"/paq/{temp}")
    _click(drv, B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-fresh"), 20))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
    _click(drv, drv.find_element(By.ID, "btn-tax-preview-accept"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value").strip() != "", 15)
    confirm = _open_promote(drv)
    assert _missing_texts(drv) == [], f"已存好完整分類軸，確認框還列出缺項：{_missing_texts(drv)}"
    assert confirm.is_enabled() and not drv.find_element(By.ID, "btn-promote-back").is_displayed()
    _close_modal(drv)
    B.assert_no_js_errors(drv)
