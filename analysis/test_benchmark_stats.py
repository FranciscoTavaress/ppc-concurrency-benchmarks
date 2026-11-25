import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from benchmark_stats import (
    MODELS, calculate_model_stats, calculate_speedup, calculate_timing_stats,
    combine_stats, load_campaign,
)
from compare_workers import compare_campaigns


class CampaignTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def campaign(self, workers=4, warmups=2, kind="exploratory", protocol="test-protocol"):
        path = self.root / kind / "cpu" / str(workers)
        path.mkdir(parents=True)
        (path / "COMPLETED.txt").touch()
        memory = [{
            "runId": f"run-{workers}-{model}", "workload": "CPU", "model": model,
            "taskCount": 16, "workerCount": workers, "warmupIterations": warmups,
            "measurementIterations": 2, "repetition": 1, "initialBytes": 100,
            "peakBytes": 200, "increaseBytes": 100,
        } for model in MODELS]
        timings = [
            {**{k: v for k, v in row.items() if not k.endswith("Bytes")},
             "iteration": i, "timeMs": (20 if row["model"] == "SEQUENTIAL" else 10)}
            for row in memory for i in (1, 2)
        ]
        pd.DataFrame(timings).to_csv(path / "timings.csv", index=False)
        pd.DataFrame(memory).to_csv(path / "memory.csv", index=False)
        if kind == "definitive":
            (path / "campaign.json").write_text(json.dumps({
                "kind": kind, "protocolId": protocol, "workload": "CPU",
                "taskCounts": [16], "workerCount": workers, "warmupIterations": warmups,
                "measurementIterations": 2, "repetitions": 1,
            }), encoding="utf-8")
        return path

    def change(self, path, file, fn):
        csv = path / file
        fn(pd.read_csv(csv)).to_csv(csv, index=False)

    def test_missing_run_id_in_either_file(self):
        for worker, file in ((2, "timings.csv"), (4, "memory.csv")):
            with self.subTest(file=file):
                path = self.campaign(worker)
                self.change(path, file, lambda x: x[x.runId != x.runId.iloc[0]])
                with self.assertRaisesRegex(ValueError, "Campaign .*runId mismatch"):
                    load_campaign(path)

    def test_metadata_mismatch(self):
        path = self.campaign()
        self.change(path, "memory.csv", lambda x: x.assign(taskCount=32))
        with self.assertRaisesRegex(ValueError, "metadata mismatch"):
            load_campaign(path)

    def test_duplicate_or_missing_iteration(self):
        for worker, update in ((2, lambda x: x.assign(iteration=1)), (4, lambda x: x.iloc[1:])):
            with self.subTest(worker=worker):
                path = self.campaign(worker)
                self.change(path, "timings.csv", update)
                with self.assertRaisesRegex(ValueError, "unique iteration indices"):
                    load_campaign(path)

    def test_invalid_times_or_memory(self):
        for worker, file, column, value, message in (
            (1, "timings.csv", "timeMs", float("inf"), "finite and positive"),
            (2, "timings.csv", "timeMs", 0, "finite and positive"),
            (4, "memory.csv", "peakBytes", 99, "inconsistent"),
            (8, "memory.csv", "increaseBytes", 99, "inconsistent"),
        ):
            with self.subTest(file=file, column=column, value=value):
                path = self.campaign(worker)
                self.change(path, file, lambda x: x.assign(**{column: value}))
                with self.assertRaisesRegex(ValueError, message):
                    load_campaign(path)

    def test_duplicate_memory_run_id(self):
        path = self.campaign()
        self.change(path, "memory.csv", lambda x: pd.concat([x, x.iloc[:1]]))
        with self.assertRaisesRegex(ValueError, "duplicate runId"):
            load_campaign(path)

    def test_combine_rejects_missing_run(self):
        timings, memory = load_campaign(self.campaign())
        with self.assertRaisesRegex(ValueError, "runId mismatch"):
            combine_stats(calculate_timing_stats(timings), memory.iloc[1:])

    def test_missing_baseline(self):
        timings, memory = load_campaign(self.campaign())
        runs = combine_stats(calculate_timing_stats(timings), memory)
        stats = calculate_model_stats(runs[runs.model != "SEQUENTIAL"])
        with self.assertRaisesRegex(ValueError, "Missing Sequential baseline"):
            calculate_speedup(stats)

    def test_legacy_grid_rejects_missing_model(self):
        path = self.campaign()
        for file in ("timings.csv", "memory.csv"):
            self.change(path, file, lambda x: x[x.model != "THREADS"])
        with self.assertRaisesRegex(ValueError, "legacy campaign grid"):
            load_campaign(path)

    def test_manifest_rejects_missing_configuration_from_both_files(self):
        path = self.campaign(kind="definitive")
        for file in ("timings.csv", "memory.csv"):
            self.change(path, file, lambda x: x[x.model != "THREADS"])
        with self.assertRaisesRegex(ValueError, "grid does not match"):
            load_campaign(path)

    def test_worker_campaigns_reject_different_warmups(self):
        paths = {w: self.campaign(w, warmups=3 if w == 8 else 2) for w in (1, 2, 4, 8)}
        with self.assertRaisesRegex(ValueError, "incompatible"):
            compare_campaigns(paths, "exploratory", self.root)

    def test_worker_campaigns_reject_mixed_kinds(self):
        paths = {w: self.campaign(w, kind="definitive" if w == 8 else "exploratory")
                 for w in (1, 2, 4, 8)}
        with self.assertRaisesRegex(ValueError, "expected a completed campaign directly under"):
            compare_campaigns(paths, "exploratory", self.root)

    def test_worker_campaigns_reject_different_protocols(self):
        paths = {w: self.campaign(w, kind="definitive", protocol="other" if w == 8 else "test")
                 for w in (1, 2, 4, 8)}
        with self.assertRaisesRegex(ValueError, "incompatible"):
            compare_campaigns(paths, "definitive", self.root)

    def test_worker_comparison_uses_matching_baseline(self):
        paths = {w: self.campaign(w) for w in (1, 2, 4, 8)}
        self.change(paths[8], "timings.csv", lambda x: x.assign(
            timeMs=x.timeMs.where(x.model != "SEQUENTIAL", 30)))
        stats = compare_campaigns(paths, "exploratory", self.root)
        pool = stats[stats.model.eq("POOL")].set_index("workerCount")
        self.assertEqual({1: 2.0, 2: 2.0, 4: 2.0, 8: 3.0}, pool.speedup.to_dict())
        self.assertTrue(stats.loc[stats.model.isin(["SEQUENTIAL", "THREADS"]), "efficiency"].isna().all())


if __name__ == "__main__":
    unittest.main()
