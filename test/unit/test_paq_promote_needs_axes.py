# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_paq_promote_needs_axes.py
# 建立時間: 2026-12-19；版本: v1.0（Fix 8／Round 3 審查 e M1）
# 目的: 空的（或不完整的）研究構想不能「定案並轉成正式研究」。轉正會把分類軸固定且不能復原；
#       空的分類軸轉正後「定題目」永遠不會完成。後端是把關點：缺什麼就回 400 並列出來，
#       原構想不得被鎖成唯讀、也不得長出正式研究。
# 讀寫: 只在 tmp_path（sqlite）；不呼叫任何模型。
# 驗證: python -m pytest test/unit/test_paq_promote_needs_axes.py -q
import pytest

PID = "PROMAX"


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
        db.session.add(Project(project_id=PID, name="Promote axes", status="temp"))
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


def _state(client):
    from app.models import Project
    with client.app.app_context():
        base = Project.query.filter_by(project_id=PID).first()
        formal = Project.query.filter_by(project_id=f"{PID}-p").first()
        return base.status, formal


def test_empty_idea_cannot_be_promoted_and_stays_editable(client):
    r = client.post("/api/paq/promote", json={"pid": PID, "final_topic": "空的構想"})
    body = r.get_json() or {}
    assert r.status_code == 400, f"空的研究構想被轉成正式研究了（{r.status_code}）：{body}"
    assert body.get("success") is False and body.get("code") == "incomplete", body
    texts = [m["text"] for m in body.get("missing") or []]
    assert len(texts) == 6, f"應該列出三個軸各缺名稱與標籤，實際：{texts}"
    assert "X 軸還沒有名稱" in texts and "Z 軸還沒有任何分類標籤" in texts, texts
    status, formal = _state(client)
    assert status == "temp", "被擋下的轉正不得把原構想鎖成唯讀"
    assert formal is None, "被擋下的轉正不得建立正式研究"


def test_axis_without_tags_cannot_be_promoted(client):
    saved = client.post("/api/paq/save_taxonomy", json={"pid": PID, "labels": {"x": "方法", "y": "對象", "z": "結果"},
                                                         "tags": {"x": ["m1"], "y": ["o1"], "z": ["  "]}})
    assert saved.status_code == 200
    r = client.post("/api/paq/promote", json={"pid": PID, "final_topic": "缺一軸標籤"})
    body = r.get_json() or {}
    assert r.status_code == 400, f"Z 軸沒有標籤也被轉正了：{body}"
    assert [m["text"] for m in body["missing"]] == ["Z 軸還沒有任何分類標籤"], body["missing"]
    assert _state(client) == ("temp", None)


def test_complete_axes_can_be_promoted(client):
    saved = client.post("/api/paq/save_taxonomy", json={"pid": PID, "labels": {"x": "方法", "y": "對象", "z": "結果"},
                                                         "tags": {"x": ["m1"], "y": ["o1"], "z": ["r1"]}})
    assert saved.status_code == 200
    r = client.post("/api/paq/promote", json={"pid": PID, "final_topic": "完整的構想"})
    assert r.status_code == 200 and r.get_json()["success"], r.get_data(as_text=True)
    status, formal = _state(client)
    assert status == "readonly" and formal is not None


def test_readiness_rules_treat_bad_types_as_missing():
    from app.core_pro.paq.promote_readiness import promote_missing_items
    assert len(promote_missing_items(None, "x")) == 6
    assert promote_missing_items({"x": "a", "y": "b", "z": "c"}, {"x": ["1"], "y": ["2"], "z": ["3"]}) == []
    assert [m["field"] for m in promote_missing_items({"x": "a", "y": "b", "z": "c"},
                                                      {"x": "1", "y": ["2"], "z": ["3"]})] == ["tags"]
