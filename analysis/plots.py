
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "analysis" / "output"

MODELS = ["SEQUENTIAL", "THREADS", "POOL", "COROUTINES"]


def save_plot(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f"Saved: {path.name}")


def add_stddev(ax, x, y, deviations):
    """Draw whiskers only where a sample standard deviation is defined."""
    known = deviations.notna().to_numpy()
    if known.any():
        ax.errorbar(
            pd.Series(x).to_numpy()[known], y.to_numpy()[known],
            yerr=deviations.to_numpy()[known], fmt="none", ecolor="black", capsize=4,
        )


def plot_bar(stats, column, ylabel, title, path, error_column=None):
    stats = stats.set_index("model").reindex(MODELS).dropna(
        subset=[column]
    )

    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(stats))

    bars = ax.bar(
        x,
        stats[column],
    )
    if error_column is not None:
        add_stddev(ax, x, stats[column], stats[error_column])
        title += " (whiskers: ±1 SD across JVMs)"

    ax.bar_label(bars, fmt="%.2f", padding=3)
    ax.set_xticks(list(x), stats.index)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    save_plot(fig, path)


def plot_boxplot(runs, column, ylabel, title, path):
    models = [m for m in MODELS if m in runs["model"].values]
    data = [
        runs.loc[runs["model"] == model, column].dropna().values
        for model in models
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    # With fewer than five JVMs the individual values are more informative.
    positions = [i for i, values in enumerate(data, start=1) if len(values) >= 5]
    if positions:
        ax.boxplot([data[i - 1] for i in positions], positions=positions, showmeans=True, manage_ticks=False)
    ax.set_xticks(range(1, len(models) + 1), [f"{m}\n(n={len(v)})" for m, v in zip(models, data)])
    ax.set_xlim(0.5, len(models) + 0.5)
    title += " (points: individual JVMs)"

    # Show the actual independent JVM measurements
    for i, values in enumerate(data, start=1):
        ax.scatter(
            [i] * len(values),
            values,
            alpha=0.6,
            zorder=3
        )

    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    save_plot(fig, path)


def plot_line(stats, column, ylabel, title, path):
    fig, ax = plt.subplots(figsize=(9, 5))

    for model in MODELS:
        data = stats.loc[stats["model"] == model].sort_values(
            "taskCount"
        )

        if data.empty:
            continue

        ax.plot(
            data["taskCount"],
            data[column],
            marker="o",
            label=model
        )

    ax.set_title(title)
    ax.set_xlabel("Number of tasks")
    ax.set_ylabel(ylabel)
    ax.set_xticks(sorted(stats["taskCount"].unique()))
    ax.grid(alpha=0.3)
    ax.legend()

    save_plot(fig, path)



def plot_campaign(run_stats, model_stats, campaign_dir, kind):
    campaign_output = OUTPUT_DIR / kind / campaign_dir.parent.name / campaign_dir.name

    # Separate configurations with different worker counts
    for workers in sorted(model_stats["workerCount"].unique()):
        worker_stats = model_stats[
            model_stats["workerCount"] == workers
        ]
        worker_runs = run_stats[
            run_stats["workerCount"] == workers
        ]

        worker_output = campaign_output / f"workers_{workers}"

        # Compare models at the same task count
        for tasks in sorted(worker_stats["taskCount"].unique()):
            stats = worker_stats[
                worker_stats["taskCount"] == tasks
            ]
            runs = worker_runs[
                worker_runs["taskCount"] == tasks
            ]

            output = worker_output / f"tasks_{tasks}"

            plot_bar(
                stats,
                "meanMs",
                "Execution time (ms)",
                f"Mean Execution Time - {tasks} Tasks",
                output / "time_bar.png",
                error_column="stdDevMs"
            )

            plot_bar(
                stats,
                "meanPeakMiB",
                "Peak working set (MiB)",
                f"Mean Peak Memory - {tasks} Tasks",
                output / "memory_bar.png",
                error_column="stdDevPeakMiB"
            )

            plot_boxplot(
                runs,
                "meanMs",
                "Execution time (ms)",
                f"Execution Time Distribution - {tasks} Tasks",
                output / "time_boxplot.png"
            )

            plot_boxplot(
                runs,
                "peakMiB",
                "Peak working set (MiB)",
                f"Peak Memory Distribution - {tasks} Tasks",
                output / "memory_boxplot.png"
            )

        # Scaling plots require multiple task counts
        if worker_stats["taskCount"].nunique() > 1:
            plot_line(
                worker_stats,
                "meanMs",
                "Execution time (ms)",
                f"Execution Time vs Tasks - {workers} Workers",
                worker_output / "time_vs_tasks.png"
            )

            plot_line(
                worker_stats,
                "meanPeakMiB",
                "Peak working set (MiB)",
                f"Peak Memory vs Tasks - {workers} Workers",
                worker_output / "memory_vs_tasks.png"
            )

            # Throughput is currently calculated for IO workloads
            if worker_stats["workload"].iloc[0] == "IO":
                plot_throughput_vs_tasks(
                    worker_stats,
                    worker_output
                )


def plot_time_vs_workers(model_stats, output_dir):
    fig, ax = plt.subplots(figsize=(9, 5))

    for model in ["POOL", "COROUTINES"]:
        data = model_stats[
            model_stats["model"] == model
        ].sort_values("workerCount")

        ax.plot(data["workerCount"], data["meanMs"], marker="o", label=model)
        add_stddev(ax, data["workerCount"], data["meanMs"], data["stdDevMs"])

    ax.set_title(f"CPU Scalability - {model_stats['taskCount'].iloc[0]} Tasks")
    ax.set_xlabel("Number of Workers")
    ax.set_ylabel("Execution Time (ms; whiskers: ±1 SD across JVMs)")
    ax.set_xticks([1, 2, 4, 8])
    ax.grid(alpha=0.3)
    ax.legend()

    save_plot(fig, output_dir / "time_vs_workers.png")


def plot_speedup_vs_workers(model_stats, output_dir):
    fig, ax = plt.subplots(figsize=(9, 5))

    for model in ["POOL", "COROUTINES"]:
        data = model_stats[
            model_stats["model"] == model
        ].sort_values("workerCount")

        ax.plot(
            data["workerCount"],
            data["speedup"],
            marker="o",
            label=model
        )

    ax.set_title(f"CPU Speedup vs Workers - {model_stats['taskCount'].iloc[0]} Tasks")
    ax.set_xlabel("Number of Workers")
    ax.set_ylabel("Speedup")
    ax.set_xticks([1, 2, 4, 8])
    ax.grid(alpha=0.3)

    workers = sorted(model_stats["workerCount"].unique())

    ax.plot(
        workers,
        workers,
        linestyle="--",
        color="gray",
        label="Ideal Linear Speedup"
    )

    ax.legend()

    save_plot(fig, output_dir / "speedup_vs_workers.png")


def plot_efficiency_vs_workers(model_stats, output_dir):
    fig, ax = plt.subplots(figsize=(9, 5))

    for model in ["POOL", "COROUTINES"]:
        data = model_stats[
            model_stats["model"] == model
        ].sort_values("workerCount")

        ax.plot(
            data["workerCount"],
            data["efficiency"] * 100,
            marker="o",
            label=model
        )

    ax.set_title(f"CPU Parallel Efficiency vs Workers - {model_stats['taskCount'].iloc[0]} Tasks")
    ax.set_xlabel("Number of Workers")
    ax.set_ylabel("Parallel Efficiency (%)")
    ax.set_xticks([1, 2, 4, 8])
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)
    ax.legend()

    save_plot(fig, output_dir / "efficiency_vs_workers.png")



def plot_throughput_vs_tasks(model_stats, output_dir):
    fig, ax = plt.subplots(figsize=(9, 5))

    for model in MODELS:
        data = model_stats[
            model_stats["model"] == model
        ].sort_values("taskCount")

        if data.empty:
            continue

        ax.plot(data["taskCount"], data["meanThroughput"], marker="o", label=model)
        add_stddev(ax, data["taskCount"], data["meanThroughput"], data["stdDevThroughput"])

    ax.set_title("I/O Throughput vs Tasks")
    ax.set_xlabel("Number of HTTP Requests")
    ax.set_ylabel("Throughput (requests/s; whiskers: ±1 SD across JVMs)")
    ax.set_xticks(sorted(model_stats["taskCount"].unique()))
    ax.grid(alpha=0.3)
    ax.legend()

    save_plot(fig, output_dir / "throughput_vs_tasks.png")


