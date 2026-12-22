import tempfile
import unittest
from pathlib import Path
from simulation import World
from telemetry import Recorder
from telemetry_reader import read_run, report


class TelemetryTests(unittest.TestCase):
    def test_roundtrip_and_no_simulation_side_effects(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = World(), World()
            logger = Recorder(directory)
            logger.start(a)
            for _ in range(120):
                a.step(); logger.record(a); b.step()
            logger.close()
            self.assertEqual([f.pos for f in a.fighters], [f.pos for f in b.fighters])
            self.assertEqual(a.rng.getstate(), b.rng.getstate())
            records, bad = read_run(logger.path)
            self.assertEqual(bad, 0)
            self.assertEqual(records[-1]['type'], 'end')
            self.assertIn('Intention occupancy', report(logger.path))
            with logger.path.open('a') as file: file.write('{unfinished')
            self.assertEqual(read_run(logger.path)[1], 1)
            self.assertIn('incomplete', report(logger.path))
            old = logger.path
            logger.start(World(43)); logger.close()
            self.assertNotEqual(old, logger.path)

    def test_disabled_does_not_write(self):
        with tempfile.TemporaryDirectory() as directory:
            logger = Recorder(directory, enabled=False)
            logger.start(World()); logger.close()
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_polygon_geometry_and_damage_are_saved(self):
        from pygame import Vector2 as V
        from arena_maps import POLYGONS
        with tempfile.TemporaryDirectory() as directory:
            logger = Recorder(directory)
            world = World(map_index=7)
            logger.start(world)
            world.chip_terrain(0, V(257, 350))
            for _ in range(61): world.step()
            logger.record(world)
            logger.close()
            records, bad = read_run(logger.path)
            self.assertEqual(bad, 0)
            self.assertEqual(records[0]['terrain_polygons'][0], [list(p) for p in POLYGONS[7][0]])
            snapshots = [r for r in records if r['type'] == 'snapshot']
            self.assertTrue(snapshots[-1]['terrain_cuts'][0]['cuts'])

    def test_history_is_saved_now_and_then_and_at_the_end(self):
        # v1.14.1: a snapshot every half second, but the character history only every HISTORY_SECONDS.
        with tempfile.TemporaryDirectory() as directory:
            world, logger = World(), Recorder(directory)
            logger.start(world)
            saves, save = [], logger.save_history
            logger.save_history = lambda: (saves.append(world.time), save())
            while world.time < 6:
                world.step()
                logger.record(world)
            self.assertEqual([round(t) for t in saves], [5])
            logger.close()
            self.assertEqual(len(saves), 2)
            records, _ = read_run(logger.path)
            self.assertGreater(sum(r['type'] == 'snapshot' for r in records), 10)
