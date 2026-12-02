import tempfile
import unittest
import sqlite3
from pathlib import Path
from pygame import Vector2 as V
from simulation import World
from rifle import clear_line, Bullet, update_bullets
from career_stats import CareerStore, career_report, database
from terrain import first_hit, key, Rock


class ProgressionTests(unittest.TestCase):
    def test_history_upsert_preserves_observations_without_double_count(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'history.sqlite3'
            store = CareerStore(path)
            w = World(); w.fighters[0].shots = 10; w.fighters[0].hits = 3
            store.update('run1', w, 'test', set())
            store.update('run1', w, 'test', set())
            with database(path) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM observations').fetchone()[0], 10)
            self.assertIn('No observations', career_report(path))
            w.round_over = True
            store.update('run1', w, 'test', set())
            self.assertIn('30%', career_report(path))
            self.assertIn('No observations', career_report(path, version='different'))
            store.update('run2', w, 'test', {f.character_id for f in w.fighters})
            with database(path) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM observations').fetchone()[0], 20)

    def test_chipping_changes_cover_and_releases_anchors(self):
        w = World()
        w.islands = [(V(300, 300), 30)]
        f = w.fighters[0]; f.pos = V(259, 300); f.normal = V(-1, 0); f.state = 'anchored'
        self.assertFalse(clear_line(w, V(200, 300), V(400, 300)))
        w.chip_terrain(0, V(270, 300), 14)
        self.assertEqual(f.state, 'drifting')
        self.assertEqual(w.islands[0][1], 30)
        self.assertEqual(w.islands[0][0], V(300, 300))
        rock = w.damaged_terrain[key(V(300, 300), 30)]
        self.assertTrue(rock.overlap(V(328, 300)))
        self.assertFalse(rock.overlap(V(272, 300)))
        for _ in range(40):
            t, index = first_hit(w, V(200, 300), V(400, 300), 2)
            if t is not None: w.chip_terrain(index, V(200+200*t, 300), 9)
        self.assertTrue(clear_line(w, V(200, 300), V(400, 300)))

    def test_severed_material_flakes_off(self):
        rock = Rock(V(100, 100), 30)
        flakes = []
        for y in range(65, 136, 4):
            _, detached = rock.carve(V(110, y), 5)
            flakes.extend(detached)
        self.assertTrue(flakes)
        self.assertFalse(rock.overlap(V(125, 100)))
        self.assertTrue(rock.overlap(V(80, 100)))

    def test_body_can_enter_large_notch_but_not_remaining_wall(self):
        w = World(); w.islands = [(V(300, 300), 50)]
        w.chip_terrain(0, V(250, 300), 25)
        rock = w.damaged_terrain[key(V(300, 300), 50)]
        f = w.fighters[0]; f.pos = V(255, 300)
        w.constrain(f, False)
        self.assertLess(f.pos.x, 270)
        self.assertFalse(rock.overlap(f.pos, 11))
        f.pos = V(285, 300)
        w.constrain(f, False)
        self.assertFalse(rock.overlap(f.pos, 11))

    def test_projectile_chips_obstacle_and_stops(self):
        w = World(); w.islands = [(V(300, 300), 30)]
        w.bullets = [Bullet(V(200, 300), V(1000, 0), w.fighters[0])]
        update_bullets(w, .1, {})
        self.assertEqual(w.terrain_hits, 1)
        self.assertEqual(w.bullets, [])
