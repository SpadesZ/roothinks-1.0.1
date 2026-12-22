# Roothinks source maintenance contract
# 檔案路徑: test/e2e/take_screenshots.py
# 建立時間: 2026-12-12 +08:00；版本: v1.3（Fix 9 r3f H1：手寫分類軸「未儲存／已儲存」兩張截圖，存檔改按「儲存分類軸」）v1.2（Fix 8 r3e L1：寫作情境處理「插在游標處／取代」對話框；--strict；空構想轉正被擋的截圖）v1.1（Round 3 U1/U3；v1.1 r3a：寫作任務 T9、研究立方體與轉正、側欄比較、沒有研究的新帳號）
# 模組定位: UX 驗收截圖。對 e2e_server 的合成站（真的 app、假 LLM、暫存資料）走 UX_TASKS.md 的主要任務，
#   每個主要畫面與狀態在 1280×800 與 390×844 各存一張 PNG，檔名 <nn>-<task>-<state>-<width>.png。
# 主要責任:
#   1. 兩個合成站：一般站（假 LLM 立即回覆）與慢速站（假 LLM 每次 6 秒，用來拍「進行中／停止」狀態）；空站拍空狀態。
#   2. 每張圖記進 manifest.json（檔名、網址、實際可視區寬高、拍到的狀態說明、當頁 JS 錯誤數）。
#   3. 單張失敗不中斷其他張；失敗清單寫進 manifest 的 failures。預設結束碼為 0；--strict（CI 用）有失敗就結束碼 1。
# 維護邊界: 只用合成資料；不連任何 LLM 供應商。截圖不進 repo（CI 上傳成 artifact）。
#   CDN 載不到的機器拍出來沒有 Bootstrap 樣式，不能當驗收圖；CI（有 CDN 的 Chrome）拍的才算。
# 用法: python test/e2e/take_screenshots.py --out /tmp/shots   （ROOTHINKS_E2E_BROWSER=chrome|webkitgtk）
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import browser as B  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402

WIDTHS = [(1280, 800), (390, 844)]


class Shooter:
    def __init__(self, out):
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.manifest = []
        self.failures = []

    def shot(self, drv, nn, task, state, width, note=""):
        name = f"{nn:02d}-{task}-{state}-{width}.png"
        time.sleep(0.6)
        B.screenshot(drv, self.out / name)
        vw, vh = drv.execute_script("return [window.innerWidth, window.innerHeight]")
        errs = drv.execute_script("return Array.isArray(window.__rtErrors) ? window.__rtErrors.length : null")
        self.manifest.append({"file": name, "url": drv.current_url, "viewport": [vw, vh], "state": note,
                              "js_errors": errs})
        print(f"saved {name} viewport={vw}x{vh} js_errors={errs}", flush=True)

    def run(self, label, fn, *args):
        try:
            fn(*args)
        except Exception as exc:  # 一張失敗不影響其他張
            self.failures.append({"scenario": label, "error": f"{type(exc).__name__}: {exc}"[:500]})
            traceback.print_exc()

    def write(self):
        (self.out / "manifest.json").write_text(json.dumps(
            {"browser": B.browser_name(), "shots": self.manifest, "failures": self.failures},
            ensure_ascii=False, indent=1), encoding="utf-8")


def _open(drv, site, path, settle=1.5):
    drv.get(site["url"] + path.format(pid=site["pid"], temp=site["temp_pid"]))
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(settle)


def _click(drv, el):
    # behavior instant：Bootstrap 開了平滑捲動，捲動動畫還沒停就點會點到別的元素。
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", el)
    time.sleep(0.2)
    el.click()


def _notice_click(drv, word):
    drv.execute_script(
        "var b = Array.from(document.querySelectorAll('[data-rt-notice] button')).find(b => b.textContent.includes(arguments[0]));"
        "if (b) b.click();", word)


def login_shots(S, site, w, h):
    drv = B.make_driver(w, h)
    try:
        _open(drv, site, "/auth/login", 1)
        S.shot(drv, 0, "login", "default", w, "登入頁")
        drv.find_element(By.NAME, "email").send_keys(site["email"])
        drv.find_element(By.NAME, "password").send_keys("wrong-password")
        drv.find_element(By.CSS_SELECTOR, "form button[type=submit], form input[type=submit]").click()
        time.sleep(1.5)
        S.shot(drv, 0, "login", "error", w, "密碼錯誤後的訊息")
    finally:
        drv.quit()


def main_shots(S, site, w, h):
    drv = B.make_driver(w, h)
    try:
        B.login(drv, site)
        # 01 Dashboard
        _open(drv, site, "/")
        S.shot(drv, 1, "dashboard", "default", w, "研究構想清單（合成資料）")
        S.run("dashboard-create", _dashboard_create, S, drv, site, w)
        # 03 Literature
        S.run("literature", _literature, S, drv, site, w)
        # 04 Study（完成的比較）
        S.run("study", _study_done, S, drv, site, w)
        # 05 / 06 / 07 / 08
        S.run("study-sidebar", _study_sidebar, S, drv, site, w)
        _open(drv, site, "/manuscript/?pid={pid}", 2.5)
        S.shot(drv, 5, "manuscript", "default", w, "稿件工作區")
        S.run("writing", _writing, S, drv, site, w)
        _open(drv, site, "/submit?pid={pid}")
        S.shot(drv, 6, "submit", "default", w, "投稿前檢查清單與 Word 匯出入口")
        _open(drv, site, "/setup", 2)
        S.shot(drv, 7, "setup", "admin", w, "管理者的 LLM 連線設定")
        _open(drv, site, "/this-page-does-not-exist", 1)
        S.shot(drv, 8, "error", "notfound", w, "找不到頁面（白話錯誤頁）")
    finally:
        drv.quit()


def _dashboard_create(S, drv, site, w):
    _open(drv, site, "/")
    _click(drv, drv.find_element(By.ID, "btn-create-project"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "c_name").is_displayed(), 10)
    S.shot(drv, 1, "dashboard", "createform", w, "新增研究構想表單")
    _click(drv, drv.find_element(By.ID, "btn-submit-project"))
    B.wait_for(drv, lambda d: d.find_element(By.ID, "c_name-error").is_displayed(), 10)
    S.shot(drv, 1, "dashboard", "createerror", w, "沒填名稱就建立：錯誤顯示在名稱欄位旁，焦點移到名稱欄位")
    drv.find_element(By.ID, "c_name").send_keys(f"合成研究構想 {w}")
    drv.find_element(By.ID, "c_context").send_keys("合成背景：想比較不同退火溫度對薄膜穩定性的影響。")
    _click(drv, drv.find_element(By.ID, "btn-submit-project"))
    B.wait_for(drv, lambda d: f"合成研究構想 {w}" in d.find_element(By.TAG_NAME, "body").text, 15)
    time.sleep(1)
    S.shot(drv, 1, "dashboard", "created", w, "建立後出現在清單")


def _rows(drv):
    return drv.execute_script(
        "return Array.from(document.querySelectorAll('#libraryTableBody tr.lib-row')).map(r => [r.dataset.entry, r.dataset.status])")


def _literature(S, drv, site, w):
    _open(drv, site, "/literature?pid={pid}", 2)
    B.wait_for(drv, lambda d: len(_rows(d)) >= 7, 30)
    S.shot(drv, 3, "literature", "default", w, "文獻頁頂端")
    lib = drv.find_element(By.ID, "libraryTableBody")
    drv.execute_script("arguments[0].scrollIntoView({block: 'start', behavior: 'instant'})", lib)
    S.shot(drv, 3, "literature", "library", w, "文獻庫：候選文獻（含一筆惡意標題，照原樣顯示）")
    first = next(e for e, s in _rows(drv) if s == "candidate")
    row = drv.find_element(By.CSS_SELECTOR, f'tr.lib-row[data-entry="{first}"]')
    drv.execute_script("arguments[0].focus(); arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", row)
    drv.switch_to.active_element.send_keys("i")
    B.wait_for(drv, lambda d: dict(_rows(d)).get(first) == "included", 15)
    S.shot(drv, 3, "literature", "screened-undo", w, "按 I 納入後：焦點移到下一篇，提示條可復原")
    drv.switch_to.active_element.send_keys("z")
    B.wait_for(drv, lambda d: dict(_rows(d)).get(first) == "candidate", 15)
    cands = [e for e, s in _rows(drv) if s == "candidate"][:2]
    for entry in cands:
        r = drv.find_element(By.CSS_SELECTOR, f'tr.lib-row[data-entry="{entry}"]')
        drv.execute_script("arguments[0].focus()", r)
        drv.switch_to.active_element.send_keys("x")
    S.shot(drv, 3, "literature", "batch-selected", w, "用 X 勾選兩篇：批次按鈕與篩選進度")
    # 解析中 → 停止（合成狀態：站上沒有真的在跑 OCR）
    drv.execute_script("literatureApp.paperStatusMap = {synthetic0: 'processing_A'}; literatureApp.updateStopButton();"
                       "clearInterval(literatureApp.refreshInterval);")
    stop = B.wait_for(drv, lambda d: d.find_element(By.ID, "btnStopProcessing") if d.find_element(By.ID, "btnStopProcessing").is_displayed() else None, 5)
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", stop)
    S.shot(drv, 3, "literature", "processing", w, "解析中：顯示件數與「停止處理」（合成狀態）")
    _click(drv, stop)
    B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[role=alertdialog]"), 10)
    S.shot(drv, 3, "literature", "stop-confirm", w, "停止前的確認框（預設焦點在「繼續處理」）")
    _click(drv, drv.find_element(By.CSS_SELECTOR, "[data-rt-dialog=cancel]"))


def _study_done(S, drv, site, w):
    _open(drv, site, "/study?pid={pid}", 2.5)
    S.shot(drv, 4, "study", "default", w, "Study 首頁（尚未比較）")
    B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
    drv.execute_script("window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0')")
    B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 30)
    S.shot(drv, 4, "study", "matrix", w, "比較完成：矩陣、[n] 來源編號、系統檢查說明")


def _study_sidebar(S, drv, site, w):
    """r3a H2：從左側「文獻選取」勾兩篇再比較（手機寬度時側欄蓋在畫面上，比較開始後收起）。"""
    _open(drv, site, "/study?pid={pid}", 2.5)
    mini = drv.find_element(By.CSS_SELECTOR, "button[title='文獻選取']")
    _click(drv, mini)
    B.wait_for(drv, lambda d: len([c for c in d.find_elements(By.CSS_SELECTOR, ".paper-checkbox") if c.is_displayed()]) >= 2, 20)
    boxes = [c for c in drv.find_elements(By.CSS_SELECTOR, ".paper-checkbox") if c.is_displayed()][:2]
    for c in boxes:
        _click(drv, c)
    S.shot(drv, 4, "study", "select", w, "文獻選取：勾兩篇（手機寬度時側欄蓋滿畫面，勾選框與按鈕都在畫面內）")
    gen = next(b for b in drv.find_elements(By.CSS_SELECTOR, "#tab-papers button.btn-success") if b.is_displayed())
    _click(drv, gen)
    B.wait_for(drv, lambda d: "研究矩陣" in d.find_element(By.ID, "matrixContainer").text, 30)
    S.shot(drv, 4, "study", "matrix-from-sidebar", w, "從側欄開始比較後：側欄收起，矩陣可見")


def _writing(S, drv, site, w):
    """UX_TASKS T9（r3a M6）：AI 起草 → 放進章節 → 存成新版 → 引用建議 → 採用（只記錄）。"""
    from selenium.webdriver.common.keys import Keys

    B.wait_for(drv, lambda d: d.execute_script("return !!(window.wsApp && wsApp.socket && wsApp.socket.connected)"), 30)
    drv.execute_script(
        "var s = document.getElementById('drafterTargetSection'); s.value = 'discussion';"
        "s.dispatchEvent(new Event('change', {bubbles: true}));")
    B.wait_for(drv, lambda d: "「Discussion」的對話紀錄" in d.find_element(By.ID, "chatCanvas").text, 15)
    time.sleep(0.5)
    box = drv.find_element(By.ID, "chatInput")
    box.send_keys("請幫我寫討論的第一段")
    box.send_keys(Keys.ENTER)
    card_btn = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "#chatCanvas .draft-card-btn"), 40)
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", card_btn)
    S.shot(drv, 5, "manuscript", "drafted", w, "AI 起草：對話與草稿卡（文字照原樣顯示）")
    # 拍照時窄寬度會重排版面，按鈕可能被推出畫面：按之前再捲一次。
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", card_btn)
    card_btn.click()
    # Fix 8（r3e L1）：同一個站第二次匯入（例如另一個寬度）時章節已經有字，Fix 7 會先問「插在游標處／取代」。
    # 舊腳本沒處理這個對話框，接著按「存成新版」被對話框擋住，三張 390 寫作截圖都沒拍到。
    B.wait_for(drv, lambda d: "Perovskite films" in d.find_element(By.ID, "editorCanvas").text
               or d.find_elements(By.CSS_SELECTOR, ".rt-dialog[role=alertdialog]"), 15)
    dialogs = drv.find_elements(By.CSS_SELECTOR, ".rt-dialog[role=alertdialog]")
    if dialogs:
        S.shot(drv, 5, "manuscript", "import-choice", w, "章節已經有字：先問要插在游標處還是取代")
        dialogs[0].find_element(By.CSS_SELECTOR, "[data-rt-choice='replace']").click()
        B.wait_for(drv, lambda d: not d.find_elements(By.CSS_SELECTOR, ".rt-dialog[role=alertdialog]"), 10)
    B.wait_for(drv, lambda d: "Perovskite films" in d.find_element(By.ID, "editorCanvas").text, 15)
    S.shot(drv, 5, "manuscript", "imported", w, "草稿放進「章節編輯」")
    save = drv.find_element(By.ID, "btnSaveSection")
    _click(drv, save)
    B.wait_for(drv, lambda d: d.execute_script(
        "return Array.from(document.querySelectorAll('#sectionVersion option')).some(o => /V0\\.1/.test(o.textContent))"), 20)
    S.shot(drv, 5, "manuscript", "saved", w, "按「存成新版」後：章節版本 V0.1")
    drv.execute_script("""
        var p = document.querySelector('#editorCanvas .card-content');
        var r = document.createRange(); r.selectNodeContents(p); r.collapse(true);
        var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);""")
    _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick*='manuscriptCitation.open']"))
    B.wait_for(drv, lambda d: d.find_elements(By.CSS_SELECTOR, "#citSuggestions .cit-accept"), 20)
    S.shot(drv, 5, "manuscript", "cite", w, "引用建議：每篇附理由與證據層級")
    drv.find_elements(By.CSS_SELECTOR, "#citSuggestions .cit-accept")[0].click()
    B.wait_for(drv, lambda d: "已記錄：採用" in d.find_element(By.ID, "citSuggestions").text, 15)
    S.shot(drv, 5, "manuscript", "cite-accepted", w, "採用引用：只記錄，不自動改正文")


def promote_shots(S, site, w, h):
    """r3a M4：研究立方體（成功與模型格式錯誤）與轉成正式研究。會把待擬研究鎖成唯讀，所以每個寬度用自己的站。"""
    drv = B.make_driver(w, h)
    try:
        B.login(drv, site)
        _open(drv, site, "/paq/{temp}", 2)
        # Fix 8（r3e M1）：什麼都沒填就按轉正：確認框列出缺什麼、定案鈕鎖住、可以回去補。
        drv.execute_script(  # 等淡入結束：Bootstrap 在動畫中不理會關閉
            "window.__promoteShown = false; document.getElementById('promoteModal').addEventListener("
            "'shown.bs.modal', function () { window.__promoteShown = true; }, {once: true});")
        _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"))
        B.wait_for(drv, lambda d: d.execute_script("return window.__promoteShown === true"), 10)
        B.wait_for(drv, lambda d: d.find_element(By.ID, "promote-missing").is_displayed(), 10)
        S.shot(drv, 2, "paq", "promote-missing", w, "空的研究構想按轉正：列出缺什麼、定案鈕鎖住、可回去補分類軸")
        _click(drv, drv.find_element(By.ID, "btn-promote-back"))
        B.wait_for(drv, lambda d: not d.find_element(By.ID, "promoteModal").is_displayed(), 10)
        _click(drv, drv.find_element(By.ID, "btn-tax-fresh"))
        B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
        _click(drv, drv.find_element(By.ID, "btn-tax-preview-accept"))
        B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value").strip() != "", 15)
        label_x = drv.find_element(By.ID, "label-x")
        good = label_x.get_attribute("value")
        drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", label_x)
        label_x.clear()
        label_x.send_keys("bad-format 測試軸")
        _click(drv, drv.find_element(By.ID, "btn-run-cube"))
        B.wait_for(drv, lambda d: d.find_element(By.ID, "cube-error").is_displayed(), 30)
        S.shot(drv, 2, "paq", "cube-error", w, "模型回了不能用的格式：說明原因，沒有 HTTP 代碼")
        label_x = drv.find_element(By.ID, "label-x")
        drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", label_x)
        label_x.clear()
        label_x.send_keys(good)
        # 改過軸名要先存（轉正只用已儲存的分類軸）：Fix 9 起「儲存分類軸」只存檔，再按生成立方體。
        S.shot(drv, 2, "paq", "manual-unsaved", w, "手寫分類軸：標題與存檔列都說「未儲存」，離開前會提醒")
        _click(drv, drv.find_element(By.ID, "btn-tax-save"))
        B.wait_for(drv, lambda d: "已儲存" in d.find_element(By.ID, "tax-save-status").text, 10)
        S.shot(drv, 2, "paq", "manual-saved", w, "按「儲存分類軸」：只存檔，不呼叫模型，說「已儲存」")
        _click(drv, drv.find_element(By.ID, "btn-run-cube"))
        B.wait_for(drv, lambda d: d.execute_script(
            "var c = document.getElementById('cube-container'); return !!(c && c.querySelector('.js-plotly-plot, canvas, svg'))"), 30)
        S.shot(drv, 2, "paq", "cube", w, "研究立方體（合成資料）")
        _click(drv, drv.find_element(By.CSS_SELECTOR, "button[onclick='openPromoteModal()']"))
        confirm = B.wait_for(drv, lambda d: next((b for b in d.find_elements(By.CSS_SELECTOR, "#promoteModal button.btn-danger")
                                                  if b.is_displayed()), None), 10)
        S.shot(drv, 2, "paq", "promote-confirm", w, "定案並轉成正式研究前的確認")
        _click(drv, confirm)
        B.wait_for(drv, lambda d: d.find_elements(By.ID, "paq-next-step"), 30)
        S.shot(drv, 2, "paq", "promoted", w, "轉正後直接開啟正式研究，提示下一步：找文獻")
        _open(drv, site, "/paq/{temp}", 2)
        S.shot(drv, 2, "paq", "snapshot", w, "轉正前的唯讀快照：有「開啟正式研究」")
    finally:
        drv.quit()


def slow_shots(S, site, w, h):
    """假 LLM 每次 6 秒：拍進行中、預覽、停止。"""
    drv = B.make_driver(w, h)
    try:
        B.login(drv, site)
        _open(drv, site, "/paq/{temp}", 2)
        S.shot(drv, 2, "paq", "default", w, "PAQ：研究構想的三個分類軸")
        label_x = drv.find_element(By.ID, "label-x")
        label_x.clear()
        label_x.send_keys("我自己的軸")
        _click(drv, drv.find_element(By.ID, "btn-tax-fresh"))
        time.sleep(1)
        S.shot(drv, 2, "paq", "generating", w, "AI 全新生成進行中")
        B.wait_for(drv, lambda d: d.find_element(By.ID, "btn-tax-preview-accept").is_displayed(), 30)
        drv.execute_script("document.getElementById('taxonomy-preview').scrollIntoView({block: 'start', behavior: 'instant'})")
        S.shot(drv, 2, "paq", "preview", w, "AI 新版先預覽：目前 vs AI 新版，採用／捨棄／再試一次")
        _click(drv, drv.find_element(By.ID, "btn-tax-preview-accept"))
        B.wait_for(drv, lambda d: "退火方法" in d.find_element(By.ID, "label-x").get_attribute("value"), 15)
        S.shot(drv, 2, "paq", "accepted-undo", w, "採用後：提示條有「復原」")
        _notice_click(drv, "復原")
        B.wait_for(drv, lambda d: d.find_element(By.ID, "label-x").get_attribute("value") == "我自己的軸", 15)

        _open(drv, site, "/study?pid={pid}", 2.5)
        B.wait_for(drv, lambda d: d.execute_script("return !!(window.studyCore && window.studyMatrixView)"), 30)
        drv.execute_script("window.studyMatrixView.runCompare(window.studyCore, ['synthetic0', 'synthetic1'], 'synthetic0')")
        stop = B.wait_for(drv, lambda d: d.find_element(By.CSS_SELECTOR, "[data-rt-progress-cancel]"), 10)
        time.sleep(2)
        S.shot(drv, 4, "study", "progress", w, "比較進行中：篇數、維度、已經過時間、停止比較")
        _click(drv, stop)
        B.wait_for(drv, lambda d: not d.find_elements(By.CSS_SELECTOR, "[data-rt-progress]"), 20)
        S.shot(drv, 4, "study", "stopped", w, "按停止後：原畫面保留，提示已停止")
    finally:
        drv.quit()


def member_shots(S, site, w, h):
    drv = B.make_driver(w, h)
    try:
        B.login(drv, site, email=site["member_email"])
        _open(drv, site, "/setup", 1)
        S.shot(drv, 7, "setup", "nonadmin", w, "一般使用者開設定頁：白話說明，不是 JSON")
        # r3a M2：沒有任何研究的新帳號點「讀文獻」「寫論文」，不會落在別人的研究
        _open(drv, site, "/study", 1.5)
        S.shot(drv, 4, "study", "noproject-member", w, "沒有研究的新帳號開讀文獻：回到我的研究，不會落在別人的研究")
        _open(drv, site, "/manuscript/", 1.5)
        S.shot(drv, 5, "manuscript", "noproject-member", w, "沒有研究的新帳號開寫論文：說明頁")
        _open(drv, site, "/study/project/DOESNOTEXIST", 1.5)
        S.shot(drv, 8, "error", "unknown-project", w, "不存在的研究：找不到，不會說你是限定編輯")
        _open(drv, site, "/study/project/{pid}", 1.5)
        S.shot(drv, 8, "error", "not-member", w, "別人的研究：說明你不是成員")
    finally:
        drv.quit()


def empty_shots(S, site, w, h):
    drv = B.make_driver(w, h)
    try:
        B.login(drv, site)
        _open(drv, site, "/", 2)
        S.shot(drv, 1, "dashboard", "empty", w, "還沒有任何研究：空狀態與下一步按鈕")
    finally:
        drv.quit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    # Fix 8（r3e L1）：--strict 時任何一個情境失敗就以 1 結束（CI 用），截圖壞掉在 PR 上看得到，不只是一行 warning。
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    S = Shooter(args.out)
    servers = []
    try:
        site, p1 = B.start_server()
        servers.append(p1)
        slow, p2 = B.start_server(extra_env={"E2E_FAKE_LLM_DELAY": "6"})
        servers.append(p2)
        empty, p3 = B.start_server(empty=True)
        servers.append(p3)
        for w, h in WIDTHS:
            # 轉正會鎖住待擬研究：每個寬度各用一個站
            promo, pp = B.start_server()
            servers.append(pp)
            S.run(f"promote-{w}", promote_shots, S, promo, w, h)
        for w, h in WIDTHS:
            S.run(f"login-{w}", login_shots, S, site, w, h)
            S.run(f"main-{w}", main_shots, S, site, w, h)
            S.run(f"slow-{w}", slow_shots, S, slow, w, h)
            S.run(f"member-{w}", member_shots, S, site, w, h)
            S.run(f"empty-{w}", empty_shots, S, empty, w, h)
    finally:
        for p in servers:
            B.stop_server(p)
        S.write()
    print(f"{len(S.manifest)} screenshots, {len(S.failures)} failures -> {S.out}")
    for f in S.failures:
        print(f"::{'error' if args.strict else 'warning'}::screenshot scenario {f['scenario']} failed: {f['error']}")
    if args.strict and S.failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
