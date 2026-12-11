"""EXP-PTSC-T1-001 實驗框架 CLI（Phase 1 R1-6；Round 2 R2-6 v1.2：M1 全部失敗回非 0）。

預設用決定性的 FakeProvider 跑完 E／A／B／B+／B+Delayed 五組，寫出 trials.jsonl 與 summary.json。
FakeProvider 的結果帶 "simulation": true；數字只驗證工具接通，不是任何模型或機制的證據。
預先登記：experiments/EXP-PTSC-T1-001/prereg.md。

R2-6：每一次模型呼叫都寫進 R1-1 帳本（llm_usage_log），欄位帶 run_id／trial_id／exp_group；
用 --ledger-db 指定帳本檔（預設是 app 的 data/sys/llm_match.db）。

真實 provider 模式（不在 CI 跑，會花錢）：
    python scripts/ptsc_t1_run.py --out /tmp/ptsc_real --provider llm --task-id ptsc_t1 \
        --confirm-real-provider [--model-label gemini-2.5-flash] [--repeats 1]
    先在 /llm 頁把一個模型綁到 --task-id（ptsc_t1 由 init_db 預先建好，排在清單最後）；
    呼叫走 llm_dispatcher（含 adapter 單層重試與逐次落帳）。
    每個 trial 都 provider_failed（例如沒綁模型 → LLM_NOT_BOUND）時結束碼為 3，不是 0。

用法：
    python scripts/ptsc_t1_run.py --out /tmp/ptsc_t1 [--repeats 5] [--seed 20261211]
                                  [--budget-tokens 6000] [--fixture path.json] [--ledger-db path.db]
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.orchestration.ptsc_t1 import (  # noqa: E402
    EXPERIMENT_ID, GROUPS, FakeProvider, aggregate, load_fixture, run_experiment, write_results,
)

# 每個 trial 都在 provider 失敗（例如 task 沒綁模型）時的結束碼；部分失敗仍回 0 並印警告。
EXIT_ALL_TRIALS_FAILED = 3


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run EXP-PTSC-T1-001 with the deterministic fake provider.")
    p.add_argument("--out", required=True, help="output directory (created if missing)")
    p.add_argument("--repeats", type=int, default=5)
    p.add_argument("--seed", type=int, default=20261211)
    p.add_argument("--budget-tokens", type=int, default=6000,
                   help="equal per-trial token cap for every group; 0 disables the cap")
    p.add_argument("--fixture", default=None, help="task fixture JSON (default: bundled fixture-v1)")
    p.add_argument("--provider", choices=["fake", "llm"], default="fake",
                   help="fake: deterministic simulation (default). llm: real model via llm_dispatcher "
                        "(costs money; needs --confirm-real-provider; never run in CI)")
    p.add_argument("--task-id", default="ptsc_t1",
                   help="llm mode: dispatcher task id the operator bound to a model on /llm")
    p.add_argument("--model-label", default="", help="llm mode: model name written into the trial records")
    p.add_argument("--confirm-real-provider", action="store_true",
                   help="required with --provider llm: acknowledges that real, billed calls will be made")
    p.add_argument("--ledger-db", default=None,
                   help="llm_usage ledger SQLite file (default: the app ledger data/sys/llm_match.db)")
    p.add_argument("--groups", default=",".join(GROUPS))
    return p


def _fmt(value, spec: str) -> str:
    return "n/a" if value is None else format(value, spec)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.repeats < 1:
        raise SystemExit("--repeats must be >= 1")
    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    unknown = [g for g in groups if g not in GROUPS]
    if unknown:
        raise SystemExit(f"unknown groups: {unknown}")
    if args.provider == "llm" and not args.confirm_real_provider:
        raise SystemExit("--provider llm makes real, billed model calls; add --confirm-real-provider")
    fixture = load_fixture(Path(args.fixture) if args.fixture else None)

    from app.llm_service import llm_usage
    from app.llm_service.ptsc_bridge import DispatcherProvider, UsageLedger

    saved = (llm_usage.get_db_path, llm_usage._initialized)
    if args.ledger_db:
        db = str(Path(args.ledger_db).resolve())
        Path(db).parent.mkdir(parents=True, exist_ok=True)
        llm_usage.get_db_path = lambda: db
        llm_usage._initialized = False
    try:
        return _run(args, groups, fixture, llm_usage, DispatcherProvider, UsageLedger)
    finally:
        # 指定帳本檔只影響這次 run；在同一個 process 裡呼叫 main()（測試）不留下副作用。
        llm_usage.get_db_path, llm_usage._initialized = saved


def _run(args, groups, fixture, llm_usage, DispatcherProvider, UsageLedger) -> int:
    if args.provider == "llm":
        provider = DispatcherProvider(task_id=args.task_id, model_label=args.model_label)
    else:
        provider = FakeProvider()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = (f"{EXPERIMENT_ID}-{fixture.get('version', 'v?')}-s{args.seed}-"
              f"{provider.name}-{stamp}")
    records = run_experiment(
        provider=provider, fixture=fixture, repeats=args.repeats, base_seed=args.seed,
        groups=groups, budget_tokens=(args.budget_tokens or None), ledger=UsageLedger(),
        run_id=run_id,
    )
    paths = write_results(records, Path(args.out))
    summary = aggregate(records)
    run_ids = sorted({r["run_id"] for r in records})
    if args.provider == "llm":
        print(f"[ptsc_t1] REAL PROVIDER via task_id={args.task_id} - {len(records)} trial records")
    else:
        print(f"[ptsc_t1] SIMULATION ONLY - {len(records)} trial records")
    print(f"[ptsc_t1] ledger: {llm_usage.get_db_path()} run_id={','.join(run_ids)}")
    for g, v in summary["groups"].items():
        print(f"  {g:10s} n={v['n']:3d} auto_correct={_fmt(v['auto_correct_rate'], '.3f')} "
              f"p50={_fmt(v['latency_p50_ms'], '.0f')}ms tokens={_fmt(v['tokens_mean'], '.0f')} "
              f"provider_failed={v.get('provider_failed', 0)}")
    print(f"[ptsc_t1] trials:  {paths['trials']}")
    print(f"[ptsc_t1] summary: {paths['summary']}")
    failed = sum(1 for r in records if r.get("provider_failed"))
    if records and failed == len(records):
        # M1：每個 trial 都 provider_failed 時不能回 0。最常見的原因是 --task-id 沒有綁模型
        # （dispatch 回 LLM_NOT_BOUND），其次是金鑰或網路錯誤。
        print(f"[ptsc_t1] ERROR: all {failed} trials failed at the provider "
              f"(provider={provider.name}, task_id={args.task_id}). Check that the task is bound to a "
              "generative model on /llm and that its key works; see the ledger rows for the error.",
              file=sys.stderr)
        return EXIT_ALL_TRIALS_FAILED
    if failed:
        print(f"[ptsc_t1] WARNING: {failed}/{len(records)} trials failed at the provider "
              "(excluded from the per-group metrics; counted in provider_failed).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
