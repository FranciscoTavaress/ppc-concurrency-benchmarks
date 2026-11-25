import json

import pandas as pd
from scipy.stats import t


MODELS = ("SEQUENTIAL", "THREADS", "POOL", "COROUTINES")
WORKLOADS = ("CPU", "IO", "MIXED")
CONFIG = ["workload", "taskCount", "workerCount"]
RUN_METADATA = [*CONFIG, "model", "warmupIterations", "measurementIterations", "repetition"]
MEMORY_COLUMNS = ["initialBytes", "peakBytes", "increaseBytes"]


def _check_run_ids(timings, memory):
    for name, frame in (("timings.csv", timings), ("memory.csv", memory)):
        ids = frame["runId"].astype("string")
        if ids.isna().any() or ids.str.strip().eq("").any() or ids.ne(ids.str.strip()).any():
            raise ValueError(f"{name}: empty or malformed runId")
    if memory["runId"].duplicated().any():
        raise ValueError("memory.csv: duplicate runId")
    timing_ids, memory_ids = set(timings["runId"]), set(memory["runId"])
    if timing_ids != memory_ids:
        raise ValueError(
            f"runId mismatch: missing from timings.csv={sorted(memory_ids - timing_ids)[:5]}, "
            f"missing from memory.csv={sorted(timing_ids - memory_ids)[:5]}"
        )


def _integers(frame, columns, name):
    for col in columns:
        try:
            # Read these as text first to avoid rounding byte counts before validation.
            values = frame[col].astype("string")
            if not values.str.fullmatch(r"-?[0-9]+").fillna(False).all():
                raise ValueError
            frame[col] = values.astype("int64")
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{name}: {col} must contain integers in the int64 range") from exc


def load_campaign(campaign_dir):
    try:
        timings = pd.read_csv(campaign_dir / "timings.csv", dtype="string", keep_default_na=False)
        memory = pd.read_csv(campaign_dir / "memory.csv", dtype="string", keep_default_na=False)
        integers = ["taskCount", "workerCount", "warmupIterations", "measurementIterations", "repetition"]
        for name, frame, extra in (
            ("timings.csv", timings, ["iteration", "timeMs"]),
            ("memory.csv", memory, MEMORY_COLUMNS),
        ):
            if not isinstance(frame.index, pd.RangeIndex):
                raise ValueError(f"{name}: unexpected CSV fields")
            missing = set(["runId", *RUN_METADATA, *extra]) - set(frame.columns)
            if missing or frame.empty:
                raise ValueError(f"{name}: missing columns {sorted(missing)}" if missing else f"{name}: no rows")
            if not frame["workload"].isin(WORKLOADS).all() or not frame["model"].isin(MODELS).all():
                raise ValueError(f"{name}: invalid workload or model")
            _integers(frame, integers + [c for c in extra if c != "timeMs"], name)
            positive = ["taskCount", "workerCount", "measurementIterations", "repetition"]
            if frame[positive].le(0).any().any() or frame["warmupIterations"].lt(0).any():
                raise ValueError(f"{name}: invalid benchmark configuration")

        _check_run_ids(timings, memory)
        reference = memory.set_index("runId")[RUN_METADATA]
        aligned = reference.loc[timings["runId"]].reset_index(drop=True)
        matches = timings[RUN_METADATA].eq(aligned).all(axis=1)
        if not matches.all():
            raise ValueError(f"runId {timings.loc[~matches, 'runId'].iloc[0]}: metadata mismatch")

        times = pd.to_numeric(timings["timeMs"], errors="coerce")
        if not (times.gt(0) & times.lt(float("inf"))).fillna(False).all():
            raise ValueError("timings.csv: timeMs must be finite and positive")
        timings["timeMs"] = times.astype(float)
        initial, peak, increase = (memory[c] for c in MEMORY_COLUMNS)
        if not (initial.gt(0) & peak.ge(initial) & increase.eq(peak - initial)).all():
            raise ValueError("memory.csv: inconsistent initialBytes, peakBytes or increaseBytes")

        for run_id, group in timings.groupby("runId", sort=False):
            expected = int(group["measurementIterations"].iloc[0])
            iterations = group["iteration"]
            if (len(group) != expected or not iterations.is_unique
                    or iterations.min() != 1 or iterations.max() != expected):
                raise ValueError(f"runId {run_id}: expected {expected} measurements with unique iteration indices 1..{expected}")

        manifest = read_manifest(campaign_dir)
        if manifest is not None:
            _validate_manifest_grid(memory, manifest)
        else:
            _validate_legacy_grid(memory)
        return timings, memory
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Campaign {campaign_dir}: {exc}") from exc


def read_manifest(campaign_dir):
    path = campaign_dir / "campaign.json"
    if not path.exists():
        return None
    manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(manifest, dict):
        raise ValueError("campaign.json must contain an object")
    return manifest


def _validate_manifest_grid(memory, manifest):
    keys = ["workload", "taskCount", "workerCount", "model", "repetition"]
    repeats = manifest["repetitions"]
    tasks = manifest["taskCounts"]
    if type(repeats) is not int or repeats < 1 or len(memory) != repeats * len(tasks) * len(MODELS):
        raise ValueError("CSV grid does not match campaign.json")
    expected = {
        (manifest["workload"], task, manifest["workerCount"], model, rep)
        for task in tasks for model in MODELS for rep in range(1, repeats + 1)
    }
    actual = list(memory[keys].itertuples(index=False, name=None))
    if set(actual) != expected or len(set(actual)) != len(actual):
        raise ValueError("CSV grid does not match campaign.json")
    for col in ("warmupIterations", "measurementIterations"):
        if not memory[col].eq(manifest[col]).all():
            raise ValueError(f"{col} does not match campaign.json")


def _validate_legacy_grid(memory):
    # Without a manifest only the observed configurations and rounds are known.
    repetitions = sorted(memory["repetition"].unique())
    grid = memory.groupby([*CONFIG, "repetition", "model"]).size()
    configs = memory[CONFIG].drop_duplicates()
    if (any(rep != i for i, rep in enumerate(repetitions, 1))
            or len(grid) != len(configs) * len(repetitions) * len(MODELS)
            or not grid.eq(1).all()):
        raise ValueError("incomplete or duplicate legacy campaign grid")


def calculate_timing_stats(timings):
    return (
        timings.groupby(
            ["runId", *RUN_METADATA]
        )["timeMs"]
        .agg(
            meanMs="mean",
            medianMs="median",
            stdDevMs="std",
            measurements="count"
        )
        .reset_index()
    )


def combine_stats(timing_stats, memory):
    _check_run_ids(timing_stats, memory)
    run_stats = timing_stats.merge(
        memory[["runId", *RUN_METADATA, *MEMORY_COLUMNS]],
        on=["runId", *RUN_METADATA],
        how="left",
        indicator=True,
        validate="one_to_one"
    )

    if not run_stats.pop("_merge").eq("both").all():
        raise ValueError("Timing and memory metadata mismatch")
    run_stats["peakMiB"] = run_stats["peakBytes"] / (1024 ** 2)
    return run_stats


def calculate_throughput(run_stats):
    run_stats["throughput"] = (
        run_stats["taskCount"] / (run_stats["meanMs"] / 1000)
    )
    return run_stats


def calculate_speedup(run_stats):
    """Compare configuration-level means, with one equally weighted observation per JVM."""
    if "jvmCount" not in run_stats:
        raise ValueError("Calculate model statistics before calculating speedup")
    baselines = (
        run_stats[run_stats["model"] == "SEQUENTIAL"]
        .set_index(CONFIG)["meanMs"]
        .rename("sequentialMs")
        .reset_index()
    )

    run_stats = run_stats.merge(
        baselines,
        on=CONFIG,
        how="left",
        validate="many_to_one"
    )

    missing = run_stats["sequentialMs"].isna()
    if missing.any():
        keys = run_stats.loc[missing, CONFIG].drop_duplicates().to_dict("records")
        raise ValueError(f"Missing Sequential baseline for {keys}")
    run_stats["speedup"] = (
        run_stats["sequentialMs"] / run_stats["meanMs"]
    )
    return run_stats


def calculate_model_stats(run_stats):
    aggregations = {
        "meanMs": ("meanMs", "mean"),
        "stdDevMs": ("meanMs", "std"),
        "meanPeakMiB": ("peakMiB", "mean"),
        "stdDevPeakMiB": ("peakMiB", "std"),
        "jvmCount": ("runId", "count"),
    }

    if "throughput" in run_stats.columns:
        aggregations["meanThroughput"] = ("throughput", "mean")
        aggregations["stdDevThroughput"] = ("throughput", "std")

    return (
        run_stats.groupby(
            ["workload", "model", "taskCount", "workerCount"]
        )
        .agg(**aggregations)
        .reset_index()
    )


def calculate_confidence_intervals(model_stats):
    n = model_stats["jvmCount"]
    t_critical = t.ppf(0.975, df=n - 1)
    standard_error = model_stats["stdDevMs"] / n.pow(0.5)
    margin = t_critical * standard_error

    model_stats["ciLowerMs"] = model_stats["meanMs"] - margin
    model_stats["ciUpperMs"] = model_stats["meanMs"] + margin

    return model_stats
