import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "skills/marketplace-deal-finder"
sys.path.insert(0, str(folder / "scripts"))
from deals import plan, process


class Deals(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.jobs = list(plan(dict(home="York", radius_km=40, cap=650, currency="GBP",
                                   other_cities=["Leeds"], targets=[dict(category="Camera", model="X body")])))
        self.row = dict(city="York", category="Camera", model="X body", currency="GBP",
                        price=600, travel=40, retail=1000, label="example", exact=True,
                        verified=True, eligible=True, signals=[], source="Example", listing_id="1",
                        url="https://example.org/item/1")

    def check(self, **kw):
        return process(self.db, self.jobs, [dict(self.row, **kw)])[0]

    def test_repeated(self):
        self.assertTrue(self.check()["alert"])
        self.assertFalse(self.check(url=self.row["url"]+"?ref=abc")["alert"])
        self.assertFalse(self.check(price=610)["alert"])
        drop = self.check(price=580)
        self.assertEqual(drop["previous_price"], "610")
        self.assertTrue(drop["alert"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM history").fetchone()[0], 3)

    def test_duplicate_and_conflict(self):
        self.assertEqual(len(process(self.db,self.jobs,[self.row,self.row])),1)
        with self.assertRaises(ValueError):
            process(self.db,self.jobs,[self.row,dict(self.row,price=200)])

    def test_risk(self):
        self.assertEqual(self.check(signals=["advance_payment"])["status"],"blocked")
        self.assertFalse(self.check(signals=["missing_proof"])["alert"])
        self.assertFalse(self.check(verified=False)["alert"])
        self.assertTrue(self.check()["alert"])
        self.assertFalse(self.check(exact=False)["alert"])

    def test_conflicting_specs_need_no_benchmark(self):
        row = dict(self.row, exact=False, signals=["seller_unverified"])
        del row["retail"]
        result = process(self.db, self.jobs, [row])[0]
        self.assertEqual(result["status"], "excluded")
        self.assertFalse(result["alert"])

    def test_boundaries(self):
        self.assertFalse(self.check(city="Leeds", away=False)["alert"])
        self.assertFalse(self.check(price=655, cap=1000)["alert"])
        for change in [dict(url="file:///tmp/x"),dict(signals=["unrecognized"]),
                       dict(currency="USD"),dict(model="other"),dict(travel=-5)]:
            with self.assertRaises(ValueError):
                self.check(**change)

    def test_legacy(self):
        sample = root/"skills/tv-deal-finder/profile.example.json"
        jobs = list(plan(json.loads(sample.read_text())))
        self.assertEqual(jobs[0]["model"], "LG C6H 77 inch")
        self.assertEqual(len(jobs),4)

    def test_standalone(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            dest = shutil.copytree(folder, Path(tmp)/"installed")
            def cli(action, data=""):
                return subprocess.run([sys.executable, str(dest/"scripts/deals.py"), action],
                                      input=data, text=True, capture_output=True, cwd=tmp)
            answers = "York\n40\nLeeds\nGBP\n650\nCamera\nX body\ny\nFurniture\nOak desk\nn\n"
            self.assertEqual(cli("setup",answers).returncode,0)
            self.assertNotEqual(cli("setup",answers).returncode,0)
            self.assertEqual(len(json.loads(cli("plan").stdout)),4)
            for expected in [True,False]:
                self.assertEqual(json.loads(cli("rank",json.dumps([self.row])).stdout)[0]["alert"],expected)
            self.assertEqual(len(json.loads(cli("history").stdout)),1)
