# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_submit_page_honest.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 benchmark P0「Submit 不得寫 Exporter 待接線」）
# 模組定位: 投稿頁不得出現開發者用語或沒有作用的假控制項；要照實說明並指向能用的 Word 匯出。
# 維護邊界: 只渲染模板（合成使用者、tmp_path DB），不碰 data/。
import re


from test_navbar_user_words import _client, nav_app  # noqa: F401  (共用 fixture)


def test_submit_page_is_honest_and_points_to_word_export(nav_app):  # noqa: F811
    raw = _client(nav_app, "user").get("/submit?pid=SUB0001-p").get_data(as_text=True)
    html = re.sub(r"<!--.*?-->|\{#.*?#\}", "", raw, flags=re.S)   # 只看使用者看得到的內容
    for dev_words in ("Exporter", "待接線", "接線前", "exporter API"):
        assert dev_words not in html, f"投稿頁仍寫著開發者用語「{dev_words}」"
    assert "期刊版型輸出還沒有提供" in html
    assert 'id="submit-word-export"' in html and "/manuscript?pid=SUB0001-p" in html
    main = html[html.index("<main"): html.index("</main>")]
    assert "<button" not in main, "投稿頁還有看起來能按、其實沒有作用的按鈕"
    assert "disabled" not in main
    assert "js/submit_checklist.js" in html


def test_submit_without_project_shows_an_empty_state_with_next_step(nav_app):  # noqa: F811
    html = _client(nav_app, "user").get("/submit").get_data(as_text=True)
    assert "還沒有選擇研究" in html and 'href="/?status=formal"' in html
