import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/tv-deal-finder/scripts'))
from score import score

def run(**changes):
    return score(dict(dict(label='test',price=700,retail=1000,travel=0,cap=800,
                           away=False,exact=True,eligible=True,verified=True),**changes))

class Tests(unittest.TestCase):
    def test_edges(self):
        for p,s in [(500,10),(600,9),(700,8),(700.01,7),(850,6),(900,5)]:
            self.assertEqual(run(price=p)['score'],s)

    def test_trip(self):
        self.assertTrue(run(price=550,away=True,travel=50)['alert'])
        self.assertFalse(run(price=550,away=True,travel=51)['alert'])
        self.assertEqual(run(away=True,travel=51)['max_offer'],'549.00')

    def test_filters(self):
        for change in [dict(exact=False),dict(eligible=False),dict(cap=699),dict(verified=False)]:
            self.assertFalse(run(**change)['alert'])

    def test_invalid(self):
        for change in [dict(retail=0),dict(travel=-1),dict(price='NaN'),dict(exact='false')]:
            with self.assertRaises(ValueError):
                run(**change)
