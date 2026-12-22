"""v0.63 animation: the body crouches before an automatic launch, squashes on landing and stretches in
fast flight (fighter_art.PoseTracker.squash); a muzzle glow, the Slinger's band and the Melee's lunge
afterimages and strike crescent (animation.py) follow the Effects setting. Drawing only."""
import hashlib
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
import unittest
import pygame as pg
from pygame import Vector2 as V
import animation
import fighter_art as art
from fighter_classes import COLORS, LUNGE_COOLDOWN
from simulation import World


class Recorder:
    """A stand-in canvas that counts what would be drawn."""
    def __init__(self): self.calls = []
    def circle(self, *a, **k): self.calls.append('circle')
    def line(self, *a, **k): self.calls.append('line')
    def polygon(self, *a, **k): self.calls.append('polygon')


def fighter(cls='Assault'):
    w = World(seed=4, random_classes='mixed')
    f = w.fighters[0]
    f.fighter_class, f.alive, f.human = cls, True, False
    f.pos, f.aim, f.vel = V(400, 300), V(1, 0), V()
    f.muzzle = f.strike_flash = f.lunge_timer = 0
    return w, f


class SquashTests(unittest.TestCase):
    def setUp(self):
        self.tracker = art.PoseTracker()

    def anchored(self, wait=.05, hold=False):
        w, f = fighter()
        f.state, f.normal, f.wait, f.hold_anchor, f.jolt = 'anchored', V(0, -1), wait, hold, 0
        self.tracker.pose(w, f)
        w.time += 1.0               # landed a while ago
        return w, f

    def test_crouch_before_an_automatic_launch(self):
        w, f = self.anchored(wait=.05)
        axis, along, across = self.tracker.squash(w, f)
        self.assertAlmostEqual(axis, -90)              # along the wall's normal
        self.assertLess(along, 1)                      # pressed toward the wall
        self.assertGreater(across, 1)

    def test_no_crouch_while_holding_or_waiting_long(self):
        w, f = self.anchored(wait=.05, hold=True)
        self.assertIsNone(self.tracker.squash(w, f))
        w, f = self.anchored(wait=.6)
        self.assertIsNone(self.tracker.squash(w, f))
        w, f = self.anchored(wait=.05)
        f.human = True                                 # a player launches when they choose
        self.assertIsNone(self.tracker.squash(w, f))

    def test_landing_squash_springs_back(self):
        w, f = fighter()
        f.state, f.normal, f.wait, f.hold_anchor = 'drifting', V(0, -1), 1, True
        self.tracker.pose(w, f)
        f.state = 'anchored'
        w.time += .01
        self.tracker.pose(w, f)
        first = self.tracker.squash(w, f)[1]
        w.time += .1
        later = self.tracker.squash(w, f)[1]
        w.time += .2
        self.assertLess(first, later)
        self.assertLess(later, 1)
        self.assertIsNone(self.tracker.squash(w, f))   # over after the landing time

    def test_stretch_only_in_fast_flight(self):
        w, f = fighter()
        f.state = 'drifting'
        f.vel = V(100, 0)
        self.assertIsNone(self.tracker.squash(w, f))
        f.vel = V(0, 700)
        axis, along, across = self.tracker.squash(w, f)
        self.assertAlmostEqual(axis, 90)
        self.assertGreater(along, 1)
        self.assertLess(across, 1)
        f.alive = False
        self.assertIsNone(self.tracker.squash(w, f))

    def test_squashed_body_draws_and_differs(self):
        pg.init()
        kit = art.kit_for((70, 200, 190))
        shots = []
        for sq in (None, (-90, .74, 1.1)):
            s = pg.Surface((120, 120))
            art.draw(s, (60, 60), 0, 3, 'Assault', kit, 'anchored', 90, squash=sq)
            shots.append(pg.image.tobytes(s, 'RGB'))
        self.assertNotEqual(shots[0], shots[1])
        self.assertTrue(any(shots[1]))


class ExtraTests(unittest.TestCase):
    def test_muzzle_glow_follows_the_shot_and_the_setting(self):
        for cls, glows in (('Assault', True), ('Sniper', True), ('Melee', False), ('Shock', False)):
            w, f = fighter(cls)
            f.muzzle = .06
            r = Recorder()
            animation.over(r, V(), f, COLORS[cls], 'full')
            self.assertEqual(bool(r.calls), glows, cls)
        w, f = fighter('Assault')
        f.muzzle = .06
        for level, drawn in (('off', False), ('light', True)):
            r = Recorder()
            animation.over(r, V(), f, COLORS['Assault'], level)
            self.assertEqual(bool(r.calls), drawn)
        f.muzzle = 0
        r = Recorder()
        animation.over(r, V(), f, COLORS['Assault'], 'full')
        self.assertFalse(r.calls)

    def test_slinger_band_and_muzzle_at_the_tip(self):
        w, f = fighter('Slinger')
        f.muzzle = .06
        r = Recorder()
        animation.over(r, V(), f, COLORS['Slinger'], 'light')
        self.assertGreaterEqual(r.calls.count('line'), 2)          # the two arms of the band
        tip = animation.tip_of(f)
        self.assertGreater(tip.x, f.pos.x+12)                       # out at the end of the gun

    def test_melee_lunge_afterimages_and_strike_crescent(self):
        w, f = fighter('Melee')
        f.state, f.vel, f.lunge_timer = 'drifting', V(500, 0), LUNGE_COOLDOWN-.05
        r = Recorder()
        animation.under(r, V(), f, COLORS['Melee'], 'full')
        self.assertEqual(r.calls.count('circle'), 3)
        f.lunge_timer = LUNGE_COOLDOWN-1.0                          # long after the lunge
        r = Recorder()
        animation.under(r, V(), f, COLORS['Melee'], 'full')
        self.assertFalse(r.calls)
        f.strike_flash, f.strike_dir = .2, V(1, 0)
        r = Recorder()
        animation.under(r, V(), f, COLORS['Melee'], 'full')
        self.assertIn('polygon', r.calls)
        r = Recorder()
        animation.under(r, V(), f, COLORS['Melee'], 'off')
        self.assertFalse(r.calls)

    def test_animation_never_changes_the_match(self):
        def run(drawn):
            w = World(seed=13, random_classes='mixed')
            tracker, r = art.PoseTracker(), Recorder()
            for _ in range(60*20):
                w.step()
                if drawn:
                    for f in w.fighters:
                        tracker.pose(w, f)
                        tracker.squash(w, f)
                        animation.under(r, V(), f, COLORS[f.fighter_class], 'full')
                        animation.over(r, V(), f, COLORS[f.fighter_class], 'full')
            return hashlib.sha256(json.dumps([(f.pos.x, f.pos.y, f.health, f.shots) for f in w.fighters]).encode()).hexdigest()
        self.assertEqual(run(False), run(True))


if __name__ == '__main__':
    unittest.main()
