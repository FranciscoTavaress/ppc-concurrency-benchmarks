import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

from benchmark_stats import MODELS
from final_statistics import COMPARISONS, PROTOCOL_ID, compare_means, holm_adjust, load_jvm_means, main


class FinalStatisticsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def campaign(self, campaign_id=None, **overrides):
        workload, explicit_id, _, tasks, workers = COMPARISONS[0]
        folder = self.root / workload.lower() / (campaign_id or explicit_id)
        folder.mkdir(parents=True)
        (folder / "COMPLETED.txt").touch()
        manifest = dict(kind="definitive", protocolId=PROTOCOL_ID, workload=workload,
                        taskCounts=[tasks], workerCount=workers, warmupIterations=1,
                        measurementIterations=2, repetitions=2)
        manifest.update(overrides)
        (folder / "campaign.json").write_text(json.dumps(manifest), encoding="utf-8")
        times, memory = [], []
        for model in MODELS:
            for rep in (1, 2):
                row = dict(runId=f"{model}-{rep}", workload=workload, model=model,
                           taskCount=tasks, workerCount=workers, warmupIterations=1,
                           measurementIterations=2, repetition=rep)
                memory.append(dict(row, initialBytes=100, peakBytes=200, increaseBytes=100))
                base = 20 if model == "POOL" else 10
                for i in (1, 2):
                    times.append(dict(row, iteration=i, timeMs=base + (rep - 1) * 4 + (i - 1) * 2))
        for name, rows in (("timings.csv", times), ("memory.csv", memory)):
            with (folder / name).open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
        return folder

    def test_selects_only_explicit_campaign_and_aggregates_by_jvm(self):
        self.campaign(campaign_id="99999999-newer", protocolId="wrong")
        self.campaign()
        a, b = load_jvm_means(self.root, COMPARISONS[0])
        self.assertEqual([21, 25], a.tolist())
        self.assertEqual([11, 15], b.tolist())

    def test_never_falls_back_to_another_campaign(self):
        self.campaign(campaign_id="99999999-newer")
        with self.assertRaisesRegex(ValueError, COMPARISONS[0][1] + ".*missing COMPLETED"):
            load_jvm_means(self.root, COMPARISONS[0])

    def test_rejects_incompatible_protocol_or_configuration(self):
        for overrides in ({"protocolId": "wrong"}, {"workerCount": 2}, {"taskCounts": [4]}):
            with self.subTest(overrides=overrides):
                campaign_id = f"fixture-{next(iter(overrides))}"
                self.campaign(campaign_id=campaign_id, **overrides)
                w, _, model, tasks, workers = COMPARISONS[0]
                with self.assertRaisesRegex(ValueError, "incompatible manifest"):
                    load_jvm_means(self.root, (w, campaign_id, model, tasks, workers))

    def test_rejects_csv_with_missing_measurement(self):
        path = self.campaign() / "timings.csv"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unique iteration indices"):
            load_jvm_means(self.root, COMPARISONS[0])

    def test_signed_differences_and_effect(self):
        for b, delta, pct, effect in ((8, -2, -20, -1), (12, 2, 20, 1), (10, 0, 0, 0)):
            with self.subTest(b=b):
                r = compare_means([10, 10], [b, b])
                self.assertEqual(delta, r["differenceMs"])
                self.assertEqual(pct, r["differencePct"])
                self.assertEqual((delta, delta), (r["ciLowerMs"], r["ciUpperMs"]))
                self.assertEqual((pct, pct), (r["ciLowerPct"], r["ciUpperPct"]))
                self.assertEqual(effect, r["cliffsDeltaBMinusA"])

    def test_bootstrap_is_reproducible_and_does_not_pair(self):
        a, b = [10, 20, 30, 40], [10, 20, 30, 40]
        r = compare_means(a, b)
        self.assertEqual(r, compare_means(a, b))
        self.assertLess(r["ciLowerMs"], 0)
        self.assertGreater(r["ciUpperMs"], 0)

    def test_exact_permutation_known_small_sample(self):
        # Six allocations of four observations: only two have |difference| >= 2.
        result = compare_means([1, 2], [3, 4])
        self.assertAlmostEqual(1 / 3, result["pValue"])
        self.assertEqual(6, result["permutationCount"])

    def test_exact_permutation_null_and_ties(self):
        self.assertEqual(1, compare_means([10, 10], [10, 10])["pValue"])
        self.assertEqual(1, compare_means([1, 2], [1, 2])["pValue"])

    def test_exact_permutation_eight_jvms_is_reproducible_and_symmetric(self):
        a, b = np.arange(1, 9), np.arange(9, 17)
        result = compare_means(a, b)
        self.assertEqual(12_870, result["permutationCount"])
        self.assertAlmostEqual(2 / 12_870, result["pValue"])
        self.assertEqual(result, compare_means(a, b))
        self.assertEqual(result["pValue"], compare_means(b, a)["pValue"])
        self.assertEqual(result["pValue"], compare_means(a[::-1], b[::-1])["pValue"])

    def test_holm_known_unsorted_family(self):
        np.testing.assert_allclose(holm_adjust([0.04, 0.01, 0.03]), [0.06, 0.03, 0.06])

    def test_holm_ties_clipping_and_single_value(self):
        np.testing.assert_allclose(holm_adjust([0.02, 0.02, 0.9]), [0.06, 0.06, 0.9])
        np.testing.assert_allclose(holm_adjust([0, 0.6, 1]), [0, 1, 1])
        np.testing.assert_allclose(holm_adjust([0.2]), [0.2])

    def test_main_writes_adjusted_family_and_preserves_plot(self):
        output = self.root / "analysis" / "output" / "final_statistics"
        output.mkdir(parents=True)
        plot = output / "comparisons.png"
        plot.write_bytes(b"existing figure")
        samples = [([1, 2], [3, 4]), ([1, 2], [1, 2]),
                   (np.arange(1, 9), np.arange(9, 17))]
        with (patch("final_statistics.PROJECT_ROOT", self.root),
              patch("final_statistics.load_jvm_means", side_effect=samples),
              patch("final_statistics.plot_comparisons") as draw,
              patch("sys.argv", ["final_statistics.py", "--no-plot"]),
              redirect_stdout(io.StringIO())):
            main()
        with (output / "comparisons.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(["CPU", "IO", "MIXED"], [r["workload"] for r in rows])
        np.testing.assert_allclose([float(r["pValueHolm"]) for r in rows],
                                   [2 / 3, 1, 6 / 12_870])
        draw.assert_not_called()
        self.assertEqual(b"existing figure", plot.read_bytes())

    def test_rejects_invalid_pvalues_and_jvm_samples(self):
        for values in ([], [np.nan], [np.inf], [-0.1], [1.1], [[0.1]]):
            with self.subTest(pvalues=values), self.assertRaises(ValueError):
                holm_adjust(values)
        for values in ([], [1], [1, np.nan], [1, np.inf], [0, 1], [[1, 2]]):
            with self.subTest(samples=values), self.assertRaises(ValueError):
                compare_means(values, [1, 2])


if __name__ == "__main__":
    unittest.main()

