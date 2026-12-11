"""EXP-PTSC-T1-001 實驗框架 CLI（Phase 1 R1-6）。

只用決定性的 FakeProvider 跑完 E／A／B／B+／B+Delayed 五組，寫出 trials.jsonl 與 summary.json。
結果帶 "simulation": true；數字只驗證工具接通，不是任何模型或機制的證據。
預先登記：experiments/EXP-PTSC-T1-001/prereg.md。本檔不呼叫任何真實模型、不連網路。

用法：
    python scripts/ptsc_t1_run.py --out /tmp/ptsc_t1 [--repeats 5] [--seed 20261211]
                                  [--budget-tokens 6000] [--fixture path.json]
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.orchestration.ptsc_t1 import (  # noqa: E402
    GROUPS, FakeProvider, aggregate, load_fixture, run_experiment, write_results,
)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run EXP-PTSC-T1-001 with the deterministic fake provider.")
    p.add_argument("--out", required=True, help="output directory (created if missing)")
    p.add_argument("--repeats", type=int, default=5)
    p.add_argument("--seed", type=int, default=20261211)
    p.add_argument("--budget-tokens", type=int, default=6000,
                   help="equal per-trial token cap for every group; 0 disables the cap")
    p.add_argument("--fixture", default=None, help="task fixture JSON (default: bundled fixture-v1)")
    p.add_argument("--provider", choices=["fake"], default="fake",
                   help="only the deterministic fake provider is available")
    p.add_argument("--groups", default=",".join(GROUPS))
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.repeats < 1:
        raise SystemExit("--repeats must be >= 1")
    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    unknown = [g for g in groups if g not in GROUPS]
    if unknown:
        raise SystemExit(f"unknown groups: {unknown}")
    fixture = load_fixture(Path(args.fixture) if args.fixture else None)
    records = run_experiment(
        provider=FakeProvider(), fixture=fixture, repeats=args.repeats, base_seed=args.seed,
        groups=groups, budget_tokens=(args.budget_tokens or None),
    )
    paths = write_results(records, Path(args.out))
    summary = aggregate(records)
    print(f"[ptsc_t1] SIMULATION ONLY - {len(records)} trial records")
    for g, v in summary["groups"].items():
        print(f"  {g:10s} n={v['n']:3d} auto_correct={v['auto_correct_rate']:.3f} "
              f"p50={v['latency_p50_ms']:.0f}ms tokens={v['tokens_mean']:.0f}")
    print(f"[ptsc_t1] trials:  {paths['trials']}")
    print(f"[ptsc_t1] summary: {paths['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
