"""v0.41 (Stage 6d): the Shock, its arc and the jolt. Every file written here lives in a temporary folder."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import random
import sqlite3
import tempfile
import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, STEP
from characters import load_roster
from career_stats import CareerStore
from fighter_classes import (apply_class, CLASSES, SHOCK_DAMAGE, ARC_RANGE, JOLT_TIME, JOLT_GUARD, valid_classes)
from rifle import update_rifles
from abilities import update_shields
from tactics import nearly_empty, low_on_ammo
import melee
import shock
import match_report
import roles as R
import team_builder


def fighter(pos, team=0, cls='Shock', state='anchored', fit=50, **kw):
    f = Fighter(1+team, team, V(pos), short_name=f'T{team}{pos[0]}', character_id=f'T{team}{pos[0]}', wait=99,
                state=state, **kw)
    f.ratings = {'shock_fit': fit, 'melee_fit': 50, 'tank_fit': 50}
    f.source_attributes = {'strength': 50}
    apply_class(f, cls)
    return f


def scene(*fighters):
    w = World()
    w.islands = []
    w.damaged_terrain = {}
    w.fighters = list(fighters)
    return w


def run(w, seconds, tick=True):
    """Weapons only (no thinking, no movement); jolt timers tick as in World.step."""
    for _ in range(int(seconds/STEP)):
        for f in w.fighters:
            if tick and f.jolt_guard > 0: shock.tick(f, STEP)
        update_rifles(w, STEP)


class ShockClassTests(unittest.TestCase):
    def test_equipment_and_fit(self):
        self.assertIn('Shock', CLASSES)
        self.assertTrue(valid_classes(['Shock']*5))
        low, high = fighter((0, 0), fit=1), fighter((0, 0), fit=99)
        self.assertEqual((low.weapon, low.weapon_range, low.magazine), ('Arc', ARC_RANGE, 6))
        self.assertAlmostEqual(low.hit_damage, SHOCK_DAMAGE[0])
        self.assertAlmostEqual(high.hit_damage, SHOCK_DAMAGE[1])
        low.ammo = 0
        self.assertFalse(nearly_empty(low) or low_on_ammo(low, -1))       # the cell recharges by itself
        self.assertLess(low.reload_duration, 2.5)
        for c in load_roster()[:20]: self.assertTrue(1 <= c.ratings['shock_fit'] <= 99)
        self.assertIn('fit:Shock', [c[0] for c in team_builder.COLUMNS])


class ArcTests(unittest.TestCase):
    def test_arc_hits_jolts_and_fires_no_bullets(self):
        s, e = fighter((100, 350)), fighter((300, 350), team=1, cls='Assault', state='drifting', angle=0)
        w = scene(s, e)
        run(w, .6)
        self.assertGreaterEqual(s.arcs, 1)
        self.assertEqual(s.arcs, s.shots)
        self.assertFalse(any(b.owner is s for b in w.bullets))
        self.assertGreater(s.arc_hits, 0)
        self.assertAlmostEqual(e.damage_taken, s.hit_damage*s.arc_hits, places=4)
        self.assertEqual((s.jolts, e.times_jolted), (1, 1))
        self.assertAlmostEqual(s.jolt_time, JOLT_TIME)
        self.assertTrue(w.arcs)                                         # drawn for a moment

    def test_reach_rock_and_teammates(self):
        s = fighter((100, 350))
        far = fighter((100+ARC_RANGE+40, 350), team=1, cls='Assault')
        w = scene(s, far)
        self.assertIsNone(shock.fire_arc(w, s, V(1, 0)))                 # out of reach
        near = fighter((260, 350), team=1, cls='Assault')
        ally = fighter((170, 350), cls='Assault')
        w.fighters += [near, ally]
        w.islands = [(V(200, 350), 20)]
        self.assertIsNone(shock.fire_arc(w, s, V(1, 0)))                 # rock in the way
        w.islands = []
        self.assertIs(shock.fire_arc(w, s, V(1, 0)), near)               # passes its teammate by
        self.assertEqual(ally.health, ally.max_health)
        self.assertIsNone(shock.fire_arc(w, s, V(0, 1)))                 # a miss

    def test_jolt_stops_firing_for_a_while_then_guards(self):
        a, e = fighter((100, 350), cls='Assault'), fighter((300, 350), team=1, cls='Assault', state='drifting')
        s = fighter((400, 350), team=1)
        w = scene(a, e, s)
        self.assertTrue(shock.jolt(w, s, a))
        self.assertFalse(shock.jolt(w, s, a))                           # still jolted / guarded
        run(w, JOLT_TIME-.05)
        self.assertEqual(a.shots, 0)
        run(w, .6)
        self.assertGreater(a.shots, 0)                                  # fires again once the jolt is over
        self.assertFalse(shock.jolt(w, s, a))                           # ... but cannot be jolted yet
        run(w, JOLT_GUARD)
        self.assertTrue(shock.jolt(w, s, a))
        self.assertEqual(a.times_jolted, 2)
        self.assertGreater(a.jolted_time, JOLT_TIME-.1)

    def test_raised_shield_takes_the_arc_and_a_jolt_stops_raising(self):
        s, tank = fighter((100, 350)), fighter((260, 350), team=1, cls='Tank', angle=180)
        w = scene(s, tank)
        tank.shield_wanted = True
        for _ in range(60): update_shields(w, STEP)
        self.assertTrue(tank.shield_up)
        before = tank.shield_hp
        self.assertIsNone(shock.fire_arc(w, s, V(1, 0)))
        self.assertEqual((tank.health, tank.jolt, s.shots_blocked), (tank.max_health, 0, 1))
        self.assertLess(tank.shield_hp, before)
        other = fighter((500, 350), team=1, cls='Tank')
        w.fighters.append(other)
        other.shield_wanted, other.jolt = True, JOLT_TIME
        for _ in range(30): update_shields(w, STEP)
        self.assertEqual(other.shield_raise, 0)

    def test_jolt_stops_lunges_and_launches(self):
        m, e = fighter((11, 350), cls='Melee', normal=V(1, 0)), fighter((300, 350), team=1, cls='Assault')
        w = scene(m, e)
        m.known_threats, m.intention, m.jolt = [e], 'Engage', JOLT_TIME
        self.assertFalse(melee.try_lunge(w, m))
        m.jolt = 0
        self.assertTrue(melee.try_lunge(w, m))
        w = World(13, map_index=1)
        f = next(p for p in w.fighters if p.state == 'anchored')
        f.human, f.launch_requested, f.aim_point = True, True, f.pos+f.normal*100
        f.jolt, f.jolt_guard = JOLT_TIME, JOLT_TIME+JOLT_GUARD
        w.step()
        self.assertEqual((f.launches, f.state), (0, 'anchored'))
        f.launch_requested, f.jolt = True, 0
        w.step()
        self.assertEqual(f.launches, 1)

    def test_arc_kill_is_reported(self):
        s, e = fighter((100, 350)), fighter((260, 350), team=1, cls='Assault')
        e.health = 5
        w = scene(s, e)
        shock.fire_arc(w, s, V(1, 0))
        self.assertFalse(e.alive)
        self.assertEqual((s.kills, w.kill_log[-1].get('arc'), e.times_jolted), (1, True, 0))
        text = match_report.moments(dict(kills=w.kill_log, time=10, winner=0, result='CYAN WINS'), {}, ['A', 'B'])[0]['text']
        self.assertIn('shocks down', text)

    def test_target_order(self):
        s, ally = fighter((100, 350)), fighter((50, 350), cls='Assault')
        near = fighter((150, 350), team=1, cls='Assault')
        sniper = fighter((250, 350), team=1, cls='Sniper')
        pressing = fighter((280, 350), team=1, cls='Assault')
        guarded = fighter((120, 350), team=1, cls='Sniper')
        w = scene(s, ally, near, sniper, pressing, guarded)
        w.time = 10
        pressing.shot_target, pressing.shot_time = ally, 9.5
        guarded.jolt_guard = 1
        order = sorted([near, sniper, pressing, guarded], key=lambda p: shock.target_key(w, s, p))
        self.assertEqual(order, [pressing, sniper, near, guarded])


class ShockRoleTests(unittest.TestCase):
    def test_roles_and_partners(self):
        one = ['Assault', 'Assault', 'Shock', 'Healer', 'Tank']
        roles = R.auto_roles(one)
        self.assertEqual(roles, ['Advance', 'Flank', 'Escort', 'Support', 'Hold'])
        ids = ['a', 'b', 'c', 'd', 'e']
        self.assertEqual(R.fill_partners(roles, one, ids)[2], 'a')       # goes with the attackers
        two = ['Assault', 'Shock', 'Shock', 'Healer', 'Tank']
        self.assertEqual(R.auto_roles(two), ['Flank', 'Escort', 'Advance', 'Support', 'Hold'])
        self.assertTrue(any('Shock on Hold' in x for x in R.warnings(['Hold', 'Advance', 'Flank', 'Support', 'Hold'],
                                                                     ['Shock', 'Assault', 'Assault', 'Healer', 'Tank'])))
        self.assertFalse(any('pulled forward' in x for x in R.warnings(roles, one, [None, None, 0, None, None])))


class ShockMatchTests(unittest.TestCase):
    def test_match_with_shocks_finishes_and_records_jolts(self):
        roster = load_roster()
        ids = [c.character_id for c in random.Random(7).sample(roster, 10)]
        classes = ['Assault', 'Shock', 'Shock', 'Healer', 'Tank']
        a = dict(id='A', name='A', members=ids[:5], classes=classes, revision=1, roles=R.auto_roles(classes))
        b = dict(id='B', name='B', members=ids[5:], classes=['Shock', 'Assault', 'Assault', 'Healer', 'Tank'], revision=1)
        w = World(13, map_index=1, teams=[a, b])
        while not w.round_over: w.step()
        shocks = [f for f in w.fighters if f.fighter_class == 'Shock']
        self.assertEqual(len(shocks), 3)
        self.assertGreater(sum(f.arcs for f in shocks), 0)
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/'history.sqlite3'
            CareerStore(db).update('run1', w, '0.41.0', set())
            con = sqlite3.connect(db)
            rows = [json.loads(r[0]) for r in con.execute('select settings from observations')]
            con.close()                                                 # Windows: release the file first
            mine = [r for r in rows if r['fighter_class'] == 'Shock']
            self.assertEqual(sum(r['arcs'] for r in mine), sum(f.arcs for f in shocks))
            self.assertEqual(sum(r['jolts'] for r in mine), sum(f.jolts for f in shocks))
            self.assertEqual(sum(r['times_jolted'] for r in rows), sum(f.times_jolted for f in w.fighters))


if __name__ == '__main__': unittest.main()
