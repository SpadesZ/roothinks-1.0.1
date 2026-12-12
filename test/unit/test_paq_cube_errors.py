# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_paq_cube_errors.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 review a M4）
# 目的: 立方體生成失敗時，API 依原因回白話訊息與代碼，原始錯誤（含模型輸出片段）不回給瀏覽器；
#       轉正成功時回傳正式研究的 pid，前端才能帶使用者過去。
# 讀寫: 只在 tmp_path（sqlite）；task_2cubegen 以 monkeypatch 假造，不呼叫任何模型。
# 驗證: python -m pytest test/unit/test_paq_cube_errors.py -q
import pytest

PID = "PAQCUBE"
SECRET = "RAW-MODEL-OUTPUT-123"


@pytest.fixture()
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    (tmp_path / "locks").mkdir()
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    from app import create_app, db
    from app.models import Project, User, WorkspaceMember

    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'paq.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'm.db'}"}})
    with app.app_context():
        db.create_all()
        u = User(username="owner", email="owner@test.local", system_role="user")
        u.set_password("password123")
        db.session.add(u)
        db.session.flush()
        db.session.add(Project(project_id=PID, name="Cube errors", status="temp"))
        db.session.add(WorkspaceMember(user_id=u.id, pid=PID, role="owner"))
        db.session.commit()
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "owner@test.local", "password": "password123"}).status_code == 200
    c.app = app
    yield c
    with app.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


def _run_cube(client, monkeypatch, raw):
    from app.llm_service.matching_tasks import task_2cubegen

    monkeypatch.setattr(task_2cubegen, "execute_cube_gen", lambda ctx, tax: (False, raw))
    return client.post("/api/paq/run_task", json={"pid": PID, "task_id": "task_2cubegen", "input_data": {
        "labels": {"x": "X", "y": "Y", "z": "Z"}, "tags": {"x": ["a"], "y": ["b"], "z": ["c"]}}})


@pytest.mark.parametrize("raw,code,status,word", [
    (f"JSON Parse Failed. Raw LLM Output: {SECRET}...", "model_format", 502, "格式"),
    ("Invalid JSON: Missing 'voxels' key.", "model_format", 502, "格式"),
    (f"LLM Error: provider said {SECRET}", "provider", 502, "AI 服務"),
    ("Missing taxonomy tags. Please complete Task 1 first.", "incomplete", 400, "分類標籤"),
    (f"Process Error: {SECRET}", "internal", 500, "已記錄"),
])
def test_cube_failure_is_explained_by_cause(client, monkeypatch, raw, code, status, word):
    r = _run_cube(client, monkeypatch, raw)
    body = r.get_json()
    assert r.status_code == status, f"{code}: 狀態碼 {r.status_code}"
    assert body["success"] is False and body.get("error") == code, body
    assert word in body["message"], f"{code}: 訊息沒有說原因：{body['message']!r}"
    assert SECRET not in r.get_data(as_text=True), "原始錯誤／模型輸出被回給瀏覽器"
    assert "逾時" not in body["message"]


def test_promote_returns_formal_pid(client):
    r = client.post("/api/paq/promote", json={"pid": PID, "final_topic": "合成題目"})
    body = r.get_json()
    assert r.status_code == 200 and body["success"], body
    assert body.get("formal_pid") == f"{PID}-p", f"轉正成功卻沒有回傳正式研究的 pid：{body}"
