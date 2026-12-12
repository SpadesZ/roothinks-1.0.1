# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_r3b_plain_words.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 5／審查 r3b L3、L6）
# 目的: 審查 r3b 看到的內部代碼外露與登入頁的死連結不再出現：
#   - L3：上傳成功不再說「文件 ID: <id>」；比較表保存不再說「矩陣已保存 (mx_…)」；Dashboard 正式研究卡片的按鈕不是英文 Manuscript；
#     引用建議不顯示「score 0.551 · synthetic0」；存檔時間不是瀏覽器預設的英文「1:13:14 PM」；設定頁的 CPU／同時解析篇數選項不是英文。
#   - L6：沒登入的登入頁不顯示「1 定題目…5 投稿」研究步驟（按了只會被導回登入）。
# 讀寫: 只讀 static 原始碼；L6 用 tmp_path 的 sqlite 啟動 app。
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
JS = ROOT / "app" / "static" / "js"


@pytest.mark.parametrize("path,leak", [
    ("literature_app.js", "文件 ID: ${data.paper_id}"),
    ("study_core.js", "矩陣已保存 (${res.matrix_id})"),
    ("study_matrix_view.js", "矩陣已保存 (${res.matrix_id})"),
    ("dashboard.js", "</i> Manuscript"),
    ("manuscript_citation.js", "score ${Number(s.score || 0).toFixed(3)} · ${esc(s.paper_id)}"),
    ("manuscript_soed.js", "new Date().toLocaleTimeString()"),
])
def test_user_messages_do_not_show_internal_ids_or_english_labels(path, leak):
    assert leak not in (JS / path).read_text(encoding="utf-8"), f"{path} 仍對使用者顯示 {leak!r}"


def test_login_page_does_not_offer_the_research_steps(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path))
    from app import create_app, db
    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'a.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'm.db'}"}})
    with app.app_context():
        db.create_all()
    try:
        html = app.test_client().get("/auth/login").get_data(as_text=True)
        assert "rt-steps" not in html and "1 定題目" not in html, "沒登入的登入頁仍顯示研究步驟連結"
    finally:
        with app.app_context():
            db.session.remove()
            for eng in db.engines.values():
                eng.dispose()


def test_setup_cpu_and_parse_choices_are_in_plain_chinese():
    from app.llm_service import llm_routes
    labels = [c["label"] for c in llm_routes._cpu_choices()] + [c["label"] for c in llm_routes._worker_choices()]
    english = [l for l in labels if any(w in l for w in ("Auto", "cores", "worker", "use all"))]
    assert not english, f"設定頁的選項仍是英文：{english[:4]}"
    html = (ROOT / "app" / "templates" / "lava_setup.html").read_text(encoding="utf-8")
    assert "1 worker" not in html, "設定頁的預設選項仍是 1 worker"
