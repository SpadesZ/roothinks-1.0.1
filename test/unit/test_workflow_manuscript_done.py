# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_workflow_manuscript_done.py
# 建立時間: 2026-12-19；版本: v1.0（Fix 8／Round 3 審查 e M2）
# 目的: 首頁卡片與導覽列的「寫論文 · 完成」不能在存過一次全文後就出現。
#       完成＝這個研究的每一章都由作者回報完成度 100%（章節完成度是作者自己填的數字，NOTE-036）；
#       否則有草稿就是「進行中」。經真的 /api/project/workflow 路由檢查（呼叫端要把章節完成度傳進去）。
# 讀寫: 只在 tmp_path（sqlite＋合成的全文稿檔）；不呼叫任何模型。
# 驗證: python -m pytest test/unit/test_workflow_manuscript_done.py -q
import pytest

PID = "WFDONE-p"


@pytest.fixture()
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    (tmp_path / "locks").mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    from app import create_app, db
    from app.models import Project, User, WorkspaceMember

    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'wf.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'm.db'}"}})
    with app.app_context():
        db.create_all()
        u = User(username="owner", email="owner@test.local", system_role="user")
        u.set_password("password123")
        db.session.add(u)
        db.session.flush()
        db.session.add(Project(project_id=PID, name="Manuscript done", status="formal"))
        db.session.add(WorkspaceMember(user_id=u.id, pid=PID, role="owner"))
        db.session.commit()
    paper = tmp_path / PID / "manuscript" / "paper"
    paper.mkdir(parents=True)
    (paper / "full_v0.1.json").write_text('{"text": "synthetic draft"}', encoding="utf-8")
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "owner@test.local", "password": "password123"}).status_code == 200
    c.app = app
    yield c
    with app.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


def _manuscript(client, batch=False):
    if batch:
        r = client.get(f"/api/project/workflow?pids={PID}")
        return r.get_json()["projects"][PID]["modules"]["manuscript"]
    r = client.get(f"/api/project/workflow/{PID}")
    assert r.status_code == 200, r.get_data(as_text=True)
    return r.get_json()["modules"]["manuscript"]


def _set_sections(client, values):
    from app import db
    from app.core_pro.manuscript.model_section import ManuSectionConfig, ManuSectionProgress
    with client.app.app_context():
        for i, (key, pct) in enumerate(values.items()):
            db.session.add(ManuSectionConfig(pid=PID, section_key=key, section_name=key.title(), order_index=(i + 1) * 10))
            if pct is not None:
                db.session.add(ManuSectionProgress(pid=PID, section_key=key, progress_percent=pct))
        db.session.commit()


@pytest.mark.parametrize("batch", [False, True])
def test_one_saved_full_text_is_in_progress_not_complete(client, batch):
    mod = _manuscript(client, batch)
    assert mod["status"] == "working", f"只存過一次全文就顯示「寫論文 · {mod['status']}」：{mod}"


def test_some_sections_unfinished_is_still_in_progress(client):
    _set_sections(client, {"introduction": 100, "method": 40, "results": None})
    mod = _manuscript(client)
    assert mod["status"] == "working", mod
    assert "1/3" in mod["detail"], f"進度說明沒有寫幾章回報完成：{mod['detail']!r}"


def test_all_sections_reported_done_is_complete(client):
    _set_sections(client, {"introduction": 100, "method": 100, "results": 100})
    mod = _manuscript(client)
    assert mod["status"] == "complete", mod
    assert _manuscript(client, batch=True)["status"] == "complete"


def test_pure_builder_without_progress_never_says_complete(tmp_path):
    from app.core_pro.workflow_status import build_workflow_status
    paper = tmp_path / "WFP-p" / "manuscript" / "paper"
    paper.mkdir(parents=True)
    (paper / "a.json").write_text('{"text": "x"}', encoding="utf-8")
    mod = build_workflow_status(str(tmp_path), "WFP-p")["modules"]["manuscript"]
    assert mod["status"] == "working", mod
    done = build_workflow_status(str(tmp_path), "WFP-p", section_progress=[100, 100])["modules"]["manuscript"]
    assert done["status"] == "complete", done
