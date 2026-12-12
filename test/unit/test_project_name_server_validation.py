# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_project_name_server_validation.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（SAI 審查 r1 RT-SAI-03 對照時發現：F3「前端與後端都驗證」的後端缺口）
# 子系統定位:
#   研究構想（專案）建立與編輯的後端必填驗證。
# 主要責任:
#   1. 前端（dashboard.js）先 trim 再檢查專案名稱；後端必須用同一個規則：只有空白的名稱一律拒絕（400），不建立任何專案。
#   2. 編輯時把名稱改成空白也要拒絕，原本的名稱與研究題目保持不變。
#   3. 錯誤訊息是給使用者看的中文，不夾英文（U4）。
# 明確不負責:
#   - 不驗成員署名規則（_validate_members 另有測試）。
# 讀寫或持久化位置:
#   只在 tmp_path（sqlite 與專案資料夾）；不碰真實 data/。
# 驗證:
#   python -m pytest test/unit/test_project_name_server_validation.py -q
# ---------------------------------------------------------------------------
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest

PID = "NAMEVALID"


@pytest.fixture()
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    lock_root = tmp_path / "locks"
    lock_root.mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(lock_root))

    from app import create_app, db

    application = create_app({
        "TESTING": True,
        "AUTH_MODE": "session",
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'nv.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'nv_manu.db'}"},
        "SERVER_NAME": None,
    })
    application.config["WTF_CSRF_CHECK_DEFAULT"] = False

    from app.models import Project, User, WorkspaceMember

    with application.app_context():
        db.create_all()
        u = User(username="owner", email="owner@test.local", system_role="user")
        u.set_password("password123")
        db.session.add(u)
        db.session.flush()
        db.session.add(Project(project_id=PID, name="Original title", research_title="Original title"))
        db.session.add(WorkspaceMember(user_id=u.id, pid=PID, role="owner"))
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


def _client(app):
    c = app.test_client()
    resp = c.post("/api/auth/login", json={"email": "owner@test.local", "password": "password123"})
    assert resp.status_code == 200, resp.get_data(as_text=True)
    return c


def _project_count(app):
    from app.models import Project
    with app.app_context():
        return Project.query.count()


@pytest.mark.parametrize("name", ["", "   ", "\t\n", "　", "\u200b", " \u200b\ufeff \u2060"])
def test_create_rejects_blank_name_like_the_form_does(app, name):
    c = _client(app)
    before = _project_count(app)
    resp = c.post("/api/project/create", json={"name": name, "context": "背景"})
    assert resp.status_code == 400, f"只有空白的名稱 {name!r} 被後端接受：{resp.status_code} {resp.get_data(as_text=True)[:200]}"
    body = resp.get_json()
    assert body["success"] is False
    assert body["message"] == "專案名稱為必填", body["message"]
    assert _project_count(app) == before, "被拒絕的請求仍建立了專案"


def test_create_keeps_the_trimmed_name(app):
    c = _client(app)
    resp = c.post("/api/project/create", json={"name": "  My idea  "})
    assert resp.status_code == 201, resp.get_data(as_text=True)[:200]
    from app.models import Project
    with app.app_context():
        assert Project.query.filter_by(project_id=resp.get_json()["pid"]).first().name == "My idea"


@pytest.mark.parametrize("name", ["", "   "])
def test_update_rejects_blank_name_and_keeps_the_old_one(app, name):
    c = _client(app)
    resp = c.post(f"/api/project/update/{PID}", json={"name": name})
    assert resp.status_code == 400, f"編輯時把名稱改成 {name!r} 被後端接受：{resp.status_code} {resp.get_data(as_text=True)[:200]}"
    assert resp.get_json()["message"] == "專案名稱為必填"
    from app.models import Project
    with app.app_context():
        p = Project.query.filter_by(project_id=PID).first()
        assert p.name == "Original title" and p.research_title == "Original title"
