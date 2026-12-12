# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_literature_stop.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0（Round 3 U5「長任務要能取消」）
# 模組定位: 論文解析批次按「停止」後，正在跑的那一步做完就停：不再進入下一步（AI 解讀），
#           也不處理還沒開始的篇；狀態回到「尚未處理」並寫明是使用者停止的。
# 維護邊界: 假的 CV pipeline 與 gold bridge（不跑 OCR、不呼叫 LLM）；tmp_path 資料根目錄與鎖目錄。
import threading
import time

import pytest

PID = "STOP0001-p"
PAPERS = ["paperA", "paperB"]


@pytest.fixture()
def stop_app(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    monkeypatch.setenv("LITERATURE_USE_DIRECT_THREAD", "1")
    data_root = tmp_path / "srv-data"
    data_root.mkdir()
    from app import create_app, db
    from app.models import Paper, Project, User, WorkspaceMember
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "RATELIMIT_ENABLED": False,
                      "AUTH_MODE": "session",
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'app.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'manu.db'}"}})
    from app.core_pro.literature import literature_routes
    monkeypatch.setattr(literature_routes, "DATA_ROOT", str(data_root))
    with app.app_context():
        db.create_all()
        db.session.add(Project(project_id=PID, name="stop", status="formal"))
        user = User(username="owner", email="owner@example.invalid", system_role="user")
        user.set_password("password123")
        db.session.add(user)
        db.session.flush()
        db.session.add(WorkspaceMember(user_id=user.id, pid=PID, role="owner"))
        for paper in PAPERS:
            db.session.add(Paper(paper_id=paper, pid=PID, title=paper, interpretation_status="pending"))
        db.session.commit()
        for paper in PAPERS:
            origin = literature_routes._get_literature_paper_dir(PID, paper, for_write=True)
            import os
            os.makedirs(os.path.join(origin, "00_origins"), exist_ok=True)
            with open(os.path.join(origin, "00_origins", "source.pdf"), "wb") as fh:
                fh.write(b"%PDF-1.4 synthetic")

    started, release, ocr, bridged = threading.Event(), threading.Event(), [], []

    class FakePipeline:
        def run_pipeline(self, pid, paper_id, pdf_path):
            ocr.append(paper_id)
            started.set()
            release.wait(10)

    monkeypatch.setattr(literature_routes, "get_cv_pipeline", lambda: FakePipeline())
    monkeypatch.setattr(literature_routes, "_trigger_gold_bridge", lambda pid, paper: bridged.append(paper))
    client = app.test_client()
    assert client.post("/api/auth/login", json={"email": "owner@example.invalid", "password": "password123"}).status_code == 200
    yield app, client, started, release, ocr, bridged
    release.set()
    with app.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


def _wait_unlocked(tmp_lock_root, timeout=10):
    import os
    lock = os.path.join(tmp_lock_root, f"literature_active_{PID}.lock")
    end = time.time() + timeout
    while time.time() < end and os.path.isdir(lock):
        time.sleep(0.05)
    return not os.path.isdir(lock)


def test_stop_during_parsing_skips_the_next_step_and_the_remaining_papers(stop_app, tmp_path):
    app, client, started, release, ocr, bridged = stop_app
    res = client.post("/api/literature/run_batch", json={"pid": PID, "paper_ids": PAPERS})
    assert res.status_code == 200, res.get_data(as_text=True)
    assert started.wait(10), "批次沒有開始"
    stop = client.post("/api/literature/stop_processing", json={"pid": PID})
    release.set()
    assert _wait_unlocked(str(tmp_path / "locks")), "批次沒有結束"
    assert stop.status_code == 200, f"按停止沒有作用（HTTP {stop.status_code}）"
    assert ocr == ["paperA"], f"停止後還繼續解析下一篇：{ocr}"
    assert bridged == [], f"停止後還進入 AI 解讀：{bridged}"
    from app.models import Paper
    with app.app_context():
        rows = {p.paper_id: p for p in Paper.query.filter_by(pid=PID).all()}
        for paper in PAPERS:
            assert rows[paper].interpretation_status == "pending", (paper, rows[paper].interpretation_status)
            assert "已停止" in (rows[paper].process_log or ""), rows[paper].process_log


def test_a_stop_before_a_new_batch_does_not_cancel_it(stop_app, tmp_path):
    app, client, started, release, ocr, bridged = stop_app
    assert client.post("/api/literature/stop_processing", json={"pid": PID}).status_code == 200
    time.sleep(0.02)
    release.set()
    res = client.post("/api/literature/run_batch", json={"pid": PID, "paper_ids": PAPERS})
    assert res.status_code == 200
    assert _wait_unlocked(str(tmp_path / "locks"))
    assert ocr == PAPERS and bridged == PAPERS, "舊的停止要求不應該擋住之後新排的工作"


def test_parsing_engine_that_cannot_start_marks_the_paper_failed_not_stuck(stop_app, tmp_path, monkeypatch):
    """R3b M2：CV pipeline 起不來（沒有 torch、模型載入失敗）時，論文要變成「失敗」並寫明原因。

    舊程式只 logger.error 然後 continue：資料庫停在 analyzing，畫面永遠「解析中」，
    按停止後永遠「正在停止…」，使用者看不到錯誤也沒有重試按鈕。
    """
    app, client, started, release, ocr, bridged = stop_app
    from app.core_pro.literature import literature_routes
    monkeypatch.setattr(literature_routes, "get_cv_pipeline", lambda: None)
    res = client.post("/api/literature/run_batch", json={"pid": PID, "paper_ids": PAPERS})
    assert res.status_code == 200, res.get_data(as_text=True)
    assert _wait_unlocked(str(tmp_path / "locks")), "批次沒有結束"
    assert bridged == [], "解析沒有跑卻進入了 AI 解讀"
    from app.models import Paper
    with app.app_context():
        rows = {p.paper_id: p for p in Paper.query.filter_by(pid=PID).all()}
        for paper in PAPERS:
            assert rows[paper].interpretation_status == Paper.STATUS_FAILED, (
                paper, rows[paper].interpretation_status)
            assert "重跑解析" in (rows[paper].process_log or ""), rows[paper].process_log
    status = client.get(f"/api/literature/status/{PID}").get_json()
    states = {p["paper_id"]: p.get("progress_state") for p in status["papers"]}
    assert states == {p: "failed" for p in PAPERS}, states
