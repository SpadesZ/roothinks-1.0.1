# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_paq_formal_cube.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 5／審查 r3b M1、L2）
# 目的: 「沒有立方體就轉正」不能是死路：
#   - 轉正確認框要提醒還沒有立方體；
#   - 正式研究的立方體區要有「用固定的分類軸生成研究立方體」按鈕（舊版把按鈕藏起來，卻叫人按它），
#     按了用伺服器存的分類軸生成，之後按鈕收起來；投稿檢查清單第 1 項變成已完成；
#   - 正式研究的分類軸不顯示刪除鈕 × 與「新增項目」（審查 r3b L2：重新渲染後又長出來）。
# 獨立成一個檔：site fixture 是 module 範圍，轉正會把待擬研究鎖成唯讀，不能影響其他檔的測試。
# 假模型: e2e_server._fake_cube。沒有真的 LLM 呼叫。
import time

import pytest
from selenium.webdriver.common.by import By

import browser as B


def _open(drv, site, path):
    drv.get(site["url"] + path)
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)
    gap = B.local_cdn_gap(drv)  # 立方體要 Plotly、轉正確認要 Bootstrap：本機 CDN 被擋時跳過（CI 必跑）
    if gap:
        pytest.skip(f"paq：{gap}")


def _click(drv, el):
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def _visible(drv, selector):
    return [e for e in drv.find_elements(By.CSS_SELECTOR, selector) if e.is_displayed()]


def test_promoted_without_cube_can_still_finish_the_topic_step(logged_in, site):
    drv = logged_in
    temp = site["temp_pid"]
    _open(drv, site, f"/paq/{temp}")
    _click(drv, B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-fresh"), 20))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
    _click(drv, drv.find_element(By.ID, "btn-tax-preview-accept"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value").strip() != "", 15)

    # 1) 不生成立方體就按轉正：確認框要提醒。
    _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"))
    confirm = B.wait_for(drv, lambda d: next(iter(_visible(d, "#promoteModal button.btn-danger")), None), 10)
    note = drv.find_elements(By.ID, "promote-no-cube")
    assert note and note[0].is_displayed() and "立方體" in note[0].text, "轉正確認框沒有提醒還沒有研究立方體"
    _click(drv, confirm)
    B.wait_for(drv, lambda d: f"/paq/{temp}-p" in d.current_url, 30)
    B.wait_for(drv, lambda d: d.find_element(By.ID, "paq-next-step"), 20)
    time.sleep(1)

    # 2) 正式研究：分類軸固定（沒有 × 與新增），但立方體區有補生成的按鈕。
    assert not _visible(drv, ".remove-tag-icon"), "正式研究的分類軸還顯示刪除鈕 ×"
    assert not [b for b in _visible(drv, "#panel-tax button") if "新增項目" in b.text], "正式研究的分類軸還顯示「新增項目」"
    cube_text = drv.find_element(By.ID, "cube-container").text
    btn = drv.find_element(By.ID, "btn-run-cube")
    assert btn.is_displayed(), f"正式研究沒有立方體，卻沒有生成按鈕（畫面：{cube_text!r}）"
    assert "固定的分類軸" in btn.text, btn.text
    _click(drv, btn)
    B.wait_for(drv, lambda d: d.execute_script(
        "var c = document.getElementById('cube-container'); return !!(c && c.querySelector('.js-plotly-plot, canvas, svg'))"), 30)
    assert not drv.find_element(By.ID, "btn-run-cube").is_displayed(), "生成後按鈕還在（正式研究的立方體只補生成一次）"
    B.assert_no_js_errors(drv)

    # 3) 投稿檢查清單第 1 項（定題目）完成。
    _open(drv, site, f"/submit?pid={temp}-p")
    item = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[data-check='paq']"), 20)
    B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[data-check='paq']").get_attribute("data-done") == "1", 15)
    assert "已完成" in drv.find_element(By.CSS_SELECTOR, "[data-check='paq']").text, item.text
    B.assert_no_js_errors(drv)
