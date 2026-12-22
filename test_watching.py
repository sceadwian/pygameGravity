"""v0.64 idle fixes: with nothing to shoot, a fighter faces the fight (its own threat reports, else what a
teammate in contact sees, else the enemy side) instead of staring at the wall; and a fighter holding its
spot with no enemy in sight for 8 s, while teammates fight out of its view, moves up to another spot its
role allows that sees the fight."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import unittest
from unittest import mock
from pygame import Vector2 as V
import rifle
import roles as R
import tactics
from simulation import World


def setup(seed=3):
    w = World(seed=seed)
    w.time = 40.0
    w.last_attack = w.time      # a fight is on (no v0.61 hunting)
    f, mate = w.fighters[0], w.fighters[1]
    enemy = next(p for p in w.fighters if p.team != f.team)
    for p in w.fighters:
        p.human = False
        p.known_threats, p.threat_memory, p.last_hit_time = [], {}, -10
    return w, f, mate, enemy


class FacingTests(unittest.TestCase):
    def test_fight_point_prefers_own_reports_then_teammates(self):
        w, f, mate, enemy = setup()
        self.assertIsNone(rifle.fight_point(w, f))                         # nobody fighting
        mate.known_threats = [enemy]
        self.assertEqual(rifle.fight_point(w, f), enemy.pos)               # a teammate's call-out
        mine = V(123, 456)
        f.threat_memory = {1: (mine, w.time-.5)}
        self.assertEqual(rifle.fight_point(w, f), mine)                    # own report first
        f.threat_memory = {1: (mine, w.time-5)}
        self.assertEqual(rifle.fight_point(w, f), enemy.pos)               # stale reports are ignored
        mate.known_threats, mate.last_hit_time = [], w.time-1
        self.assertEqual(rifle.fight_point(w, f), mate.pos)                # a teammate just shot by someone unseen

    def test_idle_facing_turns_to_the_fight_or_the_enemy_side(self):
        w, f, mate, enemy = setup()
        side = rifle.idle_facing(w, f)
        self.assertEqual(side, V(1 if f.team == 0 else -1, 0))
        mate.known_threats = [enemy]
        look = rifle.idle_facing(w, f)
        self.assertAlmostEqual(look.angle_to(enemy.pos-f.pos) % 360, 0, delta=.01)

    def test_an_anchored_fighter_with_no_target_turns_toward_the_fight(self):
        w, f, mate, enemy = setup()
        f.state, f.vel = 'anchored', V()
        f.angle = (V(1, 0).angle_to(-(enemy.pos-f.pos))) % 360            # facing straight away
        mate.known_threats = [enemy]
        with mock.patch.object(rifle, 'aware_of', return_value=False):    # nothing it can shoot
            for _ in range(240): rifle.update_rifles(w, 1/120)
        error = abs((rifle.facing(f).angle_to(enemy.pos-f.pos)+180) % 360-180)
        self.assertLess(error, 10)


class WatchingTests(unittest.TestCase):
    def holder(self, blocked=True):
        w, f, mate, enemy = setup()
        f.state, f.hold_anchor, f.intention = 'anchored', True, 'Engage'
        f.last_contact = w.time-9
        mate.known_threats = [enemy]
        return w, f, mate, enemy, mock.patch.object(tactics, 'clear_line', return_value=not blocked)

    def test_a_quiet_holder_moves_up_when_the_fight_is_out_of_view(self):
        w, f, mate, enemy, view = self.holder()
        with view: tactics.watching(w, f, [])
        self.assertFalse(f.hold_anchor)
        self.assertEqual(f.watch_point, enemy.pos)
        self.assertIn('moving up', f.reason)
        f.hold_anchor = True                       # the next decision keeps it moving until it launches
        with view: tactics.watching(w, f, [])
        self.assertFalse(f.hold_anchor)
        f.launches += 1                            # launched: done
        with view: tactics.watching(w, f, [])
        self.assertIsNone(f.watch_point)

    def test_it_stays_when_it_can_see_the_fight_or_saw_an_enemy_recently(self):
        w, f, mate, enemy, view = self.holder(blocked=False)
        with view: tactics.watching(w, f, [])
        self.assertTrue(f.hold_anchor)                                    # the fight is in view already
        w, f, mate, enemy, view = self.holder()
        f.last_contact = w.time-3
        with view: tactics.watching(w, f, [])
        self.assertTrue(f.hold_anchor)                                    # not quiet long enough
        w, f, mate, enemy, view = self.holder()
        mate.known_threats = []
        with view: tactics.watching(w, f, [])
        self.assertTrue(f.hold_anchor)                                    # nobody on the team is fighting
        w, f, mate, enemy, view = self.holder()
        f.watch_moved = w.time-2
        with view: tactics.watching(w, f, [])
        self.assertTrue(f.hold_anchor)                                    # moved up a moment ago
        w, f, mate, enemy, view = self.holder()
        f.intention = 'Restock medkit'
        with view: tactics.watching(w, f, [])
        self.assertTrue(f.hold_anchor)                                    # a Healer restocking stays put

    def test_seeing_an_enemy_records_contact(self):
        w, f, mate, enemy = setup()
        f.think_timer = 0
        f.known_threats = [enemy]
        with mock.patch.object(tactics, 'observe_all'):
            tactics.assess(w, f, 1/120, observed=True)
        self.assertEqual(f.last_contact, w.time)

    def test_spots_with_a_view_of_the_fight_score_better_but_the_zone_still_wins(self):
        w, f, mate, enemy = setup()
        self.assertEqual(tactics.watch_bonus(w, f, V(500, 300)), 0)
        f.watch_point = V(1000, 300)
        with mock.patch.object(tactics, 'clear_line', side_effect=lambda world, a, b: a.x > 600):
            self.assertGreater(tactics.watch_bonus(w, f, V(700, 300)), tactics.watch_bonus(w, f, V(400, 300)))
        # A Hold player moving up still prefers its home zone to a spot outside it nearer the fight.
        f.role, f.intention, f.known_threats, f.threat_memory = 'Hold', 'Engage', [], {}
        f.home = R.home_spot(w, f.team, f.pos.y)
        inside = V(w.width*R.HOLD_LINE if f.team == 0 else w.width*(1-R.HOLD_LINE), f.pos.y)
        outside = V(w.width*.75 if f.team == 0 else w.width*.25, f.pos.y)
        f.watch_point = outside+V(60 if f.team == 0 else -60, 0)
        self.assertGreater(tactics.destination_score(w, f, inside, 300), tactics.destination_score(w, f, outside, 300))


if __name__ == '__main__':
    unittest.main()
