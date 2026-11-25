import argparse
from pathlib import Path
from plots import OUTPUT_DIR, plot_campaign

from benchmark_stats import (
    load_campaign,
    calculate_timing_stats,
    read_manifest,
    combine_stats,
    calculate_throughput,
    calculate_speedup,
    calculate_model_stats,
    calculate_confidence_intervals,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"


def main():
    parser = argparse.ArgumentParser(description="Analyze completed benchmark campaigns.")
    parser.add_argument("--kind", choices=("exploratory", "definitive"), default="exploratory")
    args = parser.parse_args()
    campaigns = sorted((RESULTS_DIR / args.kind).glob("*/*/COMPLETED.txt"))

    print(f"Completed campaigns found: {len(campaigns)}")

    for marker in campaigns:
        campaign_dir = marker.parent
        try:
            timings, memory = load_campaign(campaign_dir)
            manifest = read_manifest(campaign_dir)
            if manifest is not None and manifest.get("kind") != args.kind:
                raise ValueError("campaign kind does not match results directory")
            if args.kind == "definitive" and not (manifest and manifest.get("protocolId")):
                raise ValueError("definitive campaigns require a protocolId in campaign.json")
        except (OSError, ValueError) as exc:
            parser.error(f"{campaign_dir}: {exc}")

        print(f"\nCampaign: {campaign_dir.name}")
        print(f"Workload: {memory['workload'].iloc[0]}")
        print(f"Timing measurements: {len(timings)}")
        print(f"JVM executions: {len(memory)}")

        timing_stats = calculate_timing_stats(timings)

        print("\n=== TIMING STATISTICS PER JVM ===")
        print(timing_stats.to_string(index=False))

        run_stats = combine_stats(timing_stats, memory)

        print("\n=== COMBINED STATISTICS PER JVM ===")
        print(
            run_stats[
                ["model", "taskCount", "meanMs", "medianMs", "peakMiB"]
            ].to_string(index=False)
        )

        if memory["workload"].iloc[0] == "IO":
            run_stats = calculate_throughput(run_stats)

            print("\n=== THROUGHPUT PER JVM ===")
            print(
                run_stats[
                    ["model", "taskCount", "meanMs", "throughput"]
                ].to_string(index=False)
            )

        model_stats = calculate_model_stats(run_stats)
        try:
            model_stats = calculate_speedup(model_stats)
        except ValueError as exc:
            parser.error(f"{campaign_dir}: {exc}")
        model_stats = calculate_confidence_intervals(model_stats)
        print("\n=== STATISTICS ACROSS INDEPENDENT JVMs ===")
        print(model_stats.to_string(index=False))

        summary_dir = OUTPUT_DIR / args.kind / campaign_dir.parent.name / campaign_dir.name
        summary_dir.mkdir(parents=True, exist_ok=True)
        summary_columns = [
            "workload", "model", "taskCount", "workerCount",
            "meanMs", "stdDevMs", "ciLowerMs", "ciUpperMs",
            "meanPeakMiB", "stdDevPeakMiB", "jvmCount", "speedup",
        ]
        if "meanThroughput" in model_stats.columns:
            summary_columns.append("meanThroughput")
        model_stats.to_csv(summary_dir / "summary.csv", columns=summary_columns, index=False)

        plot_campaign(run_stats, model_stats, campaign_dir, args.kind)



if __name__ == "__main__":
    main()
