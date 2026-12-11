# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_ci_workflow.py
# 建立時間: 2026-12-11 +08:00；版本: v1.0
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
