# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_paq_save_button_no_inline_handler.py
# 建立時間: 2026-12-22；版本: v1.0（證據檢查，docs/commercial-grade/EVIDENCE.md §RT-R3F-H1）
# 模組定位: Fix 9 新增的「儲存分類軸」按鈕不能用 inline onclick（CSP 要拿掉 'unsafe-inline' 時，inline
#           事件處理會被擋；MDN、web.dev、OWASP 都建議改成 addEventListener）。點擊要由 paq_interact.js 接上。
# 維護邊界: 只讀模板與 JS 原始碼；按鈕真的能存檔由 test/e2e/test_e2e_paq_manual_save.py 在瀏覽器裡驗證。
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _save_button_tag() -> str:
    html = (ROOT / "app" / "templates" / "paq.html").read_text(encoding="utf-8")
    match = re.search(r"<button\b[^>]*\bid=\"btn-tax-save\"[^>]*>", html)
    assert match, "paq.html 找不到「儲存分類軸」按鈕（#btn-tax-save）"
    return match.group(0)


def test_save_button_has_no_inline_event_handler():
    tag = _save_button_tag()
    assert not re.search(r"\son[a-z]+\s*=", tag), f"「儲存分類軸」按鈕用了 inline 事件處理：{tag}"


def test_save_button_click_is_wired_in_script():
    js = (ROOT / "app" / "static" / "js" / "paq_interact.js").read_text(encoding="utf-8")
    assert re.search(
        r"getElementById\('btn-tax-save'\)\s*(\?\.)?\s*\.?addEventListener\('click',\s*saveManualTaxonomy\)", js
    ), "paq_interact.js 沒有用 addEventListener 把「儲存分類軸」接到 saveManualTaxonomy"
