# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_no_dev_comments_in_html.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 review a L5）
# 目的: 樣板裡給維護者看的說明（檔案路徑、設計筆記）只能寫成 Jinja 註解 {# #}，不會送到瀏覽器；
#       HTML 註解 <!-- --> 會原樣出現在每一個回應裡（審查 r3a 在 403 頁看到整段維護契約）。
# 驗證: python -m pytest test/unit/test_no_dev_comments_in_html.py -q
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_templates_have_no_html_comments():
    offenders = []
    for p in sorted((ROOT / "app/templates").rglob("*.html")):
        text = p.read_text(encoding="utf-8")
        if "<!--" in text:
            line = text[: text.index("<!--")].count("\n") + 1
            offenders.append(f"{p.relative_to(ROOT)}:{line}")
    assert not offenders, f"這些樣板有 HTML 註解，會送到瀏覽器：{offenders}"


def test_rendered_login_page_has_no_maintenance_notes(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    (tmp_path / "locks").mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    from app import create_app, db

    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'c.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'm.db'}"}})
    with app.app_context():
        db.create_all()
    body = app.test_client().get("/auth/login").get_data(as_text=True)
    for note in ("maintenance contract", "檔案路徑", "<!--"):
        assert note not in body, f"登入頁的回應裡有維護說明：{note!r}"
    with app.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()
