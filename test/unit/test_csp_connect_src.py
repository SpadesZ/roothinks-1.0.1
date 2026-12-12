# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_csp_connect_src.py
# 建立時間: 2026-12-12 +08:00；版本: v1.0（Round 3 review a L6）
# 目的: CSP 的 connect-src 不可以放行「任何 https／wss 主機」；只放行本站（含本站 websocket）與 Google API。
# 驗證: python -m pytest test/unit/test_csp_connect_src.py -q


def _csp(monkeypatch, tmp_path, host):
    monkeypatch.setenv("FLASK_ENV", "development")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("CONTENT_SECURITY_POLICY", raising=False)
    (tmp_path / "locks").mkdir(exist_ok=True)
    monkeypatch.setenv("LOCK_ROOT", str(tmp_path / "locks"))
    from app import create_app

    app = create_app({"TESTING": True, "AUTH_MODE": "session", "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'c.db'}",
                      "SQLALCHEMY_BINDS": {"manuscript": f"sqlite:///{tmp_path / 'm.db'}"}})
    resp = app.test_client().get("/auth/login", headers={"Host": host})
    policy = resp.headers.get("Content-Security-Policy", "")
    return dict((d.strip().split(" ", 1) + [""])[:2] for d in policy.split(";") if d.strip())


def test_connect_src_is_not_any_https_host(monkeypatch, tmp_path):
    directives = _csp(monkeypatch, tmp_path, "roothinks.example:8443")
    sources = directives["connect-src"].split()
    assert "https:" not in sources and "wss:" not in sources and "*" not in sources, sources
    assert "'self'" in sources
    assert "wss://roothinks.example:8443" in sources, "本站的 websocket（Socket.IO）沒有被放行"


def test_odd_host_header_is_not_copied_into_the_policy(monkeypatch, tmp_path):
    directives = _csp(monkeypatch, tmp_path, "evil.example;script-src")
    assert "evil.example" not in directives.get("connect-src", ""), directives
