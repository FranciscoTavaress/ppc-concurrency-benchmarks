"""Final time contrasts using independently resampled JVM means.

All differences are Coroutines minus the comparator, in ms or as a
percentage of the comparator mean. Negative values favour Coroutines.
Each JVM contributes one observation; iterations within a JVM are not
independent samples. Exact permutation inference assumes exchangeable model
labels under the null, not merely equal means with arbitrary distributions.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import permutation_test

from benchmark_stats import calculate_timing_stats, load_campaign, read_manifest
from plots import save_plot


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROTOCOL_ID = "PPC-FINAL-V1"
BOOTSTRAP_SEED = 42
BOOTSTRAP_RESAMPLES = 50_000
COMPARISONS = (
    ("CPU", "20261118-121539-9fd74419", "POOL", 32, 4),
    ("IO", "20261118-125310-71561cb5", "THREADS", 100, 4),
    ("MIXED", "20261118-132447-50fa82a3", "POOL", 8, 4),
)


def load_jvm_means(definitive_dir, comparison):
    workload, campaign_id, model_a, tasks, workers = comparison
    campaign = definitive_dir / workload.lower() / campaign_id
    if not (campaign / "COMPLETED.txt").is_file():
        raise ValueError(f"{campaign}: missing COMPLETED.txt")

    try:
        manifest = read_manifest(campaign)
        if (manifest is None or manifest["kind"] != "definitive"
                or manifest["protocolId"] != PROTOCOL_ID
                or manifest["workload"] != workload
                or type(manifest["workerCount"]) is not int
                or manifest["workerCount"] != workers
                or tasks not in manifest["taskCounts"]):
            raise ValueError("incompatible manifest: expected definitive campaign, protocol and configuration")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{campaign}: {exc}") from exc

    timings, _ = load_campaign(campaign)
    jvms = calculate_timing_stats(timings)
    selected = jvms.loc[jvms["workload"].eq(workload)
                       & jvms["taskCount"].eq(tasks) & jvms["workerCount"].eq(workers)]
    # CSV row order should not affect the fixed-seed bootstrap.
    samples = tuple(
        selected.loc[selected["model"].eq(model), "meanMs"].sort_values().to_numpy()
        for model in (model_a, "COROUTINES")
    )
    if manifest["repetitions"] < 2 or any(len(x) != manifest["repetitions"] for x in samples):
        raise ValueError(f"{campaign}: need at least two independent JVMs per model and all declared repetitions")
    return samples


def compare_means(a, b):
    """Calculate contrasts for two independent samples of per-JVM mean times."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if any(x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all()
           or (x <= 0).any() for x in (a, b)):
        raise ValueError("Need at least two finite positive JVM mean times per model")
    mean_a, mean_b = a.mean(), b.mean()
    difference = mean_b - mean_a

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    boot_a = rng.choice(a, (BOOTSTRAP_RESAMPLES, len(a)), replace=True).mean(axis=1)
    boot_b = rng.choice(b, (BOOTSTRAP_RESAMPLES, len(b)), replace=True).mean(axis=1)
    boot_diff = boot_b - boot_a
    abs_lower, abs_upper = np.quantile(boot_diff, [0.025, 0.975])
    pct_lower, pct_upper = np.quantile(100 * boot_diff / boot_a, [0.025, 0.975])

    # Cliff's delta, oriented like the time contrasts: P(B > A) - P(B < A).
    cliff_delta = ((b[:, None] > a).mean() - (b[:, None] < a).mean())
    # Eight JVMs per model give C(16, 8) = 12,870 distinct label assignments.
    # SciPy's bilateral convention is twice the smaller inclusive tail,
    # capped at one, with tolerance for floating-point ties. No random seed
    # or Monte Carlo correction is needed because enumeration is exhaustive.
    permutation = permutation_test(
        (a, b), lambda x, y, axis: y.mean(axis=axis) - x.mean(axis=axis),
        permutation_type="independent", vectorized=True,
        n_resamples=np.inf, alternative="two-sided",
    )
    return {
        "meanAMs": mean_a,
        "meanBMs": mean_b,
        "differenceMs": difference,
        "ciLowerMs": abs_lower,
        "ciUpperMs": abs_upper,
        "differencePct": 100 * difference / mean_a,
        "ciLowerPct": pct_lower,
        "ciUpperPct": pct_upper,
        "jvmCountA": len(a),
        "jvmCountB": len(b),
        "cliffsDeltaBMinusA": cliff_delta,
        "pValue": float(permutation.pvalue),
        "permutationCount": len(permutation.null_distribution),
    }


def holm_adjust(pvalues):
    """Holm step-down adjusted p-values, returned in the original order."""
    values = np.asarray(pvalues, dtype=float)
    if (values.ndim != 1 or values.size == 0 or not np.isfinite(values).all()
            or (values < 0).any() or (values > 1).any()):
        raise ValueError("Expected a non-empty vector of finite p-values in [0, 1]")
    order = np.argsort(values)
    adjusted = np.empty_like(values)
    adjusted[order] = np.minimum(
        1, np.maximum.accumulate(values[order] * np.arange(len(values), 0, -1))
    )
    return adjusted


def plot_comparisons(results, path):
    fig, ax = plt.subplots(figsize=(9, 3.7))
    positions = np.arange(len(results))
    ax.axvline(0, color="0.5", linestyle="--", linewidth=1)
    ax.hlines(positions, results["ciLowerPct"], results["ciUpperPct"],
              color="#205078", linewidth=2)
    ax.scatter(results["differencePct"], positions, color="#205078", zorder=3)
    labels = [f"{'I/O' if row.workload == 'IO' else row.workload} vs {row.modelA.title()}"
              for row in results.itertuples(index=False)]
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Time difference (%)\nNegative favours Coroutines; positive favours the comparator")
    ax.set_title("Coroutines vs comparator: mean time difference (95% bootstrap CI)")
    ax.grid(axis="x", alpha=0.2)
    save_plot(fig, path)


def main():
    parser = argparse.ArgumentParser(description="Final contrasts over independent JVM means.")
    parser.add_argument("--no-plot", action="store_true", help="Update only comparisons.csv; preserve the plot.")
    args = parser.parse_args()
    definitive_dir = PROJECT_ROOT / "results" / "definitive"
    rows = []
    for comparison in COMPARISONS:
        workload, campaign_id, model_a, tasks, workers = comparison
        a, b = load_jvm_means(definitive_dir, comparison)
        rows.append({
            "workload": workload, "campaignId": campaign_id, "protocolId": PROTOCOL_ID,
            "modelA": model_a, "modelB": "COROUTINES", "taskCount": tasks, "workerCount": workers,
            **compare_means(a, b),
        })
    results = pd.DataFrame(rows)
    # The family is exactly the three explicitly selected comparisons.
    results["pValueHolm"] = holm_adjust(results["pValue"])
    results["testMethod"] = "exact independent two-sided permutation of JVM means"
    output = PROJECT_ROOT / "analysis" / "output" / "final_statistics"
    output.mkdir(parents=True, exist_ok=True)
    results.to_csv(output / "comparisons.csv", index=False)
    if not args.no_plot:
        plot_comparisons(results, output / "comparisons.png")
    print(results.to_string(index=False))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
