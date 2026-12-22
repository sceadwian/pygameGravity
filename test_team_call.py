"""v0.30 (Stage 3c) team call: Push / Hold / Fall back from numbers and health, thresholds by mentality,
held at least 4 s, Auto for teams with roles and Off for random drafts (which then play as before)."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
from pathlib import Path
import random
import runpy
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
from characters import load_roster
from simulation import World
from teams import TeamStore
import roles as R
import team_call as C
import team_orders

CLASSES = ['Assault', 'Assault', 'Assault', 'Healer', 'Tank']
ROLES = ['Advance', 'Flank', 'Escort', 'Support', 'Hold']


def matchup(seed, roles_a=None, roles_b=None):
    ids = [c.character_id for c in random.Random(seed).sample(load_roster(extra_path=False), 10)]
    a = dict(id='A', name='A', members=ids[:5], classes=CLASSES, revision=1)
    b = dict(id='B', name='B', members=ids[5:], classes=CLASSES, revision=1)
    if roles_a: a['roles'] = roles_a
    if roles_b: b['roles'] = roles_b
    return [a, b]


class CallRuleTests(unittest.TestCase):
    def test_thresholds_follow_mentality_with_a_margin(self):
        # Aggressive pushes on even terms, Balanced needs +0.20, Defensive +0.35.
        self.assertEqual(C.wanted('Hold', 0, 1), 'Push')
        self.assertEqual(C.wanted('Hold', .19, 0), 'Hold')
        self.assertEqual(C.wanted('Hold', .20, 0), 'Push')
        self.assertEqual(C.wanted('Hold', .30, -1), 'Hold')
        self.assertEqual(C.wanted('Hold', -.15, -1), 'Fall back')
        self.assertEqual(C.wanted('Hold', -.30, 1), 'Hold')
        # Leaving a call needs the edge 0.1 back past its threshold.
        self.assertEqual(C.wanted('Push', .12, 0), 'Push')
        self.assertEqual(C.wanted('Push', .09, 0), 'Hold')
        self.assertEqual(C.wanted('Fall back', -.17, 0), 'Fall back')
        self.assertEqual(C.wanted('Fall back', -.14, 0), 'Hold')
        self.assertEqual(C.wanted('Push', -.25, 0), 'Fall back')

    def test_defaults_auto_for_role_teams_and_off_for_drafts(self):
        self.assertEqual(C.default_mode(None), C.OFF)
        self.assertEqual(C.default_mode(dict(roles=['Free']*5)), C.OFF)
        self.assertEqual(C.default_mode(dict(roles=['Free']*4+['Hold'])), C.AUTO)
        self.assertEqual(World(3, map_index=1).call_mode, [C.OFF, C.OFF])
        self.assertEqual(World(3, map_index=1, teams=matchup(3, ROLES)).call_mode, [C.AUTO, C.OFF])

    def test_strength_counts_health_and_readiness(self):
        w = World(2, map_index=1)
        self.assertAlmostEqual(C.edge(w, 0), 0)
        for f in w.fighters[5:7]: f.alive = False
        w.fighters[0].health = w.fighters[0].max_health/2
        w.fighters[1].reload = 1.0
        ours, theirs = .5+.7+3, 3
        self.assertAlmostEqual(C.edge(w, 0), (ours-theirs)/ours)
        self.assertEqual(C.explain(w, 0), '2 up, similar health')


class CallMatchTests(unittest.TestCase):
    def test_call_changes_hold_four_seconds_and_use_no_randomness(self):
        w = World(7, map_index=2, teams=matchup(7, ROLES, ROLES))
        w.mentalities = [1, -1]
        state = (w.rng.getstate(), w.combat_rng.getstate())
        for _ in range(120*2): C.update(w); w.ticks += 1; w.time += 1/120
        self.assertEqual((w.rng.getstate(), w.combat_rng.getstate()), state)
        self.assertEqual(w.calls, ['Push', 'Hold'])      # even numbers: only Aggressive pushes
        for f in w.fighters[:3]: f.alive = False         # now 2 v 5
        for _ in range(120*2): C.update(w); w.ticks += 1; w.time += 1/120
        self.assertEqual(w.calls[0], 'Push')             # still inside the first call's 4 s
        for _ in range(120*3): C.update(w); w.ticks += 1; w.time += 1/120
        self.assertEqual(w.calls, ['Fall back', 'Push'])
        self.assertEqual([c['call'] for c in w.call_history if c['team'] == 0], ['Push', 'Fall back'])
        self.assertIn('3 down', w.call_history[-1]['reason'] if w.call_history[-1]['team'] == 0 else
                      next(c['reason'] for c in reversed(w.call_history) if c['team'] == 0))

    def test_off_holds_and_switching_off_returns_to_hold(self):
        w = World(4, map_index=1)
        for _ in range(120*40):
            w.step()
            if w.round_over: break
        self.assertEqual(w.calls, ['Hold', 'Hold'])
        self.assertEqual(w.call_history, [])
        w = World(4, map_index=1, teams=matchup(4, ROLES))
        C.set_call(w, 0, 'Push', 'test')
        w.set_order(0, 'call_mode', C.OFF)
        self.assertEqual((w.calls[0], w.call_mode[0]), ('Hold', C.OFF))
        self.assertEqual(w.order_history[-1]['instruction'], 'call_mode')
        with self.assertRaises(ValueError): w.set_order(0, 'call_mode', 2)

    def test_role_zones_and_lines_move_with_the_call(self):
        from tactics import role_position
        w = World(5, map_index=2, teams=matchup(5, ['Hold', 'Advance', 'Flank', 'Support', 'Hold']))
        hold, adv, flank = w.fighters[0], w.fighters[1], w.fighters[2]
        forward = pg.Vector2(w.width*(R.HOLD_LINE+R.HOLD_BAND+.06), hold.home.y)
        self.assertFalse(R.in_zone(w, hold, forward))
        C.set_call(w, 0, 'Push', 'test')
        self.assertTrue(R.in_zone(w, hold, forward))
        far, middle = pg.Vector2(w.width*.7, adv.pos.y), pg.Vector2(w.width*.5, adv.pos.y)
        gain = lambda: role_position(w, adv, far, None, 'Advance')-role_position(w, adv, middle, None, 'Advance')
        self.assertGreater(gain(), 50)                         # Push: ground past the middle counts
        C.set_call(w, 0, 'Fall back', 'test')
        self.assertAlmostEqual(gain(), 0)                      # Fall back: nothing to gain past the middle
        x0, _, x1, _ = R.lane_rect(w, flank)
        self.assertAlmostEqual(x0, w.width*(R.FLANK_NEAR-.1))

    def test_call_moves_preferred_range_and_fall_back_prefers_own_side(self):
        from tactics import destination_score
        w = World(6, map_index=2)
        f = w.fighters[0]
        f.intention, f.support_target, f.regroup_target = 'Engage', None, None
        enemy = pg.Vector2(w.width*.75, w.height*.5)
        f.threat_memory = {'x': (enemy, w.time)}
        near, far = enemy-pg.Vector2(470, 0), enemy-pg.Vector2(590, 0)
        def gap():
            return destination_score(w, f, near, 300)-destination_score(w, f, far, 300)
        hold = gap()
        C.set_call(w, 0, 'Push', 'test')
        self.assertGreater(gap(), hold+40)
        C.set_call(w, 0, 'Fall back', 'test')
        self.assertLess(gap(), hold-40)


class CallScreenTests(unittest.TestCase):
    def test_orders_page_has_a_team_call_row(self):
        rows = [(team, field, value, label) for team, field, value, label, _ in team_orders.choices() if field == 'call_mode']
        self.assertEqual(rows, [(0, 'call_mode', 0, 'Off'), (0, 'call_mode', 1, 'Auto'),
                                (1, 'call_mode', 0, 'Off'), (1, 'call_mode', 1, 'Auto')])
        rect = next(r for team, field, value, _, r in team_orders.choices() if (team, field, value) == (1, 'call_mode', 0))
        event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)
        self.assertEqual(team_orders.handle(event, rect.center), ('order', (1, 'call_mode', 0)))

    def test_scoreboard_shows_a_call_chip_only_for_auto_teams(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            with patch('team_builder.TeamStore', side_effect=lambda _, roster: TeamStore(path, roster)), \
                 patch('team_call.default_mode', side_effect=[C.AUTO, C.OFF]*4), \
                 patch('sys.argv', ['main.py', '--smoke', '--no-telemetry', '--smoke-seconds', '0.2']), \
                 patch('pygame.event.get', return_value=[]), patch('pygame.image.save'):
                state = runpy.run_path(str(Path(__file__).with_name('main.py')))
        self.assertEqual(state['world'].call_mode, [C.AUTO, C.OFF])
        self.assertIn(('call', 0), state['L'])
        self.assertNotIn(('call', 1), state['L'])


if __name__ == '__main__': unittest.main()
