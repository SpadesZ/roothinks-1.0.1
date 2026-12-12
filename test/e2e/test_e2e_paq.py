# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_paq.py
# 建立時間: 2026-12-12 +08:00；版本: v1.1（Round 3 review a M4；v1.1 本機 CDN 被擋時說明並跳過，CI 必跑）
# 目的: 在真的瀏覽器裡走「定題目」的後半段：生成研究立方體（成功與模型格式錯誤）與「定案並轉成正式研究」。
#   - 模型回了不能用的格式時，畫面要說「格式不對」，不能說「可能是逾時」、不能顯示 HTTP 代碼、不能有 console.error。
#   - 轉正後要直接開啟新的正式研究，並給「下一步：找文獻」；回到舊的唯讀快照時要有「開啟正式研究」。
# 獨立成一個檔：site fixture 是 module 範圍，轉正會把待擬研究鎖成唯讀，不能影響其他檔的測試。
# 假模型: e2e_server._fake_cube（軸名稱含 "bad-format" 時回壞格式）。沒有真的 LLM 呼叫。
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


def _accept_fresh_taxonomy(drv):
    _click(drv, B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-fresh"), 20))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
    _click(drv, drv.find_element(By.ID, "btn-tax-preview-accept"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value").strip() != "", 15)


def _cube_error(drv):
    # 也讀立方體區裡的紅字：舊版把錯誤寫在那裡（測試在舊版上要能說清楚哪裡不對，而不是逾時）。
    return drv.execute_script(
        "var e = document.getElementById('cube-error');"
        "if (e && !e.classList.contains('d-none') && e.innerText.trim()) return e.innerText;"
        "var c = document.querySelector('#cube-container .text-danger'); return c ? c.innerText : ''")


def test_cube_generation_and_model_format_error_message(logged_in, site):
    drv = logged_in
    _open(drv, site, f"/paq/{site['temp_pid']}")
    _accept_fresh_taxonomy(drv)

    # 1) 模型回不能用的格式 → 白話原因，沒有 HTTP 代碼、沒有「逾時」的猜測。
    label_x = drv.find_element(By.ID, "label-x")
    good_label = label_x.get_attribute("value")
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", label_x)
    label_x.clear()
    label_x.send_keys("bad-format 測試軸")
    _click(drv, drv.find_element(By.ID, "btn-run-cube"))
    msg = B.wait_for(drv, lambda d: _cube_error(d) or None, 30)
    assert "格式" in msg, f"模型格式錯誤時沒有說是格式問題：{msg!r}"
    for bad in ("HTTP", "逾時", "System Error", "AI Error", "JSON"):
        assert bad not in msg, f"立方體錯誤訊息含有 {bad!r}：{msg!r}"
    B.assert_no_js_errors(drv)

    # 2) 改回正常軸名稱 → 立方體畫出來，錯誤訊息消失。
    label_x = drv.find_element(By.ID, "label-x")
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", label_x)
    label_x.clear()
    label_x.send_keys(good_label or "退火方法")
    _click(drv, drv.find_element(By.ID, "btn-run-cube"))
    B.wait_for(drv, lambda d: d.execute_script(
        "var c = document.getElementById('cube-container'); return !!(c && c.querySelector('.js-plotly-plot, canvas, svg'))"), 30)
    assert _cube_error(drv) == "", f"成功後錯誤訊息還在：{_cube_error(drv)!r}"
    B.assert_no_js_errors(drv)


def test_promote_opens_the_formal_project_with_next_step(logged_in, site):
    drv = logged_in
    temp = site["temp_pid"]
    _open(drv, site, f"/paq/{temp}")
    # 真實順序：採用 AI 的分類軸 → 馬上按「轉成正式研究」。採用後的提示條不可以蓋住右上角的轉正按鈕（r3a L3）。
    _accept_fresh_taxonomy(drv)
    _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"))
    confirm = B.wait_for(drv, lambda d: next((b for b in d.find_elements(By.CSS_SELECTOR, "#promoteModal button.btn-danger")
                                              if b.is_displayed()), None), 10)
    _click(drv, confirm)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and f"/paq/{temp}-p" not in drv.current_url:
        time.sleep(0.5)
    assert f"/paq/{temp}-p" in drv.current_url, f"轉正後沒有開啟新的正式研究，還停在：{drv.current_url}"
    nxt = B.wait_for(drv, lambda d: d.find_element(By.ID, "paq-next-step"), 20)
    assert "找文獻" in nxt.text, f"轉正後沒有說下一步：{nxt.text!r}"
    href = nxt.find_element(By.TAG_NAME, "a").get_attribute("href")
    assert f"/literature?pid={temp}-p" in href, f"下一步連結不是新正式研究的找文獻：{href}"
    B.assert_no_js_errors(drv)

    # 回到舊的唯讀快照：要能一鍵回到正式研究，不是死路。
    _open(drv, site, f"/paq/{temp}")
    link = B.wait_for(drv, lambda d: next((a for a in d.find_elements(By.CSS_SELECTOR, "a")
                                           if "開啟正式研究" in a.text), None), 20)
    assert link.get_attribute("href").endswith(f"/paq/{temp}-p"), link.get_attribute("href")
    B.assert_no_js_errors(drv)
