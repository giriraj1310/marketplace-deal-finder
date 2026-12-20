import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

scripts = Path(__file__).resolve().parents[1] / "skills/tv-deal-finder/scripts"
sys.path.insert(0, str(scripts))
from finder import plan, rank


class Profiles(unittest.TestCase):
    def setUp(self):
        self.p = dict(home="London", radius_km=20, other_cities=["Bath", "bath"],
                      currency="gbp", cap=650, targets=[dict(model="Example A", inches=42)])
        self.offer = dict(model="Example A", inches=42, city="Bath", currency="GBP",
                          label="A", price=600, retail=1000, travel=0, exact=True,
                          eligible=True, verified=True)

    def test_multiple_models(self):
        self.p["targets"].append(dict(model="Other", inches=90))
        jobs = plan(self.p)
        self.assertEqual(len(jobs), 4)
        self.assertEqual([j["away"] for j in jobs], [False, False, True, True])

    def test_profile_wins(self):
        for city, price, expected in [("Bath", 600, True), ("Bath", 601, False),
                                      ("London", 601, True), ("London", 651, False)]:
            offer = dict(self.offer, city=city, price=price, cap=900, away=False)
            self.assertEqual(rank(plan(self.p), [offer])[0]["alert"], expected)

    def test_wrong_market(self):
        for field, value in dict(city="Paris", currency="USD", inches=55, model="B").items():
            with self.assertRaises(ValueError):
                rank(plan(self.p), [{**self.offer, field:value}])

    def test_invalid(self):
        for field, value in dict(home=" ", radius_km=0, targets=[], cap=True).items():
            with self.assertRaises(ValueError):
                plan({**self.p, field:value})

    def test_init_preserves_edits(self):
        with tempfile.TemporaryDirectory() as folder:
            def cli(action):
                return subprocess.run([sys.executable, str(scripts/"finder.py"), action],
                                      cwd=folder, capture_output=True, text=True)
            self.assertEqual(cli("init").returncode, 0)
            Path(folder, "profile.json").write_text(json.dumps(self.p))
            self.assertNotEqual(cli("init").returncode, 0)
            self.assertEqual(json.loads(cli("plan").stdout), plan(self.p))
