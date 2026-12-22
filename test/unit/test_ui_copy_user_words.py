# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_ui_copy_user_words.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U4、benchmark P0「內部名稱換成使用者的話」）
# 模組定位: 使用者看得到的模板文字不得出現開發代號（2A/2B/2C、Flow A/B、Table 1/2、LAVA、Task n、
#           Fusor/Sectionar/Drafter、2.2A 這種章節編號、「按 F12」、Exporter）。
# 主要責任: 去掉 HTML／Jinja 註解、<script>、<style> 與 onclick 等程式屬性後，只檢查畫面文字與
#           title／placeholder／aria-label（滑鼠提示與螢幕閱讀器也會唸出來）。
# 維護邊界: 只讀模板原始碼；JS 動態文字由 e2e 截圖與 test_frontend_no_blocking_dialogs 覆蓋。
import re
from pathlib import Path

import pytest

TPL = Path(__file__).resolve().parents[2] / "app" / "templates"
PAGES = ["_navbar.html", "dashboard.html", "paq.html", "literature.html", "study.html",
         "manuscript_workspace.html", "submit.html", "lava_setup.html", "errors/page_error.html"]
BANNED = re.compile(
    r"(?<![\w-])2[ABC](?![\w-])|Flow [AB]\b|Table [12]\b|LAVA|F12|\bTask \d|Exporter|Fusor|Sectionar|Drafter"
    r"|(?<![\d.])[12]\.[1-3][A-C]?(?=\s)")


def _visible_text(html: str) -> str:
    html = re.sub(r"<!--.*?-->|\{#.*?#\}", " ", html, flags=re.S)
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S | re.I)
    html = re.sub(r"\{%.*?%\}|\{\{.*?\}\}", " ", html, flags=re.S)
    kept = []
    for tag in re.finditer(r"<[^>]+>", html):
        for _name, _q, val in re.findall(r"\b(title|placeholder|aria-label)\s*=\s*(['\"])(.*?)\2", tag.group(0)):
            kept.append(val)
    text = re.sub(r"<[^>]+>", " ", html)
    return text + "\n" + "\n".join(kept)


@pytest.mark.parametrize("page", PAGES)
def test_page_copy_has_no_internal_codes(page):
    text = _visible_text((TPL / page).read_text(encoding="utf-8"))
    hits = sorted({m.group(0) for m in BANNED.finditer(text)})
    assert not hits, f"{page} 畫面文字仍有內部代號：{hits}"


def test_study_init_failure_does_not_show_a_stack_trace():
    src = (TPL / "study.html").read_text(encoding="utf-8")
    assert "${error.stack}" not in src and "${error.message}" not in src, "初始化失敗頁把錯誤堆疊／訊息直接給使用者看"


def test_new_study_header_and_study_badge_use_plain_words():
    """Fix 9（審查 r3f L3）：PAQ 頁首已有「負責人」標籤，值不再重複寫成「未填寫負責人」；
    Study 的檢視徽章不用「尚未開啟」這種說法。"""
    js = TPL.parent / "static" / "js"
    paq = (js / "paq_project.js").read_text(encoding="utf-8")
    assert "未填寫負責人" not in paq, "PAQ 頁首顯示「負責人 未填寫負責人」"
    for src in ((TPL / "study.html").read_text(encoding="utf-8"), (js / "study_view.js").read_text(encoding="utf-8")):
        assert "尚未開啟" not in src, "Study 的徽章仍寫「尚未開啟」"
