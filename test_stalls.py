"""v0.61 stall fixes: a slow bump always grabs the surface (no jittering in a crater or against a wall),
the recovery pulse never points back into a surface just bounced off, and after a long quiet spell the
waiting players (Hold zone, Support, lanes, guarding) go hunting so a round cannot sit idle to the time limit."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import random
import unittest
from pygame import Vector2 as V
import class_sweep
import tactics
import team_call
from characters import load_roster
from simulation import World, SURE_GRIP, RADIUS


def open_spot(world, margin=80):
    """A point well away from every rock and wall."""
    for x in range(200, int(world.width)-200, 40):
        for y in range(150, int(world.height)-150, 40):
            p = V(x, y)
            if all((p-c).length() > r+RADIUS+margin for c, r in world.islands): return p
    raise AssertionError('no open spot')


def lone(world):
    """The fighter to test with (the others play on; the tests last a fraction of a second)."""
    f = world.fighters[0]
    f.human = False
    return f


class SlowBumpTests(unittest.TestCase):
    def test_a_slow_bump_always_grabs_the_wall(self):
        for seed in range(6):
            w = World(seed=seed)
            f = lone(w)
            f.pos, f.vel, f.state = V(w.width/2, RADIUS+3), V(0, -(SURE_GRIP-20)), 'drifting'   # top wall, mid-arena
            f.cooldown = 1.5          # a recovery pulse's cooldown used to block every grab
            for _ in range(30):
                w.step()
                if f.state != 'drifting': break
            self.assertIn(f.state, ('anchored', 'sliding'), seed)

    def test_the_recovery_pulse_turns_away_from_a_surface_just_bounced_off(self):
        w = World(seed=3)
        f = lone(w)
        f.pos, f.vel, f.state, f.cooldown, f.direction = open_spot(w), V(0, 0), 'drifting', 0, -1
        f.bounce_normal, f.bounce_time = V(1, 0), w.time      # bounced off a surface facing right
        w.step()
        self.assertGreater(f.vel.x, 0)                        # pulsed away from it, not back into it
        g = World(seed=3)
        h = lone(g)
        h.pos, h.vel, h.state, h.cooldown, h.direction = open_spot(g), V(0, 0), 'drifting', 0, -1
        g.step()
        self.assertLess(h.vel.x, 0)                           # no recent bounce: the usual direction


class HuntingTests(unittest.TestCase):
    def test_hunting_starts_after_a_quiet_spell_not_in_the_opening(self):
        w = World(seed=1)
        w.time, w.last_attack = 25.0, 10.0
        self.assertTrue(tactics.hunting(w))
        w.last_attack = 20.0
        self.assertFalse(tactics.hunting(w))
        w.time, w.last_attack = 15.0, 0.0
        self.assertFalse(tactics.hunting(w))                  # opening approach left alone
        w.time, w.last_attack = 25.0, 10.0
        escort = next(f for f in w.fighters if f.team == 0)
        escort.role, escort.partner = 'Escort', next(f for f in w.fighters if f.team == 0 and f is not escort)
        self.assertFalse(tactics.hunting(w, escort))          # an Escort follows its partner instead
        escort.partner.alive = False
        self.assertTrue(tactics.hunting(w, escort))           # partner down: plays as Free, hunts

    def test_attacks_are_counted(self):
        w = World(seed=1)
        while w.attacks == 0 and w.time < 60: w.step()
        self.assertGreater(w.attacks, 0)
        self.assertAlmostEqual(w.last_attack, w.time, delta=.05)

    def test_a_former_stalemate_no_longer_sits_idle(self):
        # Seed 170 (Shatterbelt): before v0.61 two Hold Tanks, a Support Sniper and a Flank Assault sat
        # 63.5 s without an attack, until the time limit ended the round.
        # v0.70: the scenario is replayed without class powers (with them the round plays out differently and
        # never goes quiet long enough to need hunting); with powers it must not stall either.
        seed = 170
        drawn = random.Random(seed).sample(load_roster(extra_path=False), 10)
        for powers in (False, True):
            w = World(seed, map_index=class_sweep.ARENAS[seed % len(class_sweep.ARENAS)],
                      teams=[class_sweep.team('L', drawn[:5], 'mixed'), class_sweep.team('R', drawn[5:], 'mixed')],
                      powers=powers)
            w.call_mode[0] = w.call_mode[1] = team_call.AUTO
            longest, hunted = 0.0, False
            while not w.round_over:
                w.step()
                alive = [sum(f.alive and f.team == t for f in w.fighters) for t in (0, 1)]
                if 0 not in alive: longest = max(longest, w.time-w.last_attack)
                hunted = hunted or any(f.alive and 'hunting' in f.reason for f in w.fighters)
            self.assertLess(longest, 30, powers)
            # v1.13: roles keep to their job for 20 quiet seconds, so it may simply stay lively instead of hunting.
            if not powers: self.assertTrue(hunted or longest < tactics.QUIET_ROLE, longest)


if __name__ == '__main__':
    unittest.main()
