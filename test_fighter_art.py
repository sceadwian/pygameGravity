"""v0.25 fighter bodies: every class and pose draws, and pose tracking never changes the simulation."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import copy
import unittest
import pygame as pg
import fighter_art as art
from fighter_classes import COLORS
from simulation import World


def snapshot(f):
    return {k: (tuple(v) if isinstance(v, pg.Vector2) else v) for k, v in vars(f).items()
            if isinstance(v, (int, float, str, bool, pg.Vector2))}


class FighterArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.init()

    def test_every_class_pose_and_action_draws(self):
        surface = pg.Surface((200, 200))
        for cls in COLORS:     # every class (v0.38 adds the Sniper)
            for pose in art.POSES:
                for action in (None, 'fire', 'heal', 'shield'):
                    for scale in (0.5, 1.0, 2.0):
                        surface.fill((0, 0, 0))
                        art.draw(surface, (100, 100), 30, scale, cls, art.kit_for((70, 223, 222)), pose,
                                 legs=-90, action=action, dead=pose == 'down', class_color=COLORS[cls])
                        self.assertNotEqual(surface.get_at((100, 100))[:3], (0, 0, 0), (cls, pose, action, scale))

    def test_kit_patterns_draw(self):
        surface = pg.Surface((120, 120))
        for pattern in art.PATTERNS:
            art.draw(surface, (60, 60), 0, 2, 'Assault', art.kit_for((255, 140, 99), (240, 240, 245), pattern), 'drifting')
        self.assertEqual(len(art.kit_for((1, 2, 3))['trim']), 3)

    def test_local_angle(self):
        self.assertAlmostEqual(art.local_angle(90, 0), -90)      # wall below a fighter facing right: its right side
        self.assertAlmostEqual(art.local_angle(-90, 0), 90)
        self.assertAlmostEqual(art.local_angle(180, 170), -10)

    def test_tracker_reads_only_and_sees_launches(self):
        world = World(42, map_index=0)
        tracker = art.PoseTracker()
        seen = set()
        for _ in range(120*12):
            world.step()
            before = [snapshot(f) for f in world.fighters]
            rng = copy.deepcopy(world.rng.getstate())
            for f in world.fighters:
                pose, facing, legs = tracker.pose(world, f)
                seen.add(pose)
                self.assertIn(pose, art.POSES)
            self.assertEqual(before, [snapshot(f) for f in world.fighters])
            self.assertEqual(rng, world.rng.getstate())
        self.assertTrue({'anchored', 'pushoff', 'drifting', 'catch'} <= seen, seen)


    def test_reactions_draw(self):
        surface = pg.Surface((200, 200))
        kit = art.kit_for((70, 223, 222))
        for cls in COLORS:     # every class (v0.38 adds the Sniper)
            for react in (dict(flinch=(1.0, 1)), dict(flinch=(.5, -1)), dict(reload=0.05), dict(reload=.6),
                          dict(reload=.95), dict(empty=True, blink=True), dict(empty=True, blink=False)):
                surface.fill((0, 0, 0))
                art.draw(surface, (100, 100), 0, 2, cls, kit, 'anchored', -90, react=react, class_color=COLORS[cls])
                self.assertGreater(sum(surface.get_at((x, 100))[0] > 0 for x in range(60, 140)), 5, (cls, react))
        art.draw_mag(surface, (20, 20), 45, 1, 128)

    def test_flinch_turns_away_from_the_shot(self):
        """A shot from the body's left twists it to the left and shifts it right (away from the shot)."""
        def centre(react):
            s = pg.Surface((200, 200), pg.SRCALPHA)
            art.draw(s, (100, 100), 0, 3, 'Assault', art.kit_for((70, 223, 222)), 'drifting', 180, react=react)
            r = s.get_bounding_rect()
            return pg.Vector2(r.center)
        still, hit = centre(None), centre(dict(flinch=(1.0, 1)))
        self.assertGreater(hit.y, still.y)        # facing right: the left side is screen-up, so it moves down

    def test_tracker_reactions_read_only(self):
        """Over 30 s the tracker reports flinches and reloads, drops magazines, and never touches the world."""
        world = World(7, map_index=0)
        tracker = art.PoseTracker()
        kinds, mags = set(), 0
        for _ in range(120*30):
            world.step()
            before = [snapshot(f) for f in world.fighters]
            rng = copy.deepcopy(world.rng.getstate())
            for f in world.fighters:
                pose, facing, legs = tracker.pose(world, f)
                kinds |= set(tracker.reactions(world, f, facing))
            mags = max(mags, len(tracker.spent_mags(world)))
            self.assertEqual(before, [snapshot(f) for f in world.fighters])
            self.assertEqual(rng, world.rng.getstate())
        self.assertTrue({'flinch', 'reload'} <= kinds, kinds)
        self.assertGreater(mags, 0)


if __name__ == '__main__': unittest.main()
