# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_paper_parse_state.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Fix 6／審查 r3c M2）
# 目的: 剛上傳、還沒按「文獻解析」的 PDF 在 Study 側欄與文獻庫都要說「尚未解析」，不能說「處理中」或「全文」。
#   - paper_parse_state：not_parsed／processing／failed／ready 四種狀態的判定（含停住的 analyzing 算失敗）。
#   - /api/study/paper_list 回傳 parse_state；舊版兩篇（已上傳未解析、真的在解析）回應一模一樣（status=pending、
#     is_ready=false），前端只能都說「處理中」。
#   - /api/literature/library 有連結 PDF 的列帶 paper_parse_state。
# 邊界: 只在 tmp_path；假資料、不跑解析、不呼叫 LLM。前端怎麼顯示由 test/js/test_paper_parse_state_ui.cjs 驗。
# 驗證: python -m pytest test/unit/test_paper_parse_state.py -q
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

PID = "PARSEST-p"


def _paper(root, paper_id, *, full_text=False, raw=False):
    base = Path(root) / PID / "literature" / "papers" / paper_id
    (base / "00_origins").mkdir(parents=True)
    (base / "00_origins" / "metadata.json").write_text(json.dumps({"original_filename": f"{paper_id}.pdf"}))
    if raw:
        (base / "03_recognizes").mkdir()
        (base / "03_recognizes" / "p1_raw.json").write_text("{}")
    if full_text:
        fusion = base / "05_interprets" / "fusion"
        fusion.mkdir(parents=True)
        (fusion / "full_text.json").write_text(json.dumps({"content": []}))
    return str(base)


def test_parse_state_rules(tmp_path, monkeypatch):
    from app.core_pro.paper_parse_state import paper_parse_state

    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    root = tmp_path
    uploaded = _paper(root, "up1")
    assert paper_parse_state(uploaded, None) == "not_parsed"
    assert paper_parse_state(uploaded, "pending") == "not_parsed"
    assert paper_parse_state(uploaded, "failed") == "failed"
    assert paper_parse_state(uploaded, "analyzing", datetime.utcnow(), PID) == "processing"
    # 停住的解析（10 分鐘以上沒更新、沒有執行中的鎖）不能一直說「解析中」：步驟 4 也標失敗。
    old = datetime.utcnow() - timedelta(hours=2)
    assert paper_parse_state(uploaded, "analyzing", old, PID) == "failed"
    lock = tmp_path / "locks" / f"literature_active_{PID}.lock"
    lock.parent.mkdir()
    lock.write_text("x")
    os.utime(lock, (time.time(), time.time()))
    assert paper_parse_state(uploaded, "analyzing", old, PID) == "processing"
    assert paper_parse_state(_paper(root, "mid", raw=True), "pending") == "processing"
    assert paper_parse_state(_paper(root, "done", full_text=True), "failed") == "ready"


@pytest.fixture()
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    from app import create_app, db
    from app.models import Paper, Project, User, WorkspaceMember

    application = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                              "RATELIMIT_ENABLED": False,
                              "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'app.db'}",
                              "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'manu.db'}"}})
    application.config["WTF_CSRF_CHECK_DEFAULT"] = False
    from app.core_pro.literature import literature_routes as lit_routes

    monkeypatch.setattr(lit_routes, "DATA_ROOT", str(tmp_path), raising=False)
    monkeypatch.setattr(lit_routes, "literature_library_service", None, raising=False)
    _paper(tmp_path, "UPLOADED1")
    _paper(tmp_path, "RUNNING1")
    _paper(tmp_path, "FAILED1")
    _paper(tmp_path, "READY1", full_text=True)
    with application.app_context():
        db.create_all()
        db.session.add(Project(project_id=PID, name="Parse state", status="formal"))
        user = User(username="owner", email="owner@parse.local", system_role="user")
        user.set_password("password123")
        db.session.add(user)
        db.session.flush()
        db.session.add(WorkspaceMember(user_id=user.id, pid=PID, role="owner"))
        for paper_id, status in (("UPLOADED1", Paper.STATUS_PENDING), ("RUNNING1", Paper.STATUS_ANALYZING),
                                 ("FAILED1", Paper.STATUS_FAILED), ("READY1", Paper.STATUS_GOLD_READY)):
            db.session.add(Paper(paper_id=paper_id, pid=PID, title=paper_id, interpretation_status=status,
                                 updated_at=datetime.utcnow()))
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


def _login(app):
    client = app.test_client()
    resp = client.post("/api/auth/login", json={"email": "owner@parse.local", "password": "password123"})
    assert resp.status_code == 200, resp.get_data(as_text=True)
    return client


def test_study_paper_list_tells_uploaded_from_running(app):
    res = _login(app).get(f"/api/study/paper_list/{PID}")
    assert res.status_code == 200, res.get_data(as_text=True)
    states = {p["paper_id"]: p.get("parse_state") for p in res.json["papers"]}
    assert states == {"UPLOADED1": "not_parsed", "RUNNING1": "processing", "FAILED1": "failed", "READY1": "ready"}


def test_library_rows_carry_the_parse_state_of_their_pdf(app, tmp_path):
    from app.services.literature_library import LiteratureLibrary

    lib = LiteratureLibrary(str(tmp_path))
    lib.merge_candidates(PID, [{"title": "Uploaded only", "doi": "10.1/up"}, {"title": "Parsed", "doi": "10.1/ok"},
                               {"title": "No PDF", "doi": "10.1/none"}])
    for eid, entry in lib.load(PID)["entries"].items():
        paper_id = {"Uploaded only": "UPLOADED1", "Parsed": "READY1"}.get(entry["title"])
        if paper_id:
            lib.update_entry(PID, eid, {"paper_id": paper_id}, actor="owner@parse.local", base_rev=0)
    res = _login(app).get(f"/api/literature/library?pid={PID}")
    assert res.status_code == 200, res.get_data(as_text=True)
    rows = {e["title"]: e for e in res.json["entries"]}
    assert rows["Uploaded only"].get("paper_parse_state") == "not_parsed"
    assert rows["Parsed"].get("paper_parse_state") == "ready"
    assert "paper_parse_state" not in rows["No PDF"]
