# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_navbar_user_words.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U4/U5、benchmark P0「導覽列」「內部名稱」）
# 模組定位: 導覽列與錯誤頁的使用者面回歸護欄。
# 主要責任:
#   1. 全站只有一份導覽列（_navbar.html），五個步驟在任何寬度都有文字標籤，並載入進度腳本。
#   2. 「模型設定」只給系統管理者看；一般使用者開 /setup 得到白話的 403 頁，不是原始 JSON。
#   3. 不存在的頁面回白話 404 頁；API 路徑仍回 JSON。
# 維護邊界: 合成使用者、tmp_path 資料庫；不碰 data/。
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TPL = ROOT / "app" / "templates"


@pytest.fixture(scope="module")
def nav_app(tmp_path_factory):
    from app import create_app, db
    from app.models import Project, User, WorkspaceMember
    from app.llm_service.llm_model import LLMModel

    temp = tmp_path_factory.mktemp("navbar")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("FLASK_ENV", "development")
        patch.setattr(LLMModel, "get_db_path", staticmethod(lambda: str(temp / "llm.db")))
        app = create_app({
            "TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": False, "API_AUTH_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{temp / 'main.db'}",
            "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{temp / 'manu.db'}"},
        })
        # TESTING=True 會讓 Flask 把例外直接拋出；錯誤頁要走正式的 handler。
        app.config["PROPAGATE_EXCEPTIONS"] = False
        with app.app_context():
            db.create_all()
            ids = {}
            for name, role in (("navadmin", "admin"), ("navuser", "user")):
                user = User(username=name, email=f"{name}@example.invalid", system_role=role)
                user.set_password("synthetic-password-only")
                db.session.add(user)
                db.session.commit()
                ids[role] = user.id
            db.session.add(Project(project_id="SUB0001-p", name="合成研究", status="formal"))
            db.session.add(WorkspaceMember(user_id=ids["user"], pid="SUB0001-p", role="owner"))
            db.session.commit()
        yield app, ids
        with app.app_context():
            db.session.remove()
            for engine in db.engines.values():
                engine.dispose()


def _client(bundle, role):
    app, ids = bundle
    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(ids[role])
        session["_fresh"] = True
    return client


def test_single_navbar_is_shared_by_every_page():
    header = (TPL / "_header.html").read_text(encoding="utf-8")
    assert '<nav class="navbar' not in header, "_header.html 又內嵌了第二份導覽列"
    assert "{% include '_navbar.html' %}" in header
    assert "include '_navbar.html'" in (TPL / "manuscript_workspace.html").read_text(encoding="utf-8")


def test_steps_have_text_labels_at_every_width_and_progress_hook(nav_app):
    html = _client(nav_app, "user").get("/").get_data(as_text=True)
    for label in ("1 定題目", "2 找文獻", "3 讀文獻", "4 寫論文", "5 投稿", "我的研究"):
        assert label in html, f"導覽列缺少「{label}」"
    nav = html[html.index("<nav"): html.index("</nav>")]
    assert 'd-none d-lg-inline' not in nav, "小螢幕時步驟按鈕只剩圖示（文字被 d-none 藏起來）"
    for internal in (">PAQ<", ">Literature<", ">Study<", ">Manuscript<", ">Submit<", "LAVA", ">Dashboard<"):
        assert internal not in re.sub(r"\s+", "", nav).replace("<span>", ">").replace("</span>", "<"), internal
    assert "js/nav_progress.js" in html
    assert 'data-nav-step="literature"' in html


def test_model_settings_link_is_for_admins_only(nav_app):
    user_html = _client(nav_app, "user").get("/").get_data(as_text=True)
    admin_html = _client(nav_app, "admin").get("/").get_data(as_text=True)
    assert 'href="/setup"' not in user_html, "一般使用者看得到只有管理者能開的設定頁"
    assert 'href="/setup"' in admin_html and "模型設定" in admin_html


def test_setup_for_non_admin_is_a_plain_language_page_not_json(nav_app):
    res = _client(nav_app, "user").get("/setup", headers={"Accept": "text/html"})
    assert res.status_code == 403
    assert res.mimetype == "text/html", f"/setup 回的是 {res.mimetype}：{res.get_data(as_text=True)[:80]}"
    body = res.get_data(as_text=True)
    assert "沒有權限" in body and '"success"' not in body


def test_unknown_page_gets_a_plain_language_404_and_api_stays_json(nav_app):
    client = _client(nav_app, "user")
    res = client.get("/no-such-page-r3", headers={"Accept": "text/html"})
    assert res.status_code == 404
    body = res.get_data(as_text=True)
    assert "找不到這一頁" in body and "The requested URL was not found" not in body
    api = client.get("/api/no-such-endpoint-r3")
    assert api.status_code == 404 and api.is_json
