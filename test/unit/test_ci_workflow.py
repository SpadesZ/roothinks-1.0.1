# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_ci_workflow.py
# 建立時間: 2026-12-11 +08:00；版本: v1.2（Round 3：frontend-js、必跑的瀏覽器 e2e job；v1.2 失敗截圖與 UX 截圖 artifact、不得改道 CDN）
# 模組定位: Round 2 G10 回歸護欄：CI 會跑全部新測試，且有 pip-audit 相依套件弱點報告步驟。
# 主要責任:
#   1. unit job 用 pytest 收集 tests/ 與 test/unit/ 整個目錄，沒有 --ignore／-k／-m 把測試排掉；
#      Round 2 新增的回歸測試檔都在這兩個目錄裡。
#   2. 有一個 job 對 hash-pinned 的 runtime lock 跑 pip-audit，只報告（不讓 build 失敗），並上傳報告。
# 維護邊界: 只讀 repo 內的檔案，不執行 CI、不連網路。
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github" / "workflows" / "ci.yml"

ROUND2_TESTS = [
    "test/unit/test_provider_503_ledger.py",
    "test/unit/test_llm_direct_calls_ledger.py",
    "test/unit/test_translator_single_request_chain.py",
    "test/unit/test_untrusted_prompt_inventory.py",
    "test/unit/test_dev_mode_protections.py",
    "test/unit/test_deploy_entries_safe.py",
    "test/unit/test_csrf_redirect.py",
    "test/unit/test_study_cancel_e2e.py",
    "test/unit/test_ptsc_ledger_and_deferral.py",
    "test/unit/test_ci_workflow.py",
]


def _jobs():
    return yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]


def _runs(job):
    return [s.get("run", "") for s in job.get("steps", [])]


def test_unit_job_collects_whole_test_directories_without_exclusions():
    pytest_runs = [r for r in _runs(_jobs()["unit"]) if "pytest" in r]
    assert pytest_runs, "unit job 沒有 pytest 步驟"
    cmd = " ".join(pytest_runs)
    assert re.search(r"pytest\s+tests\s+test/unit\b", cmd), cmd
    args = " " + cmd.split("pytest", 1)[1] + " "
    for flag in ("--ignore", "--deselect", " -k ", " -m "):
        assert flag not in args, f"unit job 用 {flag.strip()} 排除了測試：{cmd}"
    for rel in ROUND2_TESTS:
        assert (ROOT / rel).is_file(), rel
        assert rel.startswith(("tests/", "test/unit/")), rel


def test_ci_has_a_report_only_pip_audit_step_on_the_runtime_lock():
    audit_steps = [(name, job, step) for name, job in _jobs().items() for step in job.get("steps", [])
                   if "pip_audit" in step.get("run", "") or "pip-audit " in step.get("run", "")]
    audit_runs = [s for _n, _j, s in audit_steps if "requirements-py312.lock" in s.get("run", "")]
    assert audit_runs, "CI 沒有對 requirements-py312.lock 跑 pip-audit 的報告步驟（G10）"
    step = audit_runs[0]
    assert "--require-hashes" in step["run"]
    assert step.get("continue-on-error") is True, "pip-audit 是報告步驟，不應讓 build 失敗"
    job_name = next(n for n, _j, s in audit_steps if s is step)
    uploads = [s for s in _jobs()[job_name]["steps"] if str(s.get("uses", "")).startswith("actions/upload-artifact")]
    assert uploads and uploads[0].get("if") == "always()", "pip-audit 報告要上傳成 artifact"
    install = " ".join(_runs(_jobs()[job_name]))
    assert re.search(r"pip-audit==\d", install), "pip-audit 版本要釘住"


def test_ci_runs_every_js_unit_test():
    """Round 3 F2：test/js 的 Node 測試要在 CI 跑；舊版 CI 完全沒有跑（只能靠人手動）。"""
    runs = [(name, r) for name, job in _jobs().items() for r in _runs(job)]
    js = [(n, r) for n, r in runs if "node" in r and "test/js/" in r]
    assert js, "CI 沒有任何步驟跑 test/js 的前端測試"
    name, run = js[0]
    assert "test/js/*.cjs" in run and "set -e" in run, f"{name} 沒有跑全部 test/js 或失敗不會讓 build 失敗：{run}"
    assert not any(s.get("continue-on-error") for s in _jobs()[name].get("steps", []))


def test_ci_has_a_required_browser_e2e_job():
    """Round 3 F1/F2：瀏覽器 e2e 在一般 suite 可跳過，但 CI 有一個 job 必跑（缺瀏覽器、axe 都算失敗）。"""
    jobs = _jobs()
    e2e = [(n, j) for n, j in jobs.items() if any("pytest" in r and "test/e2e" in r for r in _runs(j))]
    assert e2e, "CI 沒有跑 test/e2e 的 job"
    name, job = e2e[0]
    env = job.get("env", {})
    assert str(env.get("ROOTHINKS_REQUIRE_E2E")) == "1", f"{name} 沒有設 ROOTHINKS_REQUIRE_E2E=1，缺瀏覽器時會默默跳過"
    assert env.get("ROOTHINKS_E2E_BROWSER") == "chrome"
    assert not any(s.get("continue-on-error") for s in job.get("steps", [])), f"{name} 失敗不會讓 build 失敗"
    runs = " ".join(_runs(job))
    assert "axe-core" in runs and "RUNNER_TEMP" in runs, "axe-core 要在 CI 裝到暫存目錄"
    assert "requirements-e2e.lock" in runs and "--require-hashes" in runs
    assert (ROOT / "requirements-e2e.lock").is_file()
    assert not (ROOT / "node_modules").exists() and not list(ROOT.glob("**/axe.min.js")), "axe-core 不得進 repo"


def test_e2e_job_keeps_evidence_and_does_not_reroute_the_cdn():
    """Round 3 U3/F2：e2e 失敗時上傳當下畫面；UX 驗收截圖由 CI 的 Chrome（CDN 載得到）拍並上傳成 artifact；
    CI 不得把頁面的 CDN 網址改指到別處（測的要是使用者真的會載到的資源）。"""
    jobs = _jobs()
    name, job = next((n, j) for n, j in jobs.items() if any("pytest" in r and "test/e2e" in r for r in _runs(j)))
    steps = job.get("steps", [])
    uploads = [s for s in steps if str(s.get("uses", "")).startswith("actions/upload-artifact")]
    names = {str((s.get("with") or {}).get("name")) for s in uploads}
    assert "e2e-failure-screenshots" in names and "roothinks-ux-screenshots" in names, names
    fail_up = next(s for s in uploads if s["with"]["name"] == "e2e-failure-screenshots")
    assert fail_up.get("if") == "failure()"
    test_step = next(s for s in steps if "pytest" in s.get("run", "") and "test/e2e" in s.get("run", ""))
    assert "ROOTHINKS_E2E_ARTIFACTS" in (test_step.get("env") or {})
    assert any("take_screenshots.py" in s.get("run", "") for s in steps)
    text = CI.read_text(encoding="utf-8")
    assert "E2E_VENDOR_DIR" not in text, "CI 不得把 CDN 換成別處的套件"
    assert "E2E_VENDOR_DIR" not in (ROOT / "test" / "e2e" / "e2e_server.py").read_text(encoding="utf-8")


def test_ux_screenshot_failures_fail_the_e2e_job_but_still_upload():
    """Fix 8（審查 r3e L1）：截圖情境壞掉（例如寫作情境被 Fix 7 的對話框擋住）以前只有一行 ::warning::，
    驗收截圖少了三張也沒人發現。CI 要用 --strict 跑截圖腳本（有失敗就讓 job 失敗），上傳步驟仍要執行。"""
    jobs = _jobs()
    _, job = next((n, j) for n, j in jobs.items() if any("take_screenshots.py" in r for r in _runs(j)))
    steps = job.get("steps", [])
    shot = next(s for s in steps if "take_screenshots.py" in s.get("run", ""))
    assert "--strict" in shot["run"], f"截圖步驟沒有用 --strict：{shot['run']!r}"
    up = next(s for s in steps if str((s.get("with") or {}).get("name")) == "roothinks-ux-screenshots")
    assert up.get("if") == "always()", f"截圖失敗時也要上傳已拍到的部分：if={up.get('if')!r}"
    src = (ROOT / "test" / "e2e" / "take_screenshots.py").read_text(encoding="utf-8")
    assert "data-rt-choice='replace'" in src, "寫作情境沒有處理「插在游標處／取代」對話框"
