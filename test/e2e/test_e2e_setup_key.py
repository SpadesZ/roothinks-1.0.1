# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_setup_key.py
# 建立時間: 2026-12-22；版本: v1.0（Fix 9／審查 r3f M1）
# 目的: 管理者的模型連線設定頁（/setup）重新整理後：
#   1. API key 的輸入框是空的（不放遮罩過的 key，也不放明文），旁邊只寫「已設定（…最後 4 碼）」；
#   2. 換供應商、換模型時，送出的請求不帶遮罩文字（伺服器才不會把存著的 key 換成星號）。
# 假資料：e2e_server 的管理者 researcher；key 是假字串。不按「取得模型」「測試」（那會連 provider），沒有任何對外連線。
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

import browser as B

FAKE_KEY = "sk-e2e-FAKE-key-0123456789abcd"


def _open(drv, site, path):
    drv.get(site["url"] + path)
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)
    gap = B.local_cdn_gap(drv)
    if gap:
        pytest.skip(f"setup：{gap}")


def _api(drv, path, body=None):
    return drv.execute_async_script(
        "var done = arguments[arguments.length - 1];"
        "var opt = arguments[1] ? {method: 'POST', headers: {'Content-Type': 'application/json'},"
        " body: JSON.stringify(arguments[1])} : {method: 'POST'};"
        "fetch(arguments[0], opt).then(function (r) { return r.json(); }).then(done)"
        ".catch(function (e) { done({error: String(e)}); });", path, body)


def test_setup_never_puts_the_key_in_the_input_and_never_sends_the_mask_back(logged_in, site):
    drv = logged_in
    _open(drv, site, "/setup")
    cid = _api(drv, "/api/llm/connection/create")["connection"]["id"]
    assert _api(drv, "/api/llm/connection/update", {"id": cid, "vendor": "openai", "api_key": FAKE_KEY,
                                                     "model_name": "gpt-x", "status": "fetched"})["success"]

    _open(drv, site, "/setup")
    rows = B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#connection-list .conn-row, .conn-row") or None, 20)
    keys = [r.find_element(By.CSS_SELECTOR, ".conn-key").get_attribute("value") for r in rows]
    assert all(k == "" for k in keys), f"設定頁把 API key 放進了輸入框（遮罩或明文）：{keys}"
    row = rows[-1]
    state = row.find_elements(By.CSS_SELECTOR, ".conn-key-state")
    assert state and "abcd" in state[0].text and "已設定" in state[0].text, (
        f"已設定的 key 沒有顯示「已設定（…abcd）」：{state[0].text if state else None!r}")

    drv.execute_script(
        "window.__llmBodies = []; var f = window.fetch;"
        "window.fetch = function (u, o) { if (String(u).indexOf('/api/llm/') >= 0 && o && o.body)"
        " window.__llmBodies.push(String(o.body)); return f.apply(this, arguments); };")
    vendor = row.find_element(By.CSS_SELECTOR, ".conn-vendor")
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", vendor)
    Select(vendor).select_by_value("google")
    drv.execute_script("arguments[0].dispatchEvent(new Event('change'))", vendor)
    bodies = B.wait_for(drv, lambda d: d.execute_script("return window.__llmBodies.length ? window.__llmBodies : null"), 10)
    assert not [b for b in bodies if "***" in b], f"換供應商時把遮罩過的 key 送回伺服器：{bodies}"
    assert not [b for b in bodies if FAKE_KEY in b], "換供應商時送出了明文 key"
    time.sleep(0.5)
    assert row.find_element(By.CSS_SELECTOR, ".conn-key").get_attribute("value") == ""
    issues = B.run_axe(drv, context="main")
    assert not issues, f"設定頁有 axe 嚴重問題：{issues}"
    B.assert_no_js_errors(drv)
