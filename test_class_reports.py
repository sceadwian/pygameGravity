"""v0.20: class telemetry in saved history, per-minute career columns, class report, perf overlay."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from career_stats import CareerStore, career_report
from telemetry_trends import load_observations, class_performance, compilation_report
from simulation import World
from perf_overlay import PerfMeter


class ClassReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'history.sqlite3'  # sandbox: never the real history

    def mixed_match(self):
        w = World(43, map_index=0, random_classes='mixed')
        while not w.round_over: w.step()
        return w

    def test_class_telemetry_is_saved_and_reported(self):
        w = self.mixed_match()
        CareerStore(self.path).update('run-a', w, '0.20.0', set())
        rows = load_observations(self.path)
        self.assertEqual(len(rows), 10)
        ctx = {r['character_id']: r['context'] for r in rows}
        for f in w.fighters:
            c = ctx[f.character_id]
            self.assertAlmostEqual(c['damage_taken'], f.damage_taken)
            self.assertEqual(c['heal_saves'], f.heal_saves)
            self.assertIn('intention_time', c)
            self.assertAlmostEqual(sum(c['intention_time'].values()), f.tactical['sampled_seconds'], places=6)
        lines = class_performance(rows)
        self.assertTrue(any(line.startswith('Healer') for line in lines))
        self.assertTrue(any(line.startswith('Tank') for line in lines))
        self.assertIn('CLASS PERFORMANCE', compilation_report(self.path))
        self.assertEqual(class_performance([])[1], 'No v0.20 class telemetry in these records yet.')

    def test_career_report_uses_per_minute_rates(self):
        w = self.mixed_match()
        CareerStore(self.path).update('run-a', w, '0.20.0', set())
        text = career_report(self.path)
        self.assertIn('Shots/m', text)
        self.assertIn('K/min', text)
        self.assertIn('Catch%', text)
        f = max(w.fighters, key=lambda f: f.shots)
        alive = f.died_at if not f.alive else w.time
        line = next(l for l in text.splitlines() if l.startswith(f.character_id))
        self.assertIn(f'{f.shots*60/alive:.2f}', line)

    def test_perf_overlay_draws_and_hides(self):
        pg.init()
        meter = PerfMeter()
        meter.window_start -= 1  # pretend half a second has passed
        meter.start('sim'); meter.stop('sim')
        meter.frame(2)
        self.assertGreater(meter.shown['fps'], 0)
        surface = pg.Surface((1920, 1080))
        meter.draw(surface, pg.font.SysFont('consolas', 12), (1440, 860))
        self.assertGreater(pg.mask.from_threshold(surface, (98, 118, 138), (40, 40, 40, 255)).count(), 0)
        blank = pg.Surface((1920, 1080))
        meter.visible = False
        meter.draw(blank, pg.font.SysFont('consolas', 12), (1440, 860))
        self.assertEqual(pg.mask.from_threshold(blank, (98, 118, 138), (40, 40, 40, 255)).count(), 0)


if __name__ == '__main__': unittest.main()
