# Roothinks source maintenance contract
# 檔案路徑: test/e2e/browser.py
# 建立時間: 2026-12-11 +08:00；版本: v1.3（Round 3 F2/F5/F6；v1.3 axe 含 wcag22aa、可只跑指定 rule（Fix 5／r3b M5）；v1.1 收集器缺席即失敗、CDN 被擋的本機模式；
#   v1.2 key_controls_problems：主要控制項在畫面內、沒被裁掉、沒被蓋住；emulate_width：WebKitGTK 的 390 px 模擬）
# 模組定位: e2e 測試與截圖腳本共用的瀏覽器工具（不含測試本身）。
# 主要責任:
#   1. make_driver：依環境選瀏覽器。ROOTHINKS_E2E_BROWSER=webkitgtk|chrome；沒設時 CI 用 chrome，
#      本機有 /usr/bin/WebKitWebDriver 就用 WebKitGTK（需在 xvfb-run 底下）。
#   2. start_server：以子行程啟動 test/e2e/e2e_server.py（真的 app、假的 LLM、暫存資料），回傳資訊與行程。
#   3. js_errors：讀 e2e_server 插在 <head> 最前面的錯誤收集器（window.__rtErrors）。
#   4. run_axe：注入 axe-core（npm 官方 registry 安裝；ROOTHINKS_AXE_JS 指向 axe.min.js），回傳 critical/serious。
#   5. cdn_blocked：本頁從 CDN（jsdelivr／cdnjs／plot.ly）載入失敗的資源。開發機若擋了 CDN，Bootstrap 的 CSS／JS 都不在，
#      版面、axe 與 JS 錯誤都不代表真實畫面；這時（而且只有不是必跑模式時）測試會明講跳過那幾項，交給 CI 判定。
#      必跑模式（ROOTHINKS_REQUIRE_E2E=1，CI）下 CDN 載不到就是失敗。
# 維護邊界: 不連外部服務；axe-core 不進 repo（CI 以 npm 安裝到暫存目錄）。
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVER = Path(__file__).resolve().parent / "e2e_server.py"


def browser_name():
    name = (os.environ.get("ROOTHINKS_E2E_BROWSER") or "").strip().lower()
    if name:
        return name
    if os.environ.get("CI") and (shutil.which("chromedriver") or shutil.which("google-chrome")):
        return "chrome"
    if Path("/usr/bin/WebKitWebDriver").exists() or shutil.which("WebKitWebDriver"):
        return "webkitgtk"
    if shutil.which("chromedriver"):
        return "chrome"
    return ""


def make_driver(width=1280, height=800):
    from selenium import webdriver

    name = browser_name()
    if name == "chrome":
        opts = webdriver.ChromeOptions()
        opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument(f"--window-size={width},{height}")
        opts.add_argument("--lang=zh-TW")
        drv = webdriver.Chrome(options=opts)
    elif name == "webkitgtk":
        opts = webdriver.WebKitGTKOptions()
        drv = webdriver.WebKitGTK(options=opts)
    else:
        raise RuntimeError("no e2e browser available (set ROOTHINKS_E2E_BROWSER)")
    set_viewport(drv, width, height)
    drv.set_page_load_timeout(60)
    drv.set_script_timeout(60)
    return drv


def set_viewport(drv, width, height):
    """讓「網頁可視區」等於 width×height（視窗外框大小因瀏覽器而異，先量差值再補）。"""
    drv.set_window_size(width, height)
    try:
        iw, ih = drv.execute_script("return [window.innerWidth, window.innerHeight]")
        if iw and ih and (iw != width or ih != height):
            drv.set_window_size(width + (width - iw), height + (height - ih))
    except Exception:
        pass


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(empty=False, extra_env=None, timeout=120):
    port = free_port()
    env = dict(os.environ)
    env.update(extra_env or {})
    env.setdefault("PYTHONPATH", str(ROOT))
    cmd = [sys.executable, str(SERVER), "--port", str(port)] + (["--empty"] if empty else [])
    log = open(os.environ.get("ROOTHINKS_E2E_SERVER_LOG", os.devnull), "ab")
    proc = subprocess.Popen(cmd, cwd="/tmp", env=env, stdout=subprocess.PIPE, stderr=log, text=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                raise RuntimeError(f"e2e server exited with {proc.returncode}")
            continue
        line = line.strip()
        if line.startswith("{") and '"url"' in line:
            info = json.loads(line)
            break
    else:
        proc.kill()
        raise RuntimeError("e2e server did not start")

    def _drain():  # 一直讀 stdout，避免管線塞滿讓伺服器卡住
        for chunk in proc.stdout:
            try:
                log.write(chunk.encode("utf-8", "replace"))
                log.flush()
            except Exception:
                pass

    import threading
    threading.Thread(target=_drain, daemon=True).start()
    # 等到 HTTP 真的可以連
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                break
        except OSError:
            time.sleep(0.2)
    return info, proc


def stop_server(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()


def login(drv, info, next_path="/", email=None):
    from selenium.webdriver.common.by import By

    drv.get(info["url"] + "/auth/login?next=" + next_path)
    drv.find_element(By.NAME, "email").send_keys(email or info["email"])
    drv.find_element(By.NAME, "password").send_keys(info["password"])
    drv.find_element(By.CSS_SELECTOR, "form button[type=submit], form input[type=submit]").click()
    wait_for(drv, lambda d: "/auth/login" not in d.current_url, 20)


def wait_for(drv, cond, timeout=20, poll=0.2):
    end = time.monotonic() + timeout
    last = None
    while time.monotonic() < end:
        try:
            last = cond(drv)
            if last:
                return last
        except Exception as exc:  # 元素還沒出現等暫時狀況
            last = exc
        time.sleep(poll)
    raise AssertionError(f"timed out waiting ({last!r})")


IGNORED_ERRORS = ("favicon.ico",)
REQUIRED = os.environ.get("ROOTHINKS_REQUIRE_E2E", "").strip() == "1"
CDN_HOSTS = ("https://cdn.jsdelivr.net/", "https://cdnjs.cloudflare.com/", "https://cdn.plot.ly/")


def js_errors(drv):
    errs = drv.execute_script("return Array.isArray(window.__rtErrors) ? window.__rtErrors.slice() : null")
    if errs is None:  # 收集器沒裝上時「沒有錯誤」是假的；直接讓測試失敗
        raise AssertionError("JS 錯誤收集器（window.__rtErrors）不在頁面上：e2e_server 沒有把它插進 <head>")
    return [e for e in errs if not any(i in e for i in IGNORED_ERRORS)]


def cdn_blocked(drv):
    """本頁載入失敗的 CDN 資源（只看收集器記到的 resource 錯誤）。"""
    errs = drv.execute_script("return Array.isArray(window.__rtErrors) ? window.__rtErrors.slice() : []") or []
    return [e for e in errs if e.startswith("resource: ") and e[len("resource: "):].startswith(CDN_HOSTS)]


def local_cdn_gap(drv):
    """不是必跑模式、而且 CDN 資源載不到時，回傳說明文字（呼叫端據此跳過依賴 CDN 的檢查）；否則 None。"""
    if REQUIRED:
        return None
    blocked = cdn_blocked(drv)
    if not blocked:
        return None
    return (f"這台機器載不到 CDN（{len(blocked)} 個資源，例如 {blocked[0][len('resource: '):]}），"
            "Bootstrap 不在時版面、axe、JS 錯誤都不代表真實畫面；CI（ROOTHINKS_REQUIRE_E2E=1）判定這幾項")


def assert_no_js_errors(drv, where=""):
    """流程測試結尾用：沒有 JS 錯誤。本機 CDN 被擋（非必跑模式）時改發警告，不把 CDN 造成的錯誤算進來。"""
    errs = js_errors(drv)
    gap = local_cdn_gap(drv)
    if gap:
        import warnings
        warnings.warn(f"{where} JS 錯誤檢查未判定：{gap}", stacklevel=2)
        return
    assert not errs, f"{where} 有 JS 錯誤：{errs[:5]}"


def axe_source():
    path = os.environ.get("ROOTHINKS_AXE_JS", "").strip()
    if not path or not Path(path).exists():
        return None
    return Path(path).read_text(encoding="utf-8")


AXE_WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']


def run_axe(drv, context=None, rules=None):
    """回傳 critical/serious 違規清單（id、impact、說明、前幾個節點）。沒有 axe 時回傳 None。
    預設跑 WCAG 2.0／2.1／2.2 A＋AA 的 tag（v1.3 起含 wcag22aa，和審查 r3b 的指令相同）；
    rules 給一串 rule id 時只跑那幾條（例如 best-practice 的 aria-dialog-name、label-title-only）。"""
    src = axe_source()
    if src is None:
        return None
    drv.execute_script(src)
    run_only = ({"type": "rule", "values": list(rules)} if rules
                else {"type": "tag", "values": AXE_WCAG_TAGS})
    res = drv.execute_async_script(
        "var done = arguments[arguments.length-1];"
        "axe.run(arguments[0] || document, {runOnly: arguments[1],"
        " resultTypes: ['violations']}).then(function(r){done(JSON.stringify(r.violations));})"
        ".catch(function(e){done(JSON.stringify([{id:'axe-error', impact:'critical', help:String(e), nodes:[]}]));});",
        context, run_only)
    out = []
    for v in json.loads(res):
        if v.get("impact") in ("critical", "serious"):
            out.append({"id": v["id"], "impact": v["impact"], "help": v.get("help"),
                        "nodes": [n.get("target") for n in v.get("nodes", [])[:5]]})
    return out


def emulate_width(drv, width):
    """窄螢幕檢查用的寬度。Chrome（CI）能把可視區設成真的 390 px，直接回傳 innerWidth。
    WebKitGTK 視窗最窄約 447 px：這時頁面的 media query 已經是窄螢幕版（< 768），再把 <html> 限制在 width px，
    讓「控制項有沒有超出 390 px」照樣量得到（CSS 寬度模擬；最後判定以 CI 的真 390 為準）。"""
    inner = drv.execute_script("return window.innerWidth")
    if inner <= width + 1:
        return inner
    drv.execute_script(
        "var s = document.getElementById('__rt_emulated_width') || document.createElement('style');"
        "s.id = '__rt_emulated_width';"
        "s.textContent = 'html{max-width:' + arguments[0] + 'px !important;}';"
        "document.head.appendChild(s); window.dispatchEvent(new Event('resize'));", width)
    return width


KEY_CONTROL_JS = """
var sels = arguments[0], W = arguments[1], H = window.innerHeight, out = [];
function name(el) {
  return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
    (el.getAttribute('aria-label') ? '[' + el.getAttribute('aria-label') + ']' : '') +
    ((el.innerText || el.value || '').trim() ? ' "' + (el.innerText || el.value).trim().slice(0, 20) + '"' : '');
}
sels.forEach(function (sel) {
  var els = Array.prototype.filter.call(document.querySelectorAll(sel), function (e) {
    var cs = getComputedStyle(e);
    return e.getClientRects().length && cs.visibility !== 'hidden' && cs.display !== 'none';
  });
  if (!els.length) { out.push(sel + '：找不到看得見的元素'); return; }
  els.slice(0, 4).forEach(function (el) {
    // 只做「使用者自己捲得到」的捲動：overflow 為 auto／scroll 的外層、以及整頁的上下捲動。
    // 不用 scrollIntoView：它連 overflow:hidden 的容器都會捲，會把「使用者捲不到」的問題藏起來。
    for (var p = el.parentElement; p && p !== document.documentElement; p = p.parentElement) {
      var ps = getComputedStyle(p), rr = el.getBoundingClientRect(), pr = p.getBoundingClientRect();
      if (/auto|scroll/.test(ps.overflowY)) p.scrollTop += (rr.top - pr.top) - Math.max(0, (pr.height - rr.height) / 2);
      if (/auto|scroll/.test(ps.overflowX)) p.scrollLeft += (rr.left - pr.left) - Math.max(0, (pr.width - rr.width) / 2);
    }
    var rr0 = el.getBoundingClientRect();
    // behavior instant：Bootstrap 在 :root 開了平滑捲動，不指定的話量到的是捲動前的位置。
    window.scrollBy({top: rr0.top - Math.max(0, (H - rr0.height) / 2), left: 0, behavior: 'instant'});
    var r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) { out.push(name(el) + '：大小是 0'); return; }
    if (r.left < -1 || r.right > W + 1) {
      out.push(name(el) + '：超出畫面寬度 ' + W + '（left=' + Math.round(r.left) + ', right=' + Math.round(r.right) + '）');
      return;
    }
    for (var a = el.parentElement; a && a !== document.documentElement; a = a.parentElement) {
      var cs = getComputedStyle(a);
      if (cs.overflowX === 'visible' && cs.overflowY === 'visible') continue;
      var ar = a.getBoundingClientRect();
      var cx = cs.overflowX !== 'visible' && (r.left < ar.left - 1 || r.right > ar.right + 1);
      var cy = cs.overflowY !== 'visible' && (r.top < ar.top - 1 || r.bottom > ar.bottom + 1);
      if (cx || cy) { out.push(name(el) + '：被外層 ' + name(a) + ' 裁掉（捲不到）'); return; }
    }
    var x = (Math.max(r.left, 0) + Math.min(r.right, W)) / 2, y = (Math.max(r.top, 0) + Math.min(r.bottom, H)) / 2;
    var hit = document.elementFromPoint(x, y);
    var ok = hit && (hit === el || el.contains(hit) || (hit.tagName === 'LABEL' && hit.control === el));
    if (!ok) out.push(name(el) + '：中心點被 ' + (hit ? name(hit) : '（畫面外）') + ' 蓋住');
  });
});
window.scrollTo({top: 0, left: 0, behavior: 'instant'});
return out;
"""


def key_controls_problems(drv, selectors, width=None):
    """主要控制項是否「真的點得到」：在可視區寬度內、沒被 overflow 隱藏的外層裁掉、中心點沒被別的東西蓋住。
    只看 document.scrollWidth 抓不到「側欄在 overflow:hidden 的容器外」這種問題（審查 r3a H2／M1）。"""
    w = width or drv.execute_script("return window.innerWidth")
    return drv.execute_script(KEY_CONTROL_JS, list(selectors), w)


def no_horizontal_scroll(drv):
    return drv.execute_script(
        "return document.documentElement.scrollWidth <= window.innerWidth + 1")


def screenshot(drv, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    drv.save_screenshot(str(path))
