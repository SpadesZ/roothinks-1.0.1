# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_llm_not_bound.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 7，Round 3 審查 d M2）
# 目的: 剛裝好、還沒替功能設定 AI 模型的系統（假 LLM 回和真的 dispatcher 相同的 LLM_NOT_BOUND），
#   PAQ、寫論文的 AI 對話、Study 比較矩陣在畫面上：
#   1. 不出現內部代碼（LLM_NOT_BOUND、"has no LLM binding"、task_ 任務代碼）；
#   2. 不叫使用者「稍後再試／再送一次」（沒設定模型，重試不會成功）；
#   3. 說出下一步：到「模型設定」選模型；系統管理者在提示上有「前往模型設定」可以直接過去。
# 本機 CDN 被擋（非必跑模式）時，依 Socket.IO／Bootstrap 的部分會說明原因並跳過；CI（ROOTHINKS_REQUIRE_E2E=1）一定要跑。
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

import browser as B

RAW = ("LLM_NOT_BOUND", "has no LLM binding", "task_1paqswot", "task_8drafter", "task_6_comparison", "LLM Error")
RETRY = ("稍後再試", "再送一次", "再按一次")


def _clean(text, where):
    bad = [r for r in RAW if r in text]
    assert not bad, f"{where} 顯示了內部代碼 {bad}：{text!r}"
    retry = [r for r in RETRY if r in text]
    assert not retry, f"{where} 叫使用者重試（沒設定模型時重試不會成功）{retry}：{text!r}"
    assert "模型設定" in text, f"{where} 沒有說下一步（到「模型設定」選模型）：{text!r}"


def _notices(drv):
    return drv.execute_script("return Array.from(document.querySelectorAll('[data-rt-notice]')).map(n => n.innerText)")


def _open(drv, site, path):
    drv.get(site["url"] + path)
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1)


def test_paq_generation_without_a_model_explains_and_gives_the_admin_the_setup_link(unbound_site, driver):
    drv = driver
    B.login(drv, unbound_site)   # researcher 是系統管理者
    _open(drv, unbound_site, f"/paq/{unbound_site['temp_pid']}")
    drv.execute_script("document.getElementById('btn-tax-fresh').click()")
    B.wait_for(drv, lambda d: _notices(d), 30)
    text = " ".join(_notices(drv))
    _clean(text, "PAQ「AI 全新生成」失敗提示")
    go = [b for b in drv.find_elements(By.CSS_SELECTOR, "[data-rt-notice] .rt-notice-actions button") if "模型設定" in b.text]
    assert go, f"系統管理者看到的提示沒有「前往模型設定」：{text!r}"
    drv.execute_script("arguments[0].click()", go[0])
    B.wait_for(drv, lambda d: d.current_url.rstrip("/").endswith("/setup"), 15)
    B.assert_no_js_errors(drv, "PAQ 沒綁模型")


def test_manuscript_ai_chat_without_a_model_explains(unbound_site, driver):
    drv = driver
    B.login(drv, unbound_site)
    _open(drv, unbound_site, f"/manuscript/?pid={unbound_site['pid']}")
    gap = B.local_cdn_gap(drv)
    if gap:
        pytest.skip(f"manuscript：{gap}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.wsApp && wsApp.socket && wsApp.socket.connected)"), 30)
    time.sleep(1.5)
    box = drv.find_element(By.ID, "chatInput")
    box.send_keys("請幫我寫引言")
    box.send_keys(Keys.ENTER)
    B.wait_for(drv, lambda d: "AI 這次沒有完成" in d.execute_script("return document.getElementById('chatCanvas').innerText"), 30)
    chat = drv.execute_script("return document.getElementById('chatCanvas').innerText")
    last = chat[chat.rindex("AI 這次沒有完成"):]
    _clean(last, "寫論文 AI 對話的失敗訊息")
    B.assert_no_js_errors(drv, "寫論文沒綁模型")


def test_study_matrix_without_a_model_says_why_each_cell_failed(unbound_site, driver):
    drv = driver
    B.login(drv, unbound_site)
    _open(drv, unbound_site, f"/study?pid={unbound_site['pid']}")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    drv.execute_script("window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0')")
    B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 40)
    reasons = drv.execute_script(
        "return Array.from(document.querySelectorAll('#matrixContainer [data-reason]')).map(n => n.innerText)")
    assert reasons, "矩陣格子沒有寫出失敗原因"
    for r in set(reasons):
        _clean(r, "Study 矩陣格子的失敗原因")
    B.assert_no_js_errors(drv, "Study 沒綁模型")
