# Roothinks source maintenance contract
# 檔案路徑: test/e2e/test_e2e_pages.py
# 建立時間: 2026-12-11 +08:00；版本: v1.3（Round 3 F4/F5/F6/F7/U4/U5；v1.1 本機 CDN 被擋時明講跳過哪幾項；
#   v1.2 手機寬度的主要控制項檢查（不只看 scrollWidth）、更廣的內部用語清單；v1.3 跳到主要內容（從文件開頭按 Tab）、導覽列一行（本機缺 CDN 時跳過））
# 目的: 每個主要頁面在 1280×800 與 390×844 兩種寬度下：沒有左右捲動、沒有 JS 錯誤、axe-core 沒有 critical/serious；
#   導覽列在兩種寬度都看得到文字標籤與研究進度；空狀態有下一步按鈕；非管理者開 /setup 看到的是說明頁不是 JSON。
import re
import time

import pytest

import browser as B

PAGES = [
    ("dashboard", "/"),
    ("paq-formal", "/paq/{pid}"),
    ("paq-temp", "/paq/{temp}"),
    ("literature", "/literature?pid={pid}"),
    ("study", "/study?pid={pid}"),
    ("manuscript", "/manuscript/?pid={pid}"),
    ("submit", "/submit?pid={pid}"),
    ("setup", "/setup"),
]
WIDTHS = [(1280, 800), (390, 844)]
# 主要畫面上不該出現的字（審查 r3a M3：原本只檢查 5 個字，UX_TASKS 卻說「沒有內部用語」）。
LEAKED_TERMS = (
    "Traceback", "Exporter 待接線", "Flow A", "Flow B", "F12",
    "Table 3", "(Correction)", "No papers found", "(Save)", "History (Click", "Manual Context",
    "Server Files", "Waiting for Taxonomy", "Generate Cube", "System Error", "AI Error", "HTTP 500",
    "Loading", "Unknown", "Formal (Locked)", "Read-Only Mode", "Runtime CPU", "Effective",
    "S.Ver", "G.Ver", "Current Draft Words", "AI Drafter", "Tags (", "Axis X",
)
# 每頁在手機寬度一定要點得到的控制項（審查 r3a：只看 scrollWidth 抓不到被裁掉的區塊）。
KEY_CONTROLS = {
    "dashboard": ["#btn-create-project", ".navbar-toggler"],
    "paq-formal": ["#panel-tax .panel-header", "#panel-cube .panel-header", "#panel-chat .panel-header"],
    "paq-temp": ["#btn-tax-fresh", "#btn-run-cube", "#chat-input", "#panel-cube .panel-header", "#panel-chat .panel-header"],
    "literature": [".navbar-toggler", "#paperSearchInput"],
    "study": ["button[title='文獻選取']", "#btn-view-matrix"],
    "manuscript": ["#chatInput", "#btnSend", "#btnSaveSection", "#editorCanvas"],
    "submit": ["#submit-word-export"],
    "setup": ["button[onclick='createConnection()']"],
}


@pytest.fixture(scope="module", params=WIDTHS, ids=lambda wh: f"{wh[0]}")
def wide_driver(request, site):
    w, h = request.param
    drv = B.make_driver(w, h)
    B.login(drv, site)
    yield drv
    drv.quit()


def _open(drv, site, path):
    drv.get(site["url"] + path.format(pid=site["pid"], temp=site["temp_pid"]))
    B.wait_for(drv, lambda d: d.execute_script("return document.readyState") == "complete", 30)
    time.sleep(1.5)  # 讓頁面自己的 fetch（研究清單、文獻庫、進度）跑完


@pytest.mark.parametrize("name,path", PAGES, ids=[p[0] for p in PAGES])
def test_page_is_usable_at_both_widths(wide_driver, site, name, path):
    drv = wide_driver
    _open(drv, site, path)
    assert "/auth/login" not in drv.current_url, f"{name} 被導回登入頁"
    body = drv.execute_script("return document.body.innerText")
    for leaked in LEAKED_TERMS:
        assert leaked not in body, f"{name} 畫面上出現內部用語／英文介面字／錯誤堆疊「{leaked}」"
    # 設定頁可以把內部代碼當成小字附註（給管理者對照紀錄），但不能拿來當功能名稱。
    named = re.sub(r"內部代碼 \S+", "", body)
    for code in ("task_", "ptsc_t1"):
        assert code not in named, f"{name} 用內部代碼當功能名稱：「{code}…」"
    gap = B.local_cdn_gap(drv)
    if gap:  # 只有非必跑模式會走到這裡；CI 不會
        pytest.skip(f"{name}：{gap}")
    errors = B.js_errors(drv)
    assert not errors, f"{name} 載入時有 JS 錯誤：{errors[:5]}"
    width = drv.execute_script("return window.innerWidth")
    assert B.no_horizontal_scroll(drv), (
        f"{name} 在寬度 {width} 會左右捲動（scrollWidth="
        f"{drv.execute_script('return document.documentElement.scrollWidth')}）")
    axe = B.run_axe(drv)
    if axe is not None:
        assert not axe, f"{name} @ {width}: axe critical/serious：{axe}"
    elif B.REQUIRED:
        pytest.fail("必跑模式卻沒有 axe-core")


@pytest.fixture(scope="module")
def phone_driver(site):
    drv = B.make_driver(390, 844)
    B.login(drv, site)
    yield drv
    drv.quit()


@pytest.mark.parametrize("name,path", PAGES, ids=[p[0] for p in PAGES])
def test_key_controls_are_reachable_at_phone_width(phone_driver, site, name, path):
    """F4：390 px 寬時，每頁的主要控制項在畫面寬度內、沒被 overflow:hidden 的外層裁掉、中心點沒被蓋住。
    （WebKitGTK 最窄 447 px：用 B.emulate_width 把 <html> 限制在 390 px；CI 的 Chrome 是真的 390×844。）"""
    drv = phone_driver
    _open(drv, site, path)
    gap = B.local_cdn_gap(drv)
    if gap:
        pytest.skip(f"{name}：{gap}")
    width = B.emulate_width(drv, 390)
    problems = B.key_controls_problems(drv, KEY_CONTROLS[name], width)
    assert not problems, f"{name} 在寬度 {width} 有點不到的主要控制項：{problems}"


def test_navbar_shows_labelled_steps_and_progress(wide_driver, site):
    drv = wide_driver
    _open(drv, site, "/literature?pid={pid}")
    steps = drv.execute_script(
        "return Array.from(document.querySelectorAll('[data-rt-nav] [data-nav-step]')).map(a => ({"
        " text: a.innerText.trim(), visible: a.offsetParent !== null || getComputedStyle(a).display !== 'none',"
        " current: a.getAttribute('aria-current')}))")
    texts = [s["text"] for s in steps]
    assert len(steps) == 5, f"導覽列不是五個步驟：{texts}"
    for want in ("定題目", "找文獻", "讀文獻", "寫論文", "投稿"):
        assert any(want in t for t in texts), f"導覽列看不到「{want}」：{texts}"
    width = drv.execute_script("return window.innerWidth")
    if width >= 992:  # 窄螢幕收在漢堡選單裡，展開後才看得到
        assert all(s["visible"] for s in steps), f"導覽列步驟被藏起來：{steps}"
    assert any(s["current"] for s in steps), f"導覽列沒有標出目前所在步驟：{steps}"
    B.wait_for(drv, lambda d: d.execute_script(
        "return Array.from(document.querySelectorAll('[data-rt-nav] .rt-step-state')).some(e => e.textContent.trim())"), 15)


def test_literature_titles_are_not_executed(logged_in, site):
    drv = logged_in
    _open(drv, site, "/literature?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return document.querySelectorAll('#libraryTableBody tr.lib-row').length") >= 7, 30)
    xss = drv.execute_script("return window.__xss === undefined ? null : window.__xss")
    assert xss is None, f"頁面上有不可信文字被當成 HTML 執行（XSS），window.__xss={xss}（1／2＝文獻庫標題／摘要，3＝上傳清單檔名）"
    assert drv.execute_script(
        "return !document.querySelector('#libraryTableBody img[src=\"x\"], #libraryTableBody script')"), "惡意標籤被插進 DOM"
    assert "<img src=x" in drv.execute_script("return document.getElementById('libraryTableBody').innerText"), "標題文字沒有照原樣顯示"
    # 上傳清單：檔名來自 metadata.json（合成站放了一個惡意檔名）
    B.wait_for(drv, lambda d: d.execute_script(
        "return !!document.querySelector('[data-origin-delete]')"), 30)
    time.sleep(0.5)
    assert drv.execute_script("return window.__xss === undefined"), "上傳清單的檔名被當成 HTML 執行（XSS）"
    assert not drv.execute_script("return !!document.querySelector('img[src=\"x\"]')"), "惡意檔名變成了 <img>"
    names = drv.execute_script(
        "return Array.from(document.querySelectorAll('[data-origin-delete]')).map(b => b.getAttribute('aria-label') || '')")
    assert names and all(n.startswith("刪除檔案") for n in names), f"上傳清單的刪除鈕沒有名稱：{names}"


def test_study_page_does_not_execute_file_names(logged_in, site):
    drv = logged_in
    _open(drv, site, "/study?pid={pid}")
    B.wait_for(drv, lambda d: d.execute_script("return document.querySelectorAll('.paper-checkbox').length") >= 2, 30)
    time.sleep(0.5)
    assert drv.execute_script("return window.__xss === undefined"), "Study 的文獻清單把檔名或標題當成 HTML 執行（XSS）"


def test_session_cookie_is_not_readable_from_js(logged_in, site):
    drv = logged_in
    _open(drv, site, "/")
    cookies = {c["name"]: c for c in drv.get_cookies()}
    session = [c for n, c in cookies.items() if "session" in n.lower()]
    assert session and all(c.get("httpOnly") for c in session), f"登入 cookie 不是 HttpOnly：{session}"
    assert "session" not in (drv.execute_script("return document.cookie") or "").lower()


def test_empty_dashboard_offers_next_step(empty_site, driver):
    B.login(driver, empty_site)
    _open(driver, empty_site, "/")
    box = B.wait_for(driver, lambda d: d.execute_script(
        "var e = Array.from(document.querySelectorAll('[data-rt-empty]')).find(x => x.offsetParent !== null); return e ? e.innerText : null"), 20)
    assert "建立" in box or "新增" in box, f"空狀態沒有說下一步要做什麼：{box!r}"
    assert driver.execute_script(
        "var e = Array.from(document.querySelectorAll('[data-rt-empty]')).find(x => x.offsetParent !== null); return !!(e && e.querySelector('button, a[href]'))"), "空狀態沒有下一步按鈕"
    B.assert_no_js_errors(driver)


def test_non_admin_setup_is_a_readable_page(site, driver):
    B.login(driver, site, email=site["member_email"])
    driver.get(site["url"] + "/setup")
    B.wait_for(driver, lambda d: d.execute_script("return document.readyState") == "complete", 20)
    body = driver.execute_script("return document.body.innerText")
    assert driver.execute_script("return document.contentType") == "text/html", "非管理者開 /setup 拿到的不是網頁"
    assert "{" not in body[:40] and "error" not in body[:60].lower(), f"/setup 顯示原始 JSON：{body[:120]!r}"
    assert "管理者" in body, f"沒有說明這頁只有管理者能用：{body[:200]!r}"
    assert driver.execute_script("return !!document.querySelector('a[href=\"/\"]')"), "沒有回到首頁的連結"


def test_member_without_project_never_lands_on_someone_elses_project(site, driver):
    """Round 3 review a M2：沒有任何研究的新帳號點「讀文獻」「寫論文」，不可以落在別人的研究，
    也不可以被說成「限定編輯」；不存在的研究要說找不到。"""
    B.login(driver, site, email=site["member_email"])
    for path in ("/study", "/manuscript/", "/study/project/DOESNOTEXIST", "/literature?pid=DOESNOTEXIST"):
        driver.get(site["url"] + path)
        B.wait_for(driver, lambda d: d.execute_script("return document.readyState") == "complete", 20)
        time.sleep(0.5)
        body = driver.execute_script("return document.body.innerText")
        url = driver.current_url
        assert site["pid"] not in url and site["pid"] not in body, f"{path}：新帳號看到了別人的研究 {site['pid']}（{url}）"
        assert "限定編輯" not in body, f"{path}：新帳號被說成是限定編輯：{body[:160]!r}"
        assert driver.execute_script("return !!document.querySelector('a[href=\"/\"]')"), f"{path}：沒有回到我的研究的連結"
        if "DOESNOTEXIST" in path:
            assert "找不到" in body, f"{path}：不存在的研究沒有說找不到：{body[:160]!r}"
    B.assert_no_js_errors(driver)


@pytest.mark.parametrize("path", ["/", "/literature?pid={pid}", "/manuscript/?pid={pid}"])
def test_skip_link_is_the_first_tab_stop(logged_in, site, path):
    """Round 3 review a L2：第一個 Tab 是「跳到主要內容」，按 Enter 後焦點離開導覽列。"""
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.common.keys import Keys

    drv = logged_in
    _open(drv, site, path)
    # 從頁面開頭開始按 Tab（像剛打開頁面的使用者）。Chrome 會從「上一個焦點或選取範圍的位置」接著走，
    # 只 blur() 不夠：清掉選取範圍，再在 <body> 最前面放一個暫時元素、聚焦後移除，起點就回到文件開頭。
    loaded_focus = drv.execute_script(
        "var a = document.activeElement; return a && a !== document.body ? (a.id || a.className || a.tagName) : ''")
    drv.execute_script("""
        window.getSelection && window.getSelection().removeAllRanges();
        var t = document.createElement('span'); t.tabIndex = -1;
        document.body.insertBefore(t, document.body.firstChild); t.focus(); t.remove();
        window.scrollTo(0, 0);""")
    ActionChains(drv).send_keys(Keys.TAB).perform()
    first = drv.execute_script("var a = document.activeElement; return a ? (a.innerText || a.getAttribute('aria-label') || a.tagName) : ''")
    assert "跳到主要內容" in first, (
        f"{path}：第一個 Tab 停在「{first[:60]}」，不是跳到主要內容（載入後的焦點：{loaded_focus or 'body'}）")
    ActionChains(drv).send_keys(Keys.ENTER).perform()
    time.sleep(0.3)
    inside_nav = drv.execute_script("var a = document.activeElement; return !!(a && a.closest('[data-rt-nav]')) || a === document.body")
    assert not inside_nav, f"{path}：按下跳到主要內容後焦點還在導覽列"


def test_navbar_is_one_line_at_desktop_width(logged_in, site):
    """Round 3 review a L4：1280 寬時每一頁的導覽列都是一行（寫論文頁原本折成兩行）。"""
    drv = logged_in
    B.set_viewport(drv, 1280, 800)
    heights = {}
    for name, path in PAGES:
        _open(drv, site, path)
        gap = B.local_cdn_gap(drv)  # 沒有 Bootstrap 時導覽列本來就不會收成一行
        if gap:
            pytest.skip(f"{name}：{gap}")
        heights[name] = drv.execute_script(
            "var n = document.querySelector('[data-rt-nav]'); return n ? Math.round(n.getBoundingClientRect().height) : null")
    tall = {k: v for k, v in heights.items() if v and v > 64}
    assert not tall, f"導覽列在 1280 寬折成多行：{tall}（全部：{heights}）"
