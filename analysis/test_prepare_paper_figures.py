import json
import tempfile
import unittest
from pathlib import Path

from prepare_paper_figures import CAMPAIGNS, PROTOCOL_ID, load_paper_stats


class PaperFigureCampaignTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        workload, campaign_id, tasks, workers, warmups, measurements = CAMPAIGNS[0]
        self.campaign = self.root / "results" / "definitive" / workload / campaign_id
        self.campaign.mkdir(parents=True)
        self.manifest = dict(kind="definitive", protocolId=PROTOCOL_ID,
                             workload=workload.upper(), taskCounts=tasks,
                             workerCount=workers, warmupIterations=warmups,
                             measurementIterations=measurements, repetitions=8)

    def test_missing_campaign_is_not_replaced_by_a_newer_one(self):
        (self.campaign.parent / "99999999-newer").mkdir()
        with self.assertRaisesRegex(ValueError, "missing COMPLETED.txt"):
            load_paper_stats(self.root)

    def test_rejects_incompatible_manifest(self):
        (self.campaign / "COMPLETED.txt").touch()
        for key, value in (("protocolId", "ppc-final-v1"), ("kind", "exploratory"),
                           ("taskCounts", [16]), ("workerCount", 2),
                           ("warmupIterations", 0), ("measurementIterations", 5),
                           ("repetitions", 7)):
            with self.subTest(key=key):
                manifest = dict(self.manifest, **{key: value})
                (self.campaign / "campaign.json").write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "incompatible paper campaign manifest"):
                    load_paper_stats(self.root)

    def test_requires_original_csvs_even_with_a_valid_manifest(self):
        (self.campaign / "COMPLETED.txt").touch()
        (self.campaign / "campaign.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "timings.csv"):
            load_paper_stats(self.root)


if __name__ == "__main__":
    unittest.main()
