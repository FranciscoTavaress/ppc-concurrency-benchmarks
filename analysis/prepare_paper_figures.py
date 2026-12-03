"""Regenerate the paper's three vector figures from explicit definitive CSVs.

Run from any directory. No benchmarks or statistical result files are written.
The plotting settings reproduce the original paper figures.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from benchmark_stats import (
    calculate_model_stats, calculate_speedup, calculate_timing_stats,
    combine_stats, load_campaign, read_manifest,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROTOCOL_ID = "PPC-FINAL-V1"
# Explicit campaign IDs prevent selecting later exploratory or definitive runs.
CAMPAIGNS = (
    ("cpu", "20261118-122810-63973459", [32], 1, 5, 10),
    ("cpu", "20261118-122854-d76bd846", [32], 2, 5, 10),
    ("cpu", "20261118-122929-965e86da", [32], 4, 5, 10),
    ("cpu", "20261118-122958-4c352584", [32], 8, 5, 10),
    ("io", "20261118-125310-71561cb5", [10, 50, 100], 4, 3, 5),
    ("mixed", "20261118-132447-50fa82a3", [2, 4, 8], 4, 3, 5),
)


def load_paper_stats(project_root):
    frames = {}
    for workload, campaign_id, tasks, workers, warmups, measurements in CAMPAIGNS:
        campaign = project_root / "results" / "definitive" / workload / campaign_id
        if not (campaign / "COMPLETED.txt").is_file():
            raise ValueError(f"{campaign}: missing COMPLETED.txt")
        manifest = read_manifest(campaign)
        expected = dict(kind="definitive", protocolId=PROTOCOL_ID,
                        workload=workload.upper(), taskCounts=tasks,
                        workerCount=workers, warmupIterations=warmups,
                        measurementIterations=measurements, repetitions=8)
        if manifest is None or any(manifest.get(k) != v for k, v in expected.items()):
            raise ValueError(f"{campaign}: incompatible paper campaign manifest")
        timings, memory = load_campaign(campaign)
        jvms = combine_stats(calculate_timing_stats(timings), memory)
        frames[campaign_id] = calculate_speedup(calculate_model_stats(jvms))
    return frames


def plot_paper_figures(frames, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 8.5, "axes.labelsize": 8.5,
                         "legend.fontsize": 8, "pdf.fonttype": 42,
                         "lines.linewidth": 1.3, "lines.markersize": 4})
    styles = {"SEQUENTIAL": ("Sequential", "#0072B2", "o"),
              "THREADS": ("Threads", "#D55E00", "s"),
              "POOL": ("Pool", "#009E73", "^"),
              "COROUTINES": ("Coroutines", "#CC79A7", "D")}

    fig, ax = plt.subplots(figsize=(3.35, 2.05), layout="constrained")
    scaling = pd.concat([frames[campaign_id] for workload, campaign_id, *_ in CAMPAIGNS
                         if workload == "cpu"])
    for model in ("POOL", "COROUTINES"):
        data = scaling[scaling.model == model].sort_values("workerCount")
        label, color, marker = styles[model]
        ax.plot(data.workerCount, data.speedup, marker=marker, color=color, label=label)
    ax.plot([1, 8], [1, 8], "--", color="0.4", label="Ideal: S = workers")
    ax.set(xlabel="Workers", ylabel="Speedup face a Sequential",
           xticks=[1, 2, 4, 8], ylim=(0, 8.5))
    ax.grid(alpha=.2)
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(output_dir / "cpu-speedup.pdf")
    plt.close(fig)

    for workload, campaign_id, *_ in CAMPAIGNS:
        if workload == "cpu":
            continue
        data = frames[campaign_id]
        fig, ax = plt.subplots(figsize=(3.35, 2.05), layout="constrained")
        for model, (label, color, marker) in styles.items():
            selected = data[data.model == model].sort_values("taskCount")
            ax.errorbar(selected.taskCount, selected.meanMs, yerr=selected.stdDevMs,
                        capsize=2, marker=marker, color=color, label=label)
        ax.set(xlabel="Pedidos HTTP" if workload == "io" else "Tarefas",
               ylabel="Tempo de execução (ms)", xticks=sorted(data.taskCount.unique()))
        if workload == "io":
            ax.set_yscale("log")
            ax.set_ylabel("Tempo de execução (ms, escala log)")
            ax.set_ylim(80, 14000)
            ax.set_yticks([100, 1000, 10000], ["100", "1000", "10000"])
        else:
            ax.set_ylim(0, 1800)
        ax.grid(alpha=.2, which="major")
        ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1),
                  borderaxespad=0, columnspacing=.8, handletextpad=.4)
        fig.savefig(output_dir / f"{workload}-time.pdf")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "paper" / "figures",
                        help="Destination for the three PDFs (default: paper/figures).")
    args = parser.parse_args()
    frames = load_paper_stats(PROJECT_ROOT)
    plot_paper_figures(frames, args.output_dir)
    print(f"Generated cpu-speedup.pdf, io-time.pdf, mixed-time.pdf in {args.output_dir}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
