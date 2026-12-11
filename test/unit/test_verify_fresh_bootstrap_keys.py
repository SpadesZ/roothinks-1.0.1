# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_verify_fresh_bootstrap_keys.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
# 模組定位: Round 2 獨立審查 L2 的回歸測試。
# 背景: R2-4 讓 create_app() 在開發模式也要求 SECRET_KEY／FERNET_KEY；scripts/verify_fresh_bootstrap.py
#   原本靠 FLASK_ENV=development 開機，照文件指令（沒 export 金鑰）跑會四項全 FAIL。
# 主要責任:
#   1. 環境沒有金鑰時，四次子行程都拿到同一組有效的拋棄式 SECRET_KEY／FERNET_KEY；
#      環境有設時沿用環境的值。
#   2. 端對端：在一份拋棄式 git worktree 上，照文件指令（環境沒有金鑰）跑這支腳本，結束碼 0、四項 PASS。
# 維護邊界: 只寫 tmp_path 與拋棄式 worktree（結束時移除）；不碰本 checkout 的 data/。
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "verify_fresh_bootstrap.py"


def _load():
    spec = importlib.util.spec_from_file_location("verify_fresh_bootstrap_l2", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fake_run(calls):
    def run(cmd, cwd=None, env=None, capture_output=None, text=None):
        calls.append(dict(env or {}))
        snippet = cmd[-1]
        if "SEED_OK" in snippet:
            out = "SEED_OK\n"
        elif "READBACK" in snippet:
            out = "READBACK user=True project=True\n"
        else:
            out = "BOOT_OK\n"
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
    return run


def test_child_processes_get_one_valid_throwaway_key_set_when_env_has_none(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "ROOT", str(tmp_path))
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("FERNET_KEY", raising=False)
    calls = []
    monkeypatch.setattr(mod.subprocess, "run", _fake_run(calls))
    mod.main()
    assert len(calls) == 4
    for env in calls:
        assert (env.get("SECRET_KEY") or "").strip(), (
            "create_app() 子行程拿不到 SECRET_KEY：照文件指令跑會 'SECRET_KEY must be set'"
        )
        assert (env.get("FERNET_KEY") or "").strip(), "create_app() 子行程拿不到 FERNET_KEY"
        Fernet(env["FERNET_KEY"].encode("ascii"))  # 必須是有效的 Fernet 金鑰
    assert len({(e["SECRET_KEY"], e["FERNET_KEY"]) for e in calls}) == 1, (
        "四次啟動必須共用同一組金鑰，否則重啟後讀不回加密欄位"
    )
    assert "FERNET_KEY" not in os.environ, "拋棄式金鑰不得寫回測試行程的環境"


def test_keys_from_the_environment_are_used_when_set(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "ROOT", str(tmp_path))
    fernet = Fernet.generate_key().decode("ascii")
    monkeypatch.setenv("SECRET_KEY", "operator-secret-value-0123456789abcdef")
    monkeypatch.setenv("FERNET_KEY", fernet)
    calls = []
    monkeypatch.setattr(mod.subprocess, "run", _fake_run(calls))
    mod.main()
    assert {e["SECRET_KEY"] for e in calls} == {"operator-secret-value-0123456789abcdef"}
    assert {e["FERNET_KEY"] for e in calls} == {fernet}


def test_documented_command_passes_on_a_fresh_worktree(tmp_path):
    """文件指令：git worktree add --detach <tmp> HEAD && cd <tmp> && python scripts/verify_fresh_bootstrap.py。"""
    wt = tmp_path / "wt"
    subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--detach", str(wt), "HEAD"],
                   check=True, capture_output=True, text=True)
    try:
        # 測的是工作目錄裡的這支腳本（worktree 是 HEAD 的程式碼，乾淨 CI 上兩者相同）。
        shutil.copy2(SCRIPT, wt / "scripts" / "verify_fresh_bootstrap.py")
        env = {k: v for k, v in os.environ.items()
               if k not in ("SECRET_KEY", "FERNET_KEY", "DATABASE_URL", "PYTHONPATH")}
        env["PYTHON_DOTENV_DISABLED"] = "1"
        proc = subprocess.run([sys.executable, "scripts/verify_fresh_bootstrap.py"], cwd=wt, env=env,
                              capture_output=True, text=True, timeout=300)
        assert proc.returncode == 0, f"照文件指令跑失敗（rc={proc.returncode}）：\n{proc.stdout}\n{proc.stderr[-2000:]}"
        assert proc.stdout.count("PASS  ") == 4 and "FAIL" not in proc.stdout, proc.stdout
    finally:
        subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(wt)],
                       capture_output=True, text=True)
        subprocess.run(["git", "-C", str(ROOT), "worktree", "prune"], capture_output=True, text=True)
