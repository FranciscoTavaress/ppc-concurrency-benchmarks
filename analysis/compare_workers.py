import argparse
from pathlib import Path

import pandas as pd

from benchmark_stats import (
    MODELS,
    calculate_model_stats,
    calculate_speedup,
    calculate_timing_stats,
    combine_stats,
    load_campaign,
    read_manifest,
)
from plots import plot_efficiency_vs_workers, plot_speedup_vs_workers, plot_time_vs_workers


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
WORKER_COUNTS = (1, 2, 4, 8)


def compare_campaigns(campaigns, kind, results_dir):
    if kind not in ("exploratory", "definitive") or set(campaigns) != set(WORKER_COUNTS):
        raise ValueError("Specify exactly one campaign for each of 1, 2, 4 and 8 workers")
    root = (results_dir / kind / "cpu").resolve()
    reference = None
    all_runs = []

    for workers in WORKER_COUNTS:
        campaign = campaigns[workers].resolve()
        if campaign.parent != root or not (campaign / "COMPLETED.txt").is_file():
            raise ValueError(f"{campaign}: expected a completed campaign directly under {root}")
        timings, memory = load_campaign(campaign)
        manifest = read_manifest(campaign)
        if manifest is not None and manifest.get("kind") != kind:
            raise ValueError(f"{campaign}: campaign kind does not match {kind}")
        protocol = manifest.get("protocolId") if manifest else None
        if kind == "definitive" and (not isinstance(protocol, str) or not protocol.strip()):
            raise ValueError(f"{campaign}: definitive campaigns require a protocolId in campaign.json")

        if set(memory["workload"]) != {"CPU"} or set(memory["workerCount"]) != {workers}:
            raise ValueError(f"{campaign}: expected CPU with {workers} workers")

        def single(column):
            values = memory[column].unique()
            if len(values) != 1:
                raise ValueError(f"{campaign}: expected a single {column}")
            return int(values[0])

        task_count = single("taskCount")
        reps = tuple(sorted(int(r) for r in memory["repetition"].unique()))
        grid = memory.groupby(["repetition", "model"]).size()
        if (
            reps != tuple(range(1, len(reps) + 1))
            or set(memory["model"]) != set(MODELS)
            or len(grid) != len(reps) * len(MODELS)
            or not grid.eq(1).all()
        ):
            raise ValueError(f"{campaign}: expected one JVM per repetition and model")

        signature = (task_count, single("warmupIterations"), single("measurementIterations"), reps, protocol)
        if reference is not None and signature != reference:
            raise ValueError(f"{campaign}: incompatible task count, warm-up, measurements, repetitions or protocol ID")
        reference = signature
        all_runs.append(combine_stats(calculate_timing_stats(timings), memory))

    combined = pd.concat(all_runs, ignore_index=True)
    if combined["runId"].duplicated().any():
        raise ValueError("The selected campaigns share runId values")
    stats = calculate_speedup(calculate_model_stats(combined))
    uses_workers = stats["model"].isin(["POOL", "COROUTINES"]) & stats["workerCount"].le(stats["taskCount"])
    stats["efficiency"] = (stats["speedup"] / stats["workerCount"]).where(uses_workers)
    return stats


def main():
    parser = argparse.ArgumentParser(description="Compare explicit CPU campaigns at 1, 2, 4 and 8 workers.")
    parser.add_argument("--kind", choices=("exploratory", "definitive"), required=True)
    for workers in WORKER_COUNTS:
        parser.add_argument(f"--workers-{workers}", required=True, type=Path, metavar="CAMPAIGN_DIR")
    args = parser.parse_args()
    campaigns = {w: getattr(args, f"workers_{w}") for w in WORKER_COUNTS}
    try:
        stats = compare_campaigns(campaigns, args.kind, RESULTS_DIR)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.kind == "exploratory":
        print("Exploratory comparison: verify hardware, JVM and affinity manually for legacy campaigns.")
    for workers, campaign in campaigns.items():
        print(f"{workers} workers: {campaign}")
    print(stats[["model", "taskCount", "workerCount", "meanMs", "stdDevMs", "jvmCount", "speedup", "efficiency"]]
          .sort_values(["model", "workerCount"]).to_string(index=False))

    output_dir = PROJECT_ROOT / "analysis" / "output" / "worker_comparison" / args.kind
    plot_time_vs_workers(stats, output_dir)
    plot_speedup_vs_workers(stats, output_dir)
    plot_efficiency_vs_workers(stats, output_dir)


if __name__ == "__main__":
    main()
