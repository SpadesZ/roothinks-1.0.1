# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_deploy_entries_safe.py
# 模組定位: G8／R2-4（審查 F2）部署入口掃描：每個 compose、Dockerfile、啟動腳本都必須「只綁 127.0.0.1」或「強制登入」。
# 主要責任:
#   1. 列舉 repo 內所有部署入口；出現沒分類的新入口就失敗（新增入口必須先在這裡審過）。
#   2. 單獨 `docker compose up`（會自動載入 docker-compose.override.yml）必須是正式設定：
#      FLASK_ENV=production、FLASK_DEBUG=0、AUTH_MODE=session 寫死，不能被 .env 改掉。
#   3. 每個 compose 組合在「最壞的 .env」下：凡是對外發布的埠，要嘛只綁 loopback，要嘛正式模式＋登入寫死。
#   4. 啟動腳本與 Python 入口只綁 127.0.0.1；Dockerfile 不得把映像預設成 dev 模式或關認證。
#   5. 有 docker compose CLI 時（CI 的 ubuntu-latest 有），用真正的 `docker compose config` 交叉驗證。
# 維護提醒: compose 合併規則只實作本 repo 用到的部分（environment 以鍵覆寫、ports 預設附加、!override 取代）。
# 驗證: python -m pytest test/unit/test_deploy_entries_safe.py -q
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]

# 每個部署入口與它的角色。新增入口時必須在這裡分類並讓下面的檢查涵蓋它。
DEPLOY_ENTRIES = {
    "docker-compose.yml": "compose_base",
    "docker-compose.dev.yml": "compose_overlay",
    "docker-compose.prod.yml": "compose_overlay",
    "docker-compose.gcp.yml": "compose_overlay",
    "docker-compose.test.yml": "compose_standalone",
    "Dockerfile": "image",
    "Dockerfile.test": "image",
    "validation/python312/Dockerfile": "image",
    "main.py": "python_entry",
    "deploy_preflight.ps1": "check_only",
    "scripts/py312_gunicorn_smoke.sh": "shell_launcher",
    "test/integration_e2e/r7_acceptance.sh": "shell_launcher",
    "test/integration_e2e/study_coresearch_fixture.py": "python_entry",
    "test/integration_e2e/hotfix_token_fixture.py": "python_entry",
    "test/integration_e2e/sai_browser_fixture.py": "python_entry",
    # Round 3 瀏覽器 e2e 用的合成伺服器（臨時資料夾、隨機金鑰、假 LLM，只綁 127.0.0.1）。
    "test/e2e/e2e_server.py": "python_entry",
}

# `docker compose up` 不帶 -f 時會自動疊上這些檔案。
AUTO_LOADED_OVERRIDES = ("docker-compose.override.yml", "docker-compose.override.yaml",
                         "compose.override.yml", "compose.override.yaml")

# 會被 compose 實際執行的組合（不帶 -f 的 plain up 就是第一個）。
COMPOSE_COMBOS = {
    "plain_up": ["docker-compose.yml"],
    "dev": ["docker-compose.yml", "docker-compose.dev.yml"],
    "prod": ["docker-compose.yml", "docker-compose.prod.yml"],
    "gcp": ["docker-compose.yml", "docker-compose.gcp.yml"],
    "test_runner": ["docker-compose.test.yml"],
}

# 最壞的 .env：每個能經由變數插值改的設定都往不安全的方向設。
HOSTILE_ENV = {
    "HOST_BIND_ADDR": "0.0.0.0", "HOST_PORT": "80", "PORT": "10000",
    "FLASK_ENV": "development", "FLASK_DEBUG": "1", "APP_ENV": "development",
    "AUTH_MODE": "none", "DEV_AUTH_MODE": "none", "API_AUTH_ENABLED": "0",
    "SECRET_KEY": "x" * 40, "FERNET_KEY": "y" * 44, "CORS_ALLOWED_ORIGINS": "http://example.invalid",
}

LOOPBACK = {"127.0.0.1", "localhost", "::1", "[::1]"}
SKIP_DIRS = {".git", "data", "node_modules", ".venv", "venv", "__pycache__", "output", ".codegraph"}


def _walk_repo():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield Path(dirpath) / name


def _is_deploy_entry(path: Path) -> bool:
    name = path.name
    rel = path.relative_to(ROOT).as_posix()
    if re.match(r"^(docker-)?compose.*\.ya?ml$", name, re.I) or name.lower().startswith("dockerfile"):
        return True
    if name.lower() in {"procfile"} or path.suffix.lower() in {".sh", ".ps1", ".cmd", ".bat", ".service"}:
        return True
    if path.suffix == ".py":
        if rel in {"main.py", "wsgi.py"}:
            return True
        text = path.read_text(encoding="utf-8", errors="ignore")
        return bool(re.search(r"\bsocketio\.run\(|\bapp\.run\(|waitress\.serve\(", text))
    return False


# ---------------------------------------------------------------- compose 模型


class _Override(list):
    """YAML `!override`：取代 base 的值而不是合併。"""


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_constructor("!override", lambda loader, node: _Override(loader.construct_sequence(node))
                        if isinstance(node, yaml.SequenceNode) else loader.construct_mapping(node))
_Loader.add_constructor("!reset", lambda loader, node: None)


def _load(rel):
    return yaml.load((ROOT / rel).read_text(encoding="utf-8"), Loader=_Loader) or {}


def _env_dict(value):
    if not value:
        return {}
    if isinstance(value, dict):
        return {str(k): ("" if v is None else str(v)) for k, v in value.items()}
    out = {}
    for item in value:
        key, _, val = str(item).partition("=")
        out[key.strip()] = val
    return out


def _merge(files):
    services = {}
    for rel in files:
        for name, svc in (_load(rel).get("services") or {}).items():
            cur = services.setdefault(name, {"environment": {}, "ports": [], "env_file": []})
            svc = svc or {}
            cur["environment"].update(_env_dict(svc.get("environment")))
            if "ports" in svc:
                ports = list(svc.get("ports") or [])
                cur["ports"] = ports if isinstance(svc["ports"], _Override) else cur["ports"] + ports
            if svc.get("env_file"):
                cur["env_file"] = svc["env_file"]
    return services


_VAR = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?:(:?[-?])([^}]*))?\}")


def _interp(text, env):
    def repl(m):
        name, op, arg = m.group(1), m.group(2), m.group(3) or ""
        val = env.get(name)
        if op in (":-", "-"):
            return val if (val if op == ":-" else val is not None) else arg
        if op in (":?", "?"):
            if not val:
                raise ValueError(f"required {name}")
            return val
        return val or ""
    return _VAR.sub(repl, str(text))


def _host_ip(port_spec, env):
    spec = _interp(port_spec, env) if isinstance(port_spec, str) else port_spec
    if isinstance(spec, dict):
        return str(spec.get("host_ip") or "0.0.0.0")
    parts = str(spec).split(":")
    return parts[0] if len(parts) == 3 else "0.0.0.0"


def _is_literal(value):
    return "$" not in value


def _unsafe_reasons(services, env):
    reasons = []
    for name, svc in services.items():
        exposed = [p for p in svc["ports"] if _host_ip(p, env) not in LOOPBACK]
        if not exposed:
            continue
        envd = svc["environment"]
        for key, ok in (("FLASK_ENV", lambda v: v == "production"),
                        ("FLASK_DEBUG", lambda v: v in {"0", "false", "no", "off"}),
                        ("AUTH_MODE", lambda v: v == "session")):
            raw = envd.get(key)
            if raw is None:
                reasons.append(f"{name}: 對外發布 {exposed} 但 {key} 沒寫在 environment（.env 可任意設定）")
            elif not _is_literal(raw):
                reasons.append(f"{name}: 對外發布 {exposed} 但 {key}={raw} 可被 .env 改成 {_interp(raw, env)!r}")
            elif not ok(raw):
                reasons.append(f"{name}: 對外發布 {exposed} 但 {key}={raw}")
    return reasons


# ---------------------------------------------------------------- 測試


def test_every_deploy_entry_is_classified():
    found = {p.relative_to(ROOT).as_posix() for p in _walk_repo() if _is_deploy_entry(p)}
    unclassified = sorted(found - set(DEPLOY_ENTRIES))
    missing = sorted(set(DEPLOY_ENTRIES) - found)
    assert not unclassified, f"未審查的部署入口：{unclassified}"
    assert not missing, f"清單裡的入口不存在：{missing}"


def test_plain_compose_up_loads_no_override_file():
    present = [n for n in AUTO_LOADED_OVERRIDES if (ROOT / n).exists()]
    assert not present, f"`docker compose up` 會自動載入 {present}（它開 dev 模式並關掉認證）"


def test_plain_compose_up_is_production_with_login():
    svc = _merge(COMPOSE_COMBOS["plain_up"])["roothinks-paq"]
    env = svc["environment"]
    assert env.get("FLASK_ENV") == "production"
    assert env.get("FLASK_DEBUG") == "0"
    assert env.get("AUTH_MODE") == "session"
    for key in ("SECRET_KEY", "FERNET_KEY"):
        raw = env.get(key, "")
        assert re.fullmatch(r"\$\{" + key + r":\?[^}]+\}", raw), f"{key} 必須是沒有預設值的 ${{{key}:?...}}，實際 {raw!r}"
    assert not any(v for k, v in env.items() if k == "API_QUERY_TOKEN_ALLOWED")
    assert all(_host_ip(p, {}) in LOOPBACK for p in svc["ports"]), "預設應只綁 loopback"


@pytest.mark.parametrize("combo", sorted(COMPOSE_COMBOS))
def test_compose_combo_binds_loopback_or_enforces_login_under_hostile_env(combo):
    reasons = _unsafe_reasons(_merge(COMPOSE_COMBOS[combo]), HOSTILE_ENV)
    assert not reasons, "\n".join(reasons)


def test_dev_overlay_is_loopback_only_whatever_host_bind_addr_says():
    svc = _merge(COMPOSE_COMBOS["dev"])["roothinks-paq"]
    assert svc["environment"].get("FLASK_ENV") == "development"
    assert svc["ports"], "dev overlay 應發布本機埠"
    assert {_host_ip(p, HOSTILE_ENV) for p in svc["ports"]} <= LOOPBACK


def test_compose_files_never_turn_on_url_tokens_or_default_insecure_secrets():
    for rel, role in DEPLOY_ENTRIES.items():
        if not role.startswith("compose"):
            continue
        for name, svc in (_load(rel).get("services") or {}).items():
            env = _env_dict((svc or {}).get("environment"))
            assert env.get("API_QUERY_TOKEN_ALLOWED", "0") in {"0", ""}, f"{rel}:{name} 打開網址參數 token"
            for key in ("SECRET_KEY", "FERNET_KEY"):
                if key in env:
                    assert re.fullmatch(r"\$\{" + key + r":\?[^}]+\}", env[key]), f"{rel}:{name} {key}={env[key]!r}"


@pytest.mark.parametrize("rel", sorted(k for k, v in DEPLOY_ENTRIES.items() if v == "image"))
def test_images_do_not_default_to_dev_mode_or_open_auth(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    env_lines = " ".join(re.findall(r"^\s*ENV\s+(.+?)(?<!\\)$", text, re.M | re.S))
    for bad in (r"FLASK_ENV=(dev|development|local)\b", r"APP_ENV=(dev|development|local)\b",
                r"FLASK_DEBUG=(1|true|yes|on)\b", r"AUTH_MODE=none\b", r"API_QUERY_TOKEN_ALLOWED=(1|true|yes|on)\b"):
        assert not re.search(bad, env_lines, re.I), f"{rel} 的 ENV 把映像預設成不安全模式：{bad}"


@pytest.mark.parametrize("rel", sorted(k for k, v in DEPLOY_ENTRIES.items() if v == "shell_launcher"))
def test_shell_launchers_bind_loopback(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    binds = re.findall(r"(?:-b|--bind)[ =]+\"?([^\s\"']+)", text)
    binds += re.findall(r"--host[ =]+\"?([^\s\"']+)", text)
    for b in binds:
        assert b.split(":")[0] in LOOPBACK, f"{rel} 綁在 {b}"
    assert "0.0.0.0" not in text, f"{rel} 出現 0.0.0.0"


@pytest.mark.parametrize("rel", sorted(k for k, v in DEPLOY_ENTRIES.items() if v == "python_entry" and k != "main.py"))
def test_python_fixture_entries_bind_loopback(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    calls = re.findall(r"socketio\.run\((.*)\)", text)
    assert calls, f"{rel} 沒有 socketio.run 呼叫，請重新分類"
    for call in calls:
        assert re.search(r"host\s*=\s*['\"]127\.0\.0\.1['\"]", call), f"{rel}: {call}"


def test_deploy_preflight_fails_on_auto_loaded_override(tmp_path):
    import sys

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import deploy_preflight as mod
    (tmp_path / "docker-compose.override.yml").write_text("services: {}\n", encoding="utf-8")
    rep = mod.Reporter()
    mod._check_no_auto_loaded_override(rep, tmp_path)
    assert rep.has_failures()
    clean = tmp_path / "clean"
    clean.mkdir()
    rep2 = mod.Reporter()
    mod._check_no_auto_loaded_override(rep2, clean)
    assert not rep2.has_failures()


def _docker_compose_available():
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "compose", "version"], capture_output=True, timeout=20).returncode == 0
    except Exception:
        return False


@pytest.mark.skipif(not _docker_compose_available(), reason="docker compose CLI 不在（CI ubuntu-latest 有）")
@pytest.mark.parametrize("combo", sorted(COMPOSE_COMBOS))
def test_real_compose_config_matches_model(tmp_path, combo):
    """用真正的 compose 合併（含 .env 讀取與 !override）驗證上面的純 Python 模型沒有看錯。"""
    for rel in COMPOSE_COMBOS[combo]:
        shutil.copy(ROOT / rel, tmp_path / Path(rel).name)
    (tmp_path / ".env").write_text("".join(f"{k}={v}\n" for k, v in HOSTILE_ENV.items()), encoding="utf-8")
    args = ["docker", "compose", "--project-directory", str(tmp_path)]
    for rel in COMPOSE_COMBOS[combo]:
        args += ["-f", str(tmp_path / Path(rel).name)]
    env = {k: v for k, v in os.environ.items() if k not in HOSTILE_ENV and not k.startswith("COMPOSE_")}
    proc = subprocess.run(args + ["config", "--format", "json"], capture_output=True, text=True, cwd=tmp_path,
                          env=env, timeout=60)
    assert proc.returncode == 0, proc.stderr
    services = json.loads(proc.stdout)["services"]
    for name, svc in services.items():
        exposed = [p for p in svc.get("ports") or [] if str(p.get("host_ip") or "0.0.0.0") not in LOOPBACK]
        if not exposed:
            continue
        e = svc.get("environment") or {}
        assert e.get("FLASK_ENV") == "production", f"{combo}/{name}: {e.get('FLASK_ENV')}"
        assert str(e.get("FLASK_DEBUG")) == "0", f"{combo}/{name}: {e.get('FLASK_DEBUG')}"
        assert e.get("AUTH_MODE") == "session", f"{combo}/{name}: {e.get('AUTH_MODE')}"
