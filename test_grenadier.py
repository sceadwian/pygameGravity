"""v0.39 (Stage 6b): the Grenadier and its grenades. Every file written here lives in a temporary folder."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import random
import sqlite3
import tempfile
from types import SimpleNamespace as NS
import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, STEP
from characters import load_roster
from career_stats import CareerStore
from fighter_classes import (apply_class, CLASSES, GRENADE_DAMAGE, GRENADE_SPEED, FRIENDLY_SHARE, BLAST_RADIUS,
                             GRENADE_SAFE, valid_classes)
from grenades import Grenade, explode, update_grenades, falloff
from rifle import update_rifles, grenade_safe
from abilities import update_shields
import match_report
import roles as R
import team_builder


def fighter(pos, team=0, cls='Grenadier', state='anchored', fit=50, **kw):
    f = Fighter(1+team, team, V(pos), short_name=f'T{team}', character_id=f'T{team}{pos[0]}', wait=99, state=state, **kw)
    f.ratings = {'grenadier_fit': fit, 'tank_fit': 50}
    f.source_attributes = {'strength': 50}
    apply_class(f, cls)
    return f


def scene(*fighters):
    w = World()
    w.islands = []
    w.damaged_terrain = {}
    w.fighters = list(fighters)
    return w


def run_grenades(w, steps=400):
    for _ in range(steps):
        positions = {id(f): f.pos.copy() for f in w.fighters}
        update_grenades(w, STEP, positions)
        if not w.grenades: break


class GrenadierClassTests(unittest.TestCase):
    def test_equipment_and_fit(self):
        self.assertIn('Grenadier', CLASSES)
        self.assertTrue(valid_classes(['Grenadier']*5))
        low, high = fighter((0, 0), fit=1), fighter((0, 0), fit=99)
        self.assertEqual((low.weapon, low.magazine, low.bullet_speed), ('Launcher', 4, GRENADE_SPEED))
        self.assertAlmostEqual(low.hit_damage, GRENADE_DAMAGE[0])
        self.assertAlmostEqual(high.hit_damage, GRENADE_DAMAGE[1])
        for c in load_roster()[:20]: self.assertTrue(1 <= c.ratings['grenadier_fit'] <= 99)
        self.assertIn('fit:Grenadier', [c[0] for c in team_builder.COLUMNS])

    def test_fired_grenade_reaches_and_hurts_the_target(self):
        g, e = fighter((100, 350)), fighter((480, 350), team=1, cls='Assault')
        w = scene(g, e)
        for _ in range(200):
            update_rifles(w, STEP)
            if w.grenades: break
        self.assertEqual((len(w.grenades), g.shots), (1, 1))
        self.assertAlmostEqual(w.grenades[0].fuse, 380/GRENADE_SPEED+.05, delta=.02)
        run_grenades(w)
        self.assertGreater(e.max_health-e.health, .8*g.hit_damage)
        self.assertEqual((g.blasts, g.blast_hits, g.hits), (1, 1, 1))


class BlastTests(unittest.TestCase):
    def test_friendly_fire_does_a_third(self):
        g = fighter((100, 100))
        ally, enemy = fighter((400, 300), cls='Assault'), fighter((400, 400), team=1, cls='Assault')
        w = scene(g, ally, enemy)
        explode(w, Grenade(V(400, 350), V(), g, 0), V(400, 350))
        lost_ally, lost_enemy = ally.max_health-ally.health, enemy.max_health-enemy.health
        self.assertAlmostEqual(lost_enemy, g.hit_damage*falloff(39), places=4)
        self.assertAlmostEqual(lost_ally, lost_enemy*FRIENDLY_SHARE, places=4)
        self.assertAlmostEqual(g.friendly_damage, lost_ally, places=4)
        self.assertEqual(g.health, g.max_health)                       # far from its own blast

    def test_friendly_elimination_is_no_kill_and_is_reported(self):
        g = fighter((100, 100))
        ally = fighter((300, 300), cls='Assault')
        ally.health = 1
        w = scene(g, ally)
        explode(w, Grenade(V(300, 300), V(), g, 0), V(300, 300))
        self.assertFalse(ally.alive)
        self.assertEqual(g.kills, 0)
        self.assertTrue(w.kill_log[-1]['friendly'])
        text = match_report.moments(dict(kills=w.kill_log, time=10, winner=None, result='DRAW / TIME LIMIT'),
                                    {}, ['A', 'B'])[0]['text']
        self.assertIn('caught in', text)
        self.assertIn('4 v 5', text)

    def test_rock_blocks_and_gets_carved(self):
        g = fighter((100, 100))
        enemy = fighter((400, 340), team=1, cls='Assault')
        w = scene(g, enemy)
        w.islands = [(V(400, 300), 25)]
        explode(w, Grenade(V(400, 250), V(), g, 0), V(400, 268))     # rock between the blast and the enemy
        self.assertEqual(enemy.health, enemy.max_health)
        self.assertEqual(len(w.damaged_terrain), 1)                   # a crater in the rock

    def test_raised_shield_takes_the_blast(self):
        g = fighter((100, 100))
        tank = fighter((400, 350), team=1, cls='Tank')                # facing +x, toward the blast
        w = scene(g, tank)
        tank.shield_wanted = True
        for _ in range(60): update_shields(w, STEP)
        self.assertTrue(tank.shield_up)
        before = tank.shield_hp
        explode(w, Grenade(V(450, 350), V(), g, 0), V(450, 350))
        self.assertEqual(tank.health, tank.max_health)
        self.assertLess(tank.shield_hp, before)

    def test_push_knocks_light_fighters_loose_but_not_braced_tanks(self):
        g = fighter((100, 100))
        light, tank = fighter((420, 350), team=1, cls='Assault'), fighter((380, 350), team=1, cls='Tank')
        w = scene(g, light, tank)
        explode(w, Grenade(V(400, 350), V(), g, 0), V(400, 350))
        self.assertEqual((light.state, tank.state), ('drifting', 'anchored'))
        self.assertGreater(light.vel.x, 0)

    def test_bounces_off_walls_and_fuse(self):
        g = fighter((100, 100))
        w = scene(g)
        w.grenades = [Grenade(V(w.width-20, 300), V(500, 0), g, .3)]
        positions = {}
        for _ in range(10): update_grenades(w, STEP, positions)
        self.assertLess(w.grenades[0].vel.x, 0)
        run_grenades(w)
        self.assertEqual((w.grenades, g.blasts), ([], 1))


class GrenadierAITests(unittest.TestCase):
    def first_target(self, *others):
        g = fighter((100, 350))
        w = scene(g, *others)
        for _ in range(200):
            update_rifles(w, STEP)
            if g.shots: return g.shot_target

    def test_a_melee_comes_first_when_it_is_safe_to_lob(self):
        # v1.15 (the user): Melee before a nearer enemy, but never a wasted turn on one it may not lob at.
        near, melee = fighter((400, 300), team=1, cls='Assault'), fighter((600, 400), team=1, cls='Melee')
        self.assertIs(self.first_target(near, melee), melee)
        ally = fighter((600, 440), cls='Assault')                       # a teammate beside the Melee
        self.assertIs(self.first_target(near, melee, ally), near)

    def test_no_grenade_at_close_targets_or_near_teammates(self):
        g = fighter((100, 350))
        near, far, ally = (fighter((100+GRENADE_SAFE-20, 350), team=1, cls='Assault'),
                           fighter((500, 350), team=1, cls='Assault'), fighter((520, 380), cls='Assault'))
        w = scene(g, near, far, ally)
        self.assertFalse(grenade_safe(w, g, near))
        self.assertFalse(grenade_safe(w, g, far))
        ally.pos = V(500, 350+BLAST_RADIUS)
        self.assertTrue(grenade_safe(w, g, far))

    def test_roles(self):
        # v0.43 (measured): a first Grenadier is placed like an Assault; a second takes SECOND_GRENADIER.
        self.assertEqual(R.auto_roles(['Assault', 'Assault', 'Grenadier', 'Healer', 'Tank']),
                         ['Advance', 'Flank', 'Escort', 'Support', 'Hold'])
        roles = R.auto_roles(['Assault', 'Grenadier', 'Grenadier', 'Healer', 'Tank'])
        self.assertEqual(roles[2], R.SECOND_GRENADIER)
        self.assertEqual(roles[:2], ['Advance', 'Flank'])
        self.assertEqual(R.auto_roles(['Grenadier']*3+['Healer', 'Tank'])[2], 'Support')

    def test_match_with_grenadiers_finishes_and_records_blasts(self):
        roster = load_roster()
        ids = [c.character_id for c in random.Random(6).sample(roster, 10)]
        classes = ['Assault', 'Grenadier', 'Grenadier', 'Healer', 'Tank']
        a = dict(id='A', name='A', members=ids[:5], classes=classes, revision=1, roles=R.auto_roles(classes))
        b = dict(id='B', name='B', members=ids[5:], classes=['Grenadier', 'Assault', 'Assault', 'Healer', 'Tank'], revision=1)
        w = World(12, map_index=2, teams=[a, b])
        while not w.round_over: w.step()
        self.assertEqual(w.grenades, [])
        grenadiers = [f for f in w.fighters if f.fighter_class == 'Grenadier']
        self.assertGreater(sum(f.blasts for f in grenadiers), 0)
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/'history.sqlite3'
            CareerStore(db).update('run1', w, '0.39.0', set())
            con = sqlite3.connect(db)
            rows = [json.loads(r[0]) for r in con.execute('select settings from observations')]
            con.close()                                                 # Windows: release the file first
            mine = [r for r in rows if r['fighter_class'] == 'Grenadier']
            self.assertEqual(sum(r['blasts'] for r in mine), sum(f.blasts for f in grenadiers))
            self.assertIn('friendly_damage', mine[0])


if __name__ == '__main__': unittest.main()
