"""v0.38 (Stage 6a): the Sniper. Every file written here lives in a temporary folder."""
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
from fighter_classes import (apply_class, scaled, CLASSES, WEAPONS, SNIPER_DAMAGE, SNIPER_SPEED, SNIPER_CLOSE,
                             LONG_SHOT, valid_classes)
from rifle import update_rifles, update_bullets
from tactics import sight_range, ranged_preferences as sniper_preferences, SIGHT_RANGE
import roles as R
import team_builder


def fighter(pos, team=0, cls='Sniper', fit=50, **kw):
    f = Fighter(1+team, team, V(pos), short_name='T%d' % team, character_id='T%d' % team, wait=99, **kw)
    f.ratings = {'sniper_fit': fit}
    apply_class(f, cls)
    return f


def range_scene(distance, state='anchored'):
    w = World()
    w.islands = []
    s = fighter((60, 350), state=state)
    e = fighter((60+distance, 350), team=1, cls='Assault')
    w.fighters = [s, e]
    return w, s, e


def shoot(w, steps=400):
    """Run only the weapons until the first round lands."""
    for _ in range(steps):
        positions = {id(f): f.pos.copy() for f in w.fighters}
        update_rifles(w, STEP)
        update_bullets(w, STEP, positions)
        for f in w.fighters: f.pos += f.vel*STEP
        if any(f.hits for f in w.fighters): break


class SniperClassTests(unittest.TestCase):
    def test_equipment_and_fit(self):
        self.assertIn('Sniper', CLASSES)
        self.assertTrue(valid_classes(['Sniper']*5))
        low, high = fighter((0, 0), fit=1), fighter((0, 0), fit=99)
        self.assertEqual((low.weapon, low.magazine, low.burst_size), ('Long rifle', 5, 1))
        self.assertAlmostEqual(low.hit_damage, SNIPER_DAMAGE[0])
        self.assertAlmostEqual(high.hit_damage, SNIPER_DAMAGE[1])
        self.assertEqual(low.bullet_speed, SNIPER_SPEED)
        self.assertGreater(low.weapon_range, WEAPONS['Rifle']['weapon_range'])
        assault = fighter((0, 0), cls='Assault')
        self.assertEqual((assault.bullet_speed, assault.long_hits), (1050, 0))
        for c in load_roster()[:20]: self.assertTrue(1 <= c.ratings['sniper_fit'] <= 99)

    def test_long_shot_lands_where_the_rifle_cannot_reach(self):
        w, s, e = range_scene(1000)
        shoot(w)
        self.assertEqual((s.hits, s.long_hits), (1, 1))
        self.assertAlmostEqual(e.max_health-e.health, s.hit_damage)
        w, a, e = range_scene(1000)
        apply_class(a, 'Assault')
        shoot(w, 200)
        self.assertEqual(a.shots, 0)                                    # out of the rifle's reach

    def test_no_drifting_shots_unless_close(self):
        w, s, e = range_scene(700, state='drifting')
        shoot(w, 200)
        self.assertEqual(s.shots, 0)
        w, s, e = range_scene(SNIPER_CLOSE-60, state='drifting')
        shoot(w, 200)
        self.assertGreater(s.shots, 0)                                  # a snap shot at a close enemy
        self.assertEqual(s.long_hits, 0)

    def test_scope_and_range_preferences(self):
        s, a = fighter((0, 0)), fighter((0, 0), cls='Assault')
        self.assertEqual((sight_range(s), sight_range(a)), (s.weapon_range, SIGHT_RANGE))
        base = dict(Engage=40, Reposition=40)
        far, near = dict(base), dict(base)
        sniper_preferences(None, s, far, [object()], 900)
        sniper_preferences(None, s, near, [object()], SNIPER_CLOSE-50)
        self.assertGreater(far['Engage'], base['Engage'])
        self.assertGreater(near['Reposition'], near['Engage'])


class SniperCounterTests(unittest.TestCase):
    """v1.15: an AI Sniper aims at Shocks first, before they get close."""
    def scene(self, near, shock=800, cls='Shock'):
        w = World()
        w.islands = []
        s = fighter((60, 350), state='anchored')
        a = fighter((60+near, 300), team=1, cls='Assault')
        z = fighter((60+shock, 400), team=1, cls=cls)
        w.fighters = [s, a, z]
        return w, s, a, z

    def aims_at(self, w, s):
        for _ in range(400):
            update_rifles(w, STEP)
            if s.shots: return s.shot_target

    def test_a_far_shock_comes_before_a_nearer_enemy(self):
        w, s, a, z = self.scene(500)
        self.assertIs(self.aims_at(w, s), z)
        w, s, a, z = self.scene(500, cls='Slinger')
        self.assertIs(self.aims_at(w, s), a)                            # any other class: the nearest

    def test_an_enemy_too_close_comes_before_a_far_shock(self):
        w, s, a, z = self.scene(SNIPER_CLOSE-60)
        self.assertIs(self.aims_at(w, s), a)

    def test_the_teams_focus_comes_before_the_shock(self):
        w, s, a, z = self.scene(500)
        w.focus_order[0] = a
        self.assertIs(self.aims_at(w, s), a)


class SniperRoleTests(unittest.TestCase):
    def test_suggested_roles_and_warning(self):
        self.assertEqual(R.auto_roles(['Assault', 'Assault', 'Sniper', 'Healer', 'Tank'])[2], 'Support')
        self.assertEqual(R.auto_roles(['Sniper', 'Assault', 'Assault', 'Assault', 'Assault'])[0], 'Hold')
        self.assertEqual(R.auto_roles(['Assault', 'Assault', 'Assault', 'Healer', 'Tank']),
                         ['Advance', 'Flank', 'Escort', 'Support', 'Hold'])     # unchanged without Snipers
        warn = R.warnings(['Advance', 'Hold', 'Flank', 'Support', 'Hold'], ['Sniper', 'Assault', 'Assault', 'Healer', 'Tank'])
        self.assertTrue(any('Sniper on Advance' in w for w in warn))

    def test_builder_shows_sniper_fit(self):
        self.assertIn('fit:Sniper', [c[0] for c in team_builder.COLUMNS])


class SniperMatchTests(unittest.TestCase):
    def test_match_with_snipers_finishes_and_records_long_hits(self):
        roster = load_roster()
        ids = [c.character_id for c in random.Random(5).sample(roster, 10)]
        classes = ['Assault', 'Sniper', 'Sniper', 'Healer', 'Tank']
        a = dict(id='A', name='A', members=ids[:5], classes=classes, revision=1, roles=R.auto_roles(classes))
        b = dict(id='B', name='B', members=ids[5:], classes=['Assault', 'Assault', 'Assault', 'Healer', 'Tank'], revision=1)
        w = World(11, map_index=1, teams=[a, b])
        while not w.round_over: w.step()
        snipers = [f for f in w.fighters if f.fighter_class == 'Sniper']
        self.assertEqual(len(snipers), 2)
        self.assertGreater(sum(f.shots for f in snipers), 0)
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/'history.sqlite3'
            CareerStore(db).update('run1', w, '0.38.0', set())
            con = sqlite3.connect(db)
            contexts = [json.loads(r[0]) for r in con.execute('select settings from observations')]
            con.close()                                                 # Windows: release the file first
            sniper_rows = [c for c in contexts if c['fighter_class'] == 'Sniper']
            self.assertEqual(len(sniper_rows), 2)
            self.assertEqual(sum(c['long_hits'] for c in sniper_rows), sum(f.long_hits for f in snipers))


if __name__ == '__main__': unittest.main()
