# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_paq_fresh_preview.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U6）
# 模組定位: PAQ「全新生成」不得在使用者看到結果之前覆蓋手動修改的回歸測試（走真實 HTTP）。
# 主要責任:
#   1. task_1paqswot 帶 input_data.preview=true：回傳 AI 結果，但 PaqSurvey 與 taxonomy_v1.json 都不變。
#   2. 沒帶 preview（舊用戶端）：照舊存檔（相容）。
#   3. 前端：paq_interact.js 的全新生成走 preview，並提供「採用／捨棄／再試一次」，不再用原生 confirm。
# 維護邊界: LLM 一律換成假的；資料全部在 tmp_path。
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PID = "PAQPRV-p"
USER_EDIT = {"axis_labels": {"x": "My X", "y": "My Y", "z": "My Z"},
             "axis_tags": {"x": ["mine-x"], "y": ["mine-y"], "z": ["mine-z"]}}
AI = {"axis_labels": {"x": "AI X", "y": "AI Y", "z": "AI Z"},
      "axis_tags": {"x": ["ai-x"], "y": ["ai-y"], "z": ["ai-z"]}}


@pytest.fixture()
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    (tmp_path / "locks").mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    from app import create_app, db
    from app.llm_service.matching_tasks import task_1paqswot
    from app.models import PaqSurvey, Project, User, WorkspaceMember

    monkeypatch.setattr(task_1paqswot, "execute_paq_taxonomy", lambda ctx, mode="fresh", user_edits=None: (True, AI))
    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'paq.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'm.db'}"}})
    with app.app_context():
        db.create_all()
        u = User(username="owner", email="owner@test.local", system_role="user")
        u.set_password("password123")
        db.session.add(u)
        db.session.flush()
        p = Project(project_id=PID, name="PAQ preview", status="temp")
        db.session.add(p)
        db.session.flush()
        db.session.add(WorkspaceMember(user_id=u.id, pid=PID, role="owner"))
        db.session.add(PaqSurvey(project_ref_id=p.id, axis_labels=USER_EDIT["axis_labels"],
                                 axis_tags=USER_EDIT["axis_tags"]))
        db.session.commit()
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "owner@test.local", "password": "password123"}).status_code == 200
    c.app = app
    c.tmp = tmp_path
    yield c
    with app.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


def _survey(c):
    from app.models import PaqSurvey, Project

    with c.app.app_context():
        p = Project.query.filter_by(project_id=PID).first()
        s = PaqSurvey.query.filter_by(project_ref_id=p.id).first()
        return {"axis_labels": s.axis_labels, "axis_tags": s.axis_tags}


def test_fresh_preview_returns_ai_result_without_overwriting_user_edits(client):
    r = client.post("/api/paq/run_task", json={"pid": PID, "task_id": "task_1paqswot",
                                              "input_data": {"mode": "fresh", "preview": True}})
    body = r.get_json()
    assert r.status_code == 200 and body["success"] and body["data"]["axis_labels"]["x"] == "AI X"
    assert _survey(client) == USER_EDIT, "預覽就把使用者手動修改的 taxonomy 覆蓋掉了（還沒按「採用」）"
    assert not list(client.tmp.rglob("taxonomy_v1.json")), "預覽不應寫 taxonomy_v1.json"


def test_without_preview_flag_old_clients_still_persist(client):
    r = client.post("/api/paq/run_task", json={"pid": PID, "task_id": "task_1paqswot",
                                              "input_data": {"mode": "fresh"}})
    assert r.status_code == 200
    assert _survey(client)["axis_labels"]["x"] == "AI X"


def test_frontend_fresh_generation_previews_with_accept_discard_retry():
    js = (ROOT / "app/static/js/paq_interact.js").read_text(encoding="utf-8")
    assert "preview: true" in js
    for label in ("採用", "捨棄", "再試一次"):
        assert label in js, f"全新生成預覽缺少「{label}」"
