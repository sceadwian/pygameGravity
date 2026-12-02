import tempfile
import unittest
from pathlib import Path
from career_stats import CareerStore
from telemetry_trends import metrics, load_observations, compilation_report
from simulation import World


class TrendTests(unittest.TestCase):
    def test_weighted_rates_and_zero_denominators(self):
        base = dict(run='a', character_id='one', seconds=60, kills=1, damage=100, died=0)
        rows = [dict(base, shots=10, hits=1), dict(base, run='b', shots=90, hits=81)]
        result = metrics(rows)
        self.assertEqual(result['hit_rate'], 82)
        self.assertEqual(result['damage_min'], 100)
        self.assertEqual(result['kills_min'], 1)
        self.assertEqual(result['runs'], 2)
        self.assertIsNone(metrics([])['hit_rate'])

    def test_filters_context_and_compilations(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'history.sqlite3'
            store = CareerStore(path)
            w = World(); w.time=60; w.round_over=True
            store.update('20261129_a', w, 'v1', set())
            store.update('20261129_b', w, 'v2', {w.fighters[0].character_id})
            w.round_over=False
            store.update('20261129_c', w, 'v1', set())
            self.assertEqual(len(load_observations(path)), 10)
            self.assertEqual(len(load_observations(path, include_manual=True)), 20)
            self.assertEqual(len(load_observations(path, include_partial=True)), 20)
            self.assertEqual(load_observations(path, version='missing'), [])
            self.assertEqual(load_observations(path, arena='missing'), [])
            self.assertEqual(len(load_observations(path, character_id=w.fighters[0].character_id)), 1)
            report = compilation_report(path, include_partial=True, include_manual=True)
            for phrase in ('MAP BREAKDOWN', 'ENGINE VERSION', 'TIME TREND', 'ATTRIBUTE BANDS', '3 runs;'):
                self.assertIn(phrase, report)
            self.assertIn('No matching records', compilation_report(path, version='missing'))
