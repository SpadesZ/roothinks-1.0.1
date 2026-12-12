# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_own_project_fallback.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 review a M2）
# 子系統定位:
#   「沒帶 pid」時各模組要落在哪個專案、以及權限頁怎麼說明的行為契約。
# 主要責任:
#   1. 新帳號（沒有任何專案）點「讀文獻」「寫論文」不可以落在別人的專案，也不可以看到別人的 pid。
#   2. 有自己專案的帳號，沒帶 pid 時落在**自己**最新的正式專案，不是全站最新的。
#   3. 不存在的專案給 404 說明頁；存在但不是成員給「不是成員」說明，不替使用者編造「限定編輯」角色。
#   4. 真的是限定編輯時，仍說明是限定編輯（原本的說明保留）。
# 明確不負責:
#   - 不驗 AUTH_MODE=none（開發／測試）的舊行為；那裡沒有「別人」。
#   - 不驗 literature_listen.py：它目前沒有被任何 Blueprint 註冊（死碼），只同步改了 fallback。
# 讀寫或持久化位置:
#   只在 tmp_path（sqlite）；不碰真實 data/。
# 不變量:
#   AUTH_MODE 必須是 session；其他模式下成員資格不參與判斷，斷言會假綠。
# 驗證:
#   python -m pytest test/unit/test_own_project_fallback.py -q
# ---------------------------------------------------------------------------
import sys
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest

OTHER_PID = "OTHERNEWEST-p"   # 別人的、全站最新的正式專案
MINE_PID = "MINEOLDER-p"      # 自己的、比較舊的正式專案
SCOPED_PID = "SCOPED-p"       # 自己只是限定編輯的專案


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
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'fb.db'}",
        "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'fb_manu.db'}"},
        "SERVER_NAME": None,
    })
    application.config["WTF_CSRF_CHECK_DEFAULT"] = False

    from app.models import Project, User, WorkspaceMember

    now = datetime.utcnow()
    with application.app_context():
        db.create_all()
        users = {}
        for name in ("alice", "newbie", "carol"):
            u = User(username=name, email=f"{name}@test.local", system_role="user")
            u.set_password("password123")
            db.session.add(u)
            db.session.flush()
            users[name] = u.id
        db.session.add(Project(project_id=MINE_PID, name="Mine", status="formal",
                               created_at=now - timedelta(days=3)))
        db.session.add(Project(project_id=SCOPED_PID, name="Scoped", status="formal",
                               created_at=now - timedelta(days=2)))
        db.session.add(Project(project_id=OTHER_PID, name="Other", status="formal",
                               created_at=now - timedelta(days=1)))
        # alice：OTHER 的 owner。carol：MINE 的 owner、SCOPED 的限定編輯。newbie：什麼都沒有。
        db.session.add(WorkspaceMember(user_id=users["alice"], pid=OTHER_PID, role="owner"))
        db.session.add(WorkspaceMember(user_id=users["carol"], pid=MINE_PID, role="owner"))
        db.session.add(WorkspaceMember(user_id=users["carol"], pid=SCOPED_PID, role="coauthor"))
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        for eng in db.engines.values():
            eng.dispose()


def _client_as(app, name):
    c = app.test_client()
    resp = c.post("/api/auth/login", json={"email": f"{name}@test.local", "password": "password123"})
    assert resp.status_code == 200, resp.get_data(as_text=True)
    return c


def _html(resp):
    return resp.get_data(as_text=True)


def test_new_member_study_does_not_land_on_someone_elses_project(app):
    c = _client_as(app, "newbie")
    resp = c.get("/study", headers={"Accept": "text/html"})
    location = resp.headers.get("Location", "")
    assert OTHER_PID not in location, f"新帳號點「讀文獻」被導到別人的專案：{location}"
    assert resp.status_code in (301, 302, 303) and location.rstrip("/") in ("", "http://localhost"), location


def test_new_member_manuscript_gets_no_project_page(app):
    c = _client_as(app, "newbie")
    resp = c.get("/manuscript/", headers={"Accept": "text/html"})
    body = _html(resp)
    assert OTHER_PID not in body, "新帳號點「寫論文」看到了別人的專案 pid"
    assert "限定編輯" not in body, "新帳號被說成是限定編輯"
    assert resp.status_code == 200
    assert "還沒有可以開啟的研究" in body


def test_fallback_uses_own_newest_project_not_global_newest(app):
    c = _client_as(app, "carol")
    resp = c.get("/study", headers={"Accept": "text/html"})
    location = resp.headers.get("Location", "")
    # carol 在 SCOPED 只是限定編輯（不能進讀文獻），所以要落在 MINE，不是 OTHER，也不是 SCOPED。
    assert MINE_PID in location, f"沒帶 pid 時落錯專案：{location}"
    resp = c.get("/manuscript/", headers={"Accept": "text/html"})
    body = _html(resp)
    assert OTHER_PID not in body
    # 寫論文允許限定編輯：自己最新的是 SCOPED。
    assert SCOPED_PID in body


def test_unknown_project_is_not_found_and_claims_no_role(app):
    c = _client_as(app, "newbie")
    for path in ("/study/project/DOESNOTEXIST", "/literature?pid=DOESNOTEXIST"):
        resp = c.get(path, headers={"Accept": "text/html"})
        body = _html(resp)
        assert "限定編輯" not in body, f"{path}：不存在的專案卻說使用者是限定編輯"
        assert resp.status_code == 404, f"{path}：不存在的專案應回 404，實際 {resp.status_code}"


def test_existing_project_non_member_is_told_not_member(app):
    c = _client_as(app, "newbie")
    resp = c.get(f"/study/project/{OTHER_PID}", headers={"Accept": "text/html"})
    body = _html(resp)
    assert resp.status_code == 403
    assert "限定編輯" not in body, "不是成員的人被說成是限定編輯"
    assert "不是這個研究的成員" in body


def test_section_scoped_member_still_told_role(app):
    c = _client_as(app, "carol")
    resp = c.get(f"/study/project/{SCOPED_PID}", headers={"Accept": "text/html"})
    assert resp.status_code == 403
    assert "限定編輯" in _html(resp)

