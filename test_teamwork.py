import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
from pygame import Vector2 as V
from simulation import World, Fighter, Settings
from tactics import assess, observe_all, threat_positions, destination_score
from navigation import choose_route, surface_normal
from terrain import Rock, key, first_hit
from arena_maps import bounds, rect
from rifle import update_rifles
from tactical_metrics import accumulate, summary, comparison
from team_orders import choices
from teams import TeamStore
from career_stats import CareerStore
from telemetry_trends import load_observations, compilation_report


class TeamworkTests(unittest.TestCase):
    def scene(self):
        w = World()
        w.islands = []
        a = Fighter(1, 0, V(300, 350), short_name='AAA', character_id='A', wait=20)
        ally = Fighter(2, 0, V(300, 450), short_name='BBB', character_id='B', wait=20)
        enemy = Fighter(1, 1, V(700, 350), character_id='E', wait=20)
        w.fighters = [a, ally, enemy]
        return w, a, ally, enemy

    def test_support_priority_assigns_one_cover_partner(self):
        w, a, ally, enemy = self.scene()
        ally.reload = 5
        w.set_order(0, 'support', 2)
        assess(w, a, .4)
        self.assertEqual(a.intention, 'Cover teammate')
        self.assertIs(a.support_target, ally)
        self.assertTrue(a.hold_anchor)
        extra = Fighter(3, 0, V(250, 250))
        w.fighters.append(extra)
        assess(w, extra, .4)
        self.assertIsNot(extra.support_target, ally)
        w.set_order(0, 'support', 0)
        assess(w, a, .4)
        self.assertNotEqual(a.intention, 'Cover teammate')

    def test_reload_staggering_is_bounded_and_emergency_bypasses_it(self):
        w, a, ally, enemy = self.scene()
        a.ammo, ally.reload = 7, 5
        assess(w, a, .4)
        self.assertTrue(a.reload_waiting)
        self.assertFalse(a.reload_requested)
        self.assertEqual(a.intention, 'Cover teammate')
        w.time = 2.6
        assess(w, a, .4)
        self.assertTrue(a.reload_requested)
        self.assertFalse(a.reload_waiting)
        update_rifles(w, .01)
        self.assertGreater(a.reload, 6)
        w, a, ally, enemy = self.scene()
        a.ammo, ally.reload = 0, 5
        assess(w, a, .4)
        self.assertTrue(a.reload_requested)
        self.assertFalse(a.reload_waiting)

    def test_isolated_outnumbered_fighter_regroups(self):
        w, a, ally, enemy = self.scene()
        a.pos.update(100, 350)
        ally.pos.update(500, 500)
        w.fighters.append(Fighter(2, 1, V(400, 100)))
        assess(w, a, .4)
        self.assertEqual(a.intention, 'Regroup')
        self.assertIs(a.regroup_target, ally)
        self.assertTrue(a.regroup_pending)

    def test_spacing_changes_preferred_anchor(self):
        w, a, ally, enemy = self.scene()
        ally.pos.update(500, 350)
        a.intention = 'Regroup'
        a.regroup_target = ally
        a.radio_allies = [ally]
        # Equal travel, no known threats: compare only the requested spacing.
        near, far = V(360, 350), V(200, 350)
        w.set_order(0, 'spacing', 0)
        self.assertGreater(destination_score(w, a, near, 300), destination_score(w, a, far, 300))
        w.set_order(0, 'spacing', 2)
        self.assertLess(destination_score(w, a, near, 300), destination_score(w, a, far, 300))

    def test_hidden_enemy_memory_is_a_position_snapshot_and_expires(self):
        w, a, ally, enemy = self.scene()
        ally.alive = False
        observe_all(w)
        seen = enemy.pos.copy()
        enemy.pos.update(800, 350)
        w.islands = [(V(500, 350), 80)]
        w.time = 1
        observe_all(w)
        self.assertFalse(a.known_threats)
        self.assertEqual(threat_positions(w, a), [seen])
        w.time = 2.1
        observe_all(w)
        self.assertEqual(threat_positions(w, a), [])

    def test_two_leg_route_can_go_above_partition(self):
        w, a, ally, enemy = self.scene()
        w.width = 650
        enemy.alive = False
        a.pos, a.normal = V(11, 350), V(1, 0)
        ally.pos.update(550, 350)
        points = rect(230, 130, 50, 300)
        x, y, radius = bounds(points)
        center = V(x, y)
        w.islands = [(center, radius)]
        w.damaged_terrain = {key(center, radius): Rock.polygon(center, radius, points)}
        a.intention, a.regroup_target, a.radio_allies = 'Regroup', ally, [ally]
        candidates = []
        for target in (V(219, 350), V(180, 11)):
            heading = (target-a.pos).normalize()
            anchor, distance = w.ray_surface(a.pos+a.normal*.3, heading)
            candidates.append((destination_score(w, a, anchor, distance), heading, anchor, distance))
        chosen, route = choose_route(w, a, candidates)
        self.assertEqual(len(route), 2)
        self.assertLess(route[0].y, 15)
        self.assertGreater(route[1].x, 280)
        normal = surface_normal(w, route[0])
        self.assertGreater((route[1]-route[0]).normalize().dot(normal), .23)
        start = route[0]+normal*2
        hit, _ = first_hit(w, start, route[1], 11)
        self.assertTrue(hit is None or hit > .995)

    def test_tactical_measurements_and_old_history_denominators(self):
        w, a, ally, enemy = self.scene()
        ally.alive = False
        observe_all(w)
        accumulate(w, 1)
        self.assertEqual(a.tactical['exposed_seconds'], 1)
        self.assertEqual(a.tactical['isolated_seconds'], 1)
        a.reload, a.health = 2, 10
        w.damage_fighter(a, enemy, 12)
        w.damage_fighter(a, enemy, 12)
        self.assertEqual(a.tactical['reload_damage'], 10)
        self.assertEqual(a.tactical['isolated_deaths'], 1)
        report = '\n'.join(summary([{'context': {'tactical': a.tactical}}, {'context': {}}]))
        self.assertIn('1 / 2', report)
        self.assertIn('Exposed time: 100.0%', report)
        self.assertIn('no tactical', '\n'.join(summary([{'context': {}}])).lower())

    def test_regroup_requires_sustained_connection_and_manual_is_not_counted(self):
        w, a, ally, enemy = self.scene()
        a.regroup_pending = True
        observe_all(w)
        accumulate(w, .5)
        self.assertEqual(a.tactical['regroups'], 0)
        accumulate(w, .5)
        accumulate(w, 2)
        self.assertEqual(a.tactical['regroups'], 1)
        a.regroup_pending, a.human = True, True
        assess(w, a, .4)
        accumulate(w, 2)
        self.assertEqual(a.tactical['regroups'], 1)

    def test_metrics_persist_and_mixed_orders_are_labelled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'history.sqlite3'
            w = World()
            w.set_order(0, 'spacing', 0)
            for _ in range(50): w.step()
            w.set_order(0, 'support', 2)
            CareerStore(path).update('run', w, 'test', set())
            rows = load_observations(path, include_partial=True)
            self.assertTrue(rows[0]['context']['tactical']['sampled_seconds'] > 0)
            self.assertIn('Mixed instructions', '\n'.join(comparison(rows)))
            self.assertIn('TACTICAL MEASUREMENTS', compilation_report(path, include_partial=True))

    def test_manager_orders_survive_map_and_seed_restarts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            click = lambda r: pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=r.center)
            key_event = lambda key: pg.event.Event(pg.KEYDOWN, key=key)
            buttons = {(team, field, value): rect for team, field, value, label, rect in choices()}
            batches = iter([[key_event(pg.K_g)], [click(buttons[(0, 'spacing', 0)]), click(buttons[(1, 'support', 2)])],
                            [key_event(pg.K_ESCAPE)], [key_event(pg.K_RETURN)], [key_event(pg.K_n), key_event(pg.K_8)]])
            store_class = TeamStore
            with patch('team_builder.TeamStore', side_effect=lambda _, roster: store_class(path, roster)), \
                 patch('sys.argv', ['main.py', '--smoke', '--no-telemetry', '--smoke-seconds', '0.1']), \
                 patch('pygame.event.get', side_effect=lambda: next(batches, [])), patch('pygame.image.save'):
                state = runpy.run_path(str(Path(__file__).with_name('main.py')))
            w = state['world']
            self.assertEqual(w.spacing, [0, 1])
            self.assertEqual(w.support, [1, 2])
            self.assertEqual(w.seed, 43)
            self.assertEqual(w.map_index, 7)
            self.assertLess(w.time, .1)  # Menus did not advance the match.


if __name__ == '__main__': unittest.main()
