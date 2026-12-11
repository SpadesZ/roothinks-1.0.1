# Roothinks source maintenance contract
# 檔案路徑: test/unit/test_ptsc_t1_harness.py
# 建立時間: 2026-12-11 +08:00；版本: v0.1
# 模組定位: EXP-PTSC-T1-001 實驗框架（app/orchestration/ptsc_t1.py）與 CLI 的契約測試（Phase 1 R1-6）。
# 主要責任: 五組端到端、配對 seed、可重現、§6 遲到／更正／過期、B+ 與 B+Delayed 只差交付時機、
#   配對反事實、完整成本、等預算硬停、彙總與 Kill/Defer、CLI 寫 JSONL 到暫存目錄、預先登記檔內容。
# 維護邊界: 只用 FakeProvider 與測試內的假模型；不呼叫任何真實模型、不連網路。
import json
from pathlib import Path

import pytest

from app.orchestration import ptsc_t1
from app.orchestration.ptsc_t1 import (
    GROUPS, FakeProvider, ModelRequest, ModelResponse, TrialRunner, aggregate,
    deterministic_check, evaluate_kill_conditions, load_fixture, run_experiment, trial_seed,
    verifier, write_results,
)

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "experiments" / "EXP-PTSC-T1-001" / "prereg.md"


@pytest.fixture(scope="module")
def fixture():
    return load_fixture()


@pytest.fixture(scope="module")
def records(fixture):
    return run_experiment(fixture=fixture, repeats=2, base_seed=11)


def _task(fixture, task_id):
    return next(t for t in fixture["tasks"] if t["task_id"] == task_id)


class _PerfectProvider(FakeProvider):
    """沒有雜訊的假模型：用來檢查框架本身的語義，而不是隨機失誤。"""

    def __init__(self):
        super().__init__(p_miss=0.0, p_hallucinate=0.0, p_drop_qualifier=0.0)


class _CountingProvider(FakeProvider):
    def __init__(self):
        super().__init__()
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        return super().complete(request)


def test_fixture_covers_all_spec_section6_sample_types(fixture):
    types = {t["sample_type"] for t in fixture["tasks"]}
    assert types == {"valid_minority_counterexample", "spurious_counterexample",
                     "duplicate_correlated_evidence", "late_corrected_expired"}
    for t in fixture["tasks"]:
        ids = {e["id"] for e in t["evidence"]}
        assert set(t["gold"]["valid_counterexamples"]) <= ids
        assert set(t["gold"]["spurious_counterexamples"]) <= ids


def test_all_five_groups_run_end_to_end_with_complete_records(fixture, records):
    assert {r["group"] for r in records} == set(GROUPS)
    assert len(records) == len(fixture["tasks"]) * 2 * len(GROUPS)
    for r in records:
        assert r["simulation"] is True and r["provider"] == "fake"
        q = r["quality"]
        assert isinstance(q["auto_conclusion_correct"], bool)
        for placeholder in ("human_label", "blind_label", "argument_quality", "citation_support"):
            assert q[placeholder] is None
        assert q["refused"] is False
        assert r["latency_ms"] > 0
        cost = r["cost"]
        for key in ("total_tokens", "total_usd", "cost_complete", "cancelled_billed_tokens",
                    "prefill_tokens", "restart_count", "cached_tokens", "by_kind"):
            assert key in cost
        assert cost["total_tokens"] > 0 and cost["cost_complete"] is True
        if r["group"] in ("B", "B+", "B+Delayed"):
            h = r["harmful_intervention"]
            assert set(h) == {"no_intervention_correct", "harmful", "helpful"}
            assert not (h["harmful"] and h["helpful"])
            assert r["controller"]["checkpoints"] == fixture["segments"]
        else:
            assert r["harmful_intervention"] is None


def test_same_seed_is_reproducible_and_jsonl_is_byte_identical(fixture, tmp_path):
    a = run_experiment(fixture=fixture, repeats=2, base_seed=11)
    b = run_experiment(fixture=fixture, repeats=2, base_seed=11)
    assert a == b
    pa = write_results(a, tmp_path / "a")
    pb = write_results(b, tmp_path / "b")
    assert pa["trials"].read_bytes() == pb["trials"].read_bytes()
    assert pa["summary"].read_bytes() == pb["summary"].read_bytes()


def test_trials_are_paired_across_groups(records):
    by_key = {}
    for r in records:
        by_key.setdefault((r["task_id"], r["repeat"]), set()).add((r["seed"], r["trial_id"]))
    for key, seeds in by_key.items():
        assert len(seeds) == 1, key  # 同一 (task, repeat) 五組共用 seed 與 trial_id
    assert trial_seed(11, "T01", 0) != trial_seed(11, "T01", 1)
    assert trial_seed(11, "T01", 0) != trial_seed(12, "T01", 0)


def test_groups_see_identical_model_inputs_for_identical_requests(fixture):
    # 配對成立的前提：同一 (seed, task, segment, 角色, 輸入) 給同一輸出，與組別無關。
    prov = FakeProvider()
    vis = ptsc_t1.visible_evidence(_task(fixture, "T01"), 0)
    outs = {prov.complete(ModelRequest(role="retrieve", task_id="T01", segment=0, seed=5,
                                       inputs={"visible": vis}, group=g)).output["candidates"].__repr__()
            for g in GROUPS}
    assert len(outs) == 1


def test_b_plus_and_b_plus_delayed_share_checkpoint_inputs_and_rules(fixture):
    prov = _CountingProvider()
    runner = TrialRunner(prov, segments=fixture["segments"])
    task = _task(fixture, "T03")
    runner.run_trial(task, "B+", 7, interventions_enabled=False)
    plus = [(r.role, r.segment, json.dumps(r.inputs, sort_keys=True)) for r in prov.requests]
    prov.requests.clear()
    runner.run_trial(task, "B+Delayed", 7, interventions_enabled=False)
    delayed = [(r.role, r.segment, json.dumps(r.inputs, sort_keys=True)) for r in prov.requests]
    # 不交付介入時，兩組的呼叫序列與輸入完全一致——唯一的差別只能是交付時機。
    assert plus == delayed


def test_b_plus_delayed_pays_cancelled_billed_restart_and_prefill(fixture):
    runner = TrialRunner(_PerfectProvider(), segments=fixture["segments"])
    task = _task(fixture, "T01")
    plus = runner.run_trial(task, "B+", 3)
    delayed = runner.run_trial(task, "B+Delayed", 3)
    assert plus["final_qualified_by"] == delayed["final_qualified_by"] == ["e3"]
    assert plus["cost"]["cancelled_billed_tokens"] == 0 and plus["cost"]["restart_count"] == 0
    assert delayed["cost"]["cancelled_billed_tokens"] > 0
    assert delayed["cost"]["restart_count"] >= 1
    assert delayed["cost"]["prefill_tokens"] > 0
    assert delayed["cost"]["total_tokens"] > plus["cost"]["total_tokens"]


def test_late_corrected_and_expired_counterevidence_follow_spec_section6(fixture):
    runner = TrialRunner(_PerfectProvider(), segments=fixture["segments"])
    t07 = runner.run_trial(_task(fixture, "T07"), "B+", 1)
    # e2 遲到：第一次的訊號在下一個 checkpoint 之後才送達 → 以 stale 丟棄；下一片段重新檢索後採用。
    assert t07["controller"]["stale_dropped"] >= 1
    # e3 先被採用，第 2 片段被 e4 更正 → 對原訊號送出撤回並剔除。
    assert t07["controller"]["applied_corrected"] == 1
    assert t07["final_qualified_by"] == ["e2"]
    assert t07["quality"]["auto_conclusion_correct"] is True
    assert t07["false_counterexample_acceptance"] == 0.0

    t08 = runner.run_trial(_task(fixture, "T08"), "B+", 1)
    assert t08["final_qualified_by"] == []  # e2 在第 2 片段過期
    assert t08["controller"]["applied_corrected"] == 1
    for g in ("E", "A", "B"):  # 所有組共用同一套確定性檢查
        assert runner.run_trial(_task(fixture, "T08"), g, 1)["final_qualified_by"] == []


def test_verifier_quarantines_mismatch_and_collapses_duplicates(fixture):
    t06 = _task(fixture, "T06")
    assert verifier(["e2", "e3"], t06) == ([], ["e2", "e3"])
    t05 = _task(fixture, "T05")
    assert verifier(["e3", "e4"], t05) == (["e3"], [])
    # T04 的偽反例條件相符：驗證器擋不住（刻意保留，避免驗證器變成作弊的神諭）。
    assert verifier(["e2"], _task(fixture, "T04")) == (["e2"], [])
    assert deterministic_check(["e_hallucinated", "e1", "e2"], _task(fixture, "T03"), 0) == ["e2"]


def test_selective_suppression_separates_b_from_b_plus_on_spurious_material(fixture):
    runner = TrialRunner(_PerfectProvider(), segments=fixture["segments"])
    task = _task(fixture, "T03")
    b = runner.run_trial(task, "B", 2)
    bp = runner.run_trial(task, "B+", 2)
    assert b["false_counterexample_acceptance"] == 1.0
    assert b["harmful_intervention"]["harmful"] is True
    assert bp["false_counterexample_acceptance"] == 0.0
    assert bp["harmful_intervention"] == {"no_intervention_correct": True, "harmful": False,
                                          "helpful": False}
    assert bp["controller"]["quarantined"] == ["e2"]
    a = runner.run_trial(task, "A", 2)
    assert a["false_counterexample_acceptance"] == 1.0  # A：標準融合，無選擇性抑制


def test_recall_counts_duplicate_group_as_one_independent_counterexample(fixture):
    runner = TrialRunner(_PerfectProvider(), segments=fixture["segments"])
    r = runner.run_trial(_task(fixture, "T05"), "B+", 4)
    assert r["final_qualified_by"] == ["e3"]
    assert r["counterexample_recall"] == 1.0
    assert r["false_counterexample_acceptance"] is None  # 分母為 0


def test_equal_budget_cap_halts_every_group_and_is_recorded(fixture):
    recs = run_experiment(fixture=fixture, repeats=1, base_seed=3, budget_tokens=900)
    for r in recs:
        assert r["budget_halted"] is True
        assert r["cost"]["total_tokens"] <= 900 + 2000  # 已發出的呼叫照實記帳，不追溯拒付
    uncapped = run_experiment(fixture=fixture, repeats=1, base_seed=3)
    assert not any(r["budget_halted"] for r in uncapped)


def test_pluggable_provider_interface_and_unknown_cost_is_not_zero(fixture):
    class NoPriceProvider:
        name = "custom"
        model = "custom-1"

        def __init__(self):
            self.inner = FakeProvider()

        def complete(self, request):
            r = self.inner.complete(request)
            return ModelResponse(r.output, r.input_tokens, r.output_tokens, r.latency_ms, None)

    rec = TrialRunner(NoPriceProvider(), segments=2).run_trial(_task(fixture, "T01"), "E", 1)
    assert rec["provider"] == "custom" and rec["simulation"] is False
    assert rec["cost"]["cost_complete"] is False
    with pytest.raises(ValueError):
        TrialRunner(FakeProvider()).run_trial(_task(fixture, "T01"), "C", 1)


def test_aggregate_reports_ci_percentiles_pairs_and_kill_flags(records):
    s = aggregate(records)
    assert s["simulation"] is True
    assert set(s["groups"]) == set(GROUPS)
    for g, v in s["groups"].items():
        lo, hi = v["auto_correct_ci95"]
        assert 0.0 <= lo <= v["auto_correct_rate"] <= hi <= 1.0
        assert v["latency_p50_ms"] <= v["latency_p95_ms"]
        if g in ("B", "B+", "B+Delayed"):
            h = v["harmful_intervention"]
            assert h["denominator"] == v["n"] and 0 <= h["rate"] <= 1
    for name in ("B+ - B", "B+ - B+Delayed", "B+ - E", "B+ - A"):
        assert s["pairs"][name]["n_pairs"] == s["groups"]["B+"]["n"]
    kd = s["kill_defer"]
    for key in ("K1_main_groups_do_not_beat_E_and_A", "K2_B_plus_not_better_than_B",
                "K3_B_plus_not_better_than_B_plus_delayed",
                "K4_recall_gain_with_unacceptable_false_acceptance_or_harm", "K6_overhead_eats_gains"):
        assert kd[key] in (True, False)
    assert "not evidence" in kd["note"]


def test_kill_conditions_follow_preregistered_rules():
    def grp(recall, fca, harm_rate, p50):
        return {"counterexample_recall_mean": recall, "false_counterexample_acceptance_mean": fca,
                "harmful_intervention": {"rate": harm_rate}, "latency_p50_ms": p50}

    groups = {"E": grp(0.5, 0.1, None, 100), "A": grp(0.5, 0.1, None, 100),
              "B": grp(0.5, 0.1, 0.0, 100), "B+": grp(0.9, 0.3, 0.0, 120),
              "B+Delayed": grp(0.9, 0.3, 0.0, 110)}
    up = {"quality_diff_ci95": (0.1, 0.3), "quality_diff_mean": 0.2, "tokens_diff_mean": 10.0}
    flat = {"quality_diff_ci95": (-0.1, 0.1), "quality_diff_mean": 0.0, "tokens_diff_mean": 50.0}
    pairs = {"B+ - E": up, "B+ - A": up, "B+ - B": up, "B+ - B+Delayed": flat}
    kd = evaluate_kill_conditions(groups, pairs)
    assert kd["K1_main_groups_do_not_beat_E_and_A"] is False
    assert kd["K2_B_plus_not_better_than_B"] is False
    assert kd["K3_B_plus_not_better_than_B_plus_delayed"] is True
    assert kd["K4_recall_gain_with_unacceptable_false_acceptance_or_harm"] is True  # FCA +0.2 > 0.05
    assert kd["K6_overhead_eats_gains"] is False
    kd2 = evaluate_kill_conditions(groups, {**pairs, "B+ - E": flat})
    assert kd2["K1_main_groups_do_not_beat_E_and_A"] is True
    assert kd2["K6_overhead_eats_gains"] is True


def test_cli_writes_jsonl_and_summary_to_tmp_dir(tmp_path, capsys):
    import importlib.util

    spec = importlib.util.spec_from_file_location("ptsc_t1_run", ROOT / "scripts" / "ptsc_t1_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = tmp_path / "run"
    assert mod.main(["--out", str(out), "--repeats", "1", "--seed", "5",
                     "--ledger-db", str(tmp_path / "ledger.db")]) == 0
    lines = (out / "trials.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    assert len(rows) == 8 * len(GROUPS)
    assert all(r["experiment_id"] == "EXP-PTSC-T1-001" and r["simulation"] for r in rows)
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert set(summary["groups"]) == set(GROUPS)
    assert "SIMULATION ONLY" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        mod.main(["--out", str(out), "--provider", "openai"])
    with pytest.raises(SystemExit):
        mod.main(["--out", str(out), "--groups", "E,C"])


def test_prereg_file_carries_hypotheses_metrics_and_kill_conditions():
    text = PREREG.read_text(encoding="utf-8")
    for needle in ("E", "A", "B+Delayed", "Counterexample Recall", "False Counterexample Acceptance",
                   "Harmful Intervention", "P50", "cancelled_billed", "prefill",
                   "K1", "K2", "K3", "K4", "K6", "0.05", "simulation", "fixture-v1"):
        assert needle in text, needle
