"""v0.40 (Stage 6c): the Melee, its lunge and its blade. Every file written here lives in a temporary folder."""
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
from fighter_classes import (apply_class, CLASSES, MELEE_DAMAGE, STRIKE_REF, STRIKE_SCALE, LUNGE_RANGE, LUNGE_SPEED,
                             LUNGE_COOLDOWN, MELEE_ARMOUR, CHAIN_READY, valid_classes)
from rifle import update_rifles
from abilities import update_shields
from tactics import nearly_empty, low_on_ammo
from grenades import Grenade, explode
import melee
import powers
import match_report
import roles as R
import team_builder


def fighter(pos, team=0, cls='Melee', state='anchored', fit=50, **kw):
    f = Fighter(1+team, team, V(pos), short_name=f'T{team}', character_id=f'T{team}{pos[0]}', wait=99, state=state, **kw)
    f.ratings = {'melee_fit': fit, 'tank_fit': 50}
    f.source_attributes = {'strength': 50}
    apply_class(f, cls)
    return f


def scene(*fighters):
    w = World()
    w.islands = []
    w.damaged_terrain = {}
    w.fighters = list(fighters)
    return w


def fly(w, steps=200):
    """Bodies and contacts only: no thinking, no weapons."""
    for _ in range(steps):
        for f in w.fighters:
            if f.state == 'drifting': f.pos += f.vel*STEP
        w.collide_players()
        for f in w.fighters: melee.tick(f, STEP) if f.fighter_class == 'Melee' else None


class MeleeClassTests(unittest.TestCase):
    def test_equipment_and_fit(self):
        self.assertIn('Melee', CLASSES)
        self.assertTrue(valid_classes(['Melee']*5))
        low, high = fighter((0, 0), fit=1), fighter((0, 0), fit=99)
        self.assertEqual((low.weapon, low.weapon_range), ('Blade', LUNGE_RANGE))
        self.assertAlmostEqual(low.hit_damage, MELEE_DAMAGE[0])
        self.assertAlmostEqual(high.hit_damage, MELEE_DAMAGE[1])
        self.assertFalse(nearly_empty(low) or low_on_ammo(low, -1))       # a blade never runs dry
        for c in load_roster()[:20]: self.assertTrue(1 <= c.ratings['melee_fit'] <= 99)
        self.assertIn('fit:Melee', [c[0] for c in team_builder.COLUMNS])

    def test_never_fires_or_reloads(self):
        m, e = fighter((100, 350)), fighter((300, 350), team=1, cls='Assault', state='drifting')
        w = scene(m, e)
        m.reload_requested = True
        for _ in range(300): update_rifles(w, STEP)
        self.assertGreater(e.shots, 0)                                  # the Assault does fire back
        self.assertFalse(any(b.owner is m for b in w.bullets))
        self.assertEqual((m.shots, m.ammo, m.reload), (0, 1, 0))


class LungeAndStrikeTests(unittest.TestCase):
    def test_lunge_hits_hard(self):
        m = fighter((11, 350), normal=V(1, 0), precision=1)           # on the left wall
        e = fighter((11+300, 350), team=1, cls='Assault')
        w = scene(m, e)
        m.known_threats, m.intention = [e], 'Engage'
        self.assertTrue(melee.try_lunge(w, m))
        self.assertAlmostEqual(m.vel.length(), w.settings.power*LUNGE_SPEED)
        self.assertEqual((m.lunges, m.lunge_timer, m.state), (1, LUNGE_COOLDOWN, 'drifting'))
        self.assertFalse(melee.try_lunge(w, m))                         # on cooldown
        fly(w)
        self.assertEqual((m.strikes, m.strike_hits), (1, 1))
        self.assertAlmostEqual(e.max_health-e.health, m.hit_damage*STRIKE_SCALE[1], places=4)
        self.assertEqual(e.state, 'drifting')                           # knocked off its anchor
        self.assertAlmostEqual(m.strike_damage, e.max_health-e.health, places=4)

    def test_no_lunge_out_of_reach_behind_rock_or_while_withdrawing(self):
        m = fighter((11, 350), normal=V(1, 0))
        far = fighter((11+LUNGE_RANGE+40, 350), team=1, cls='Assault')
        w = scene(m, far)
        m.known_threats, m.intention = [far], 'Engage'
        self.assertFalse(melee.try_lunge(w, m))
        near = fighter((200, 350), team=1, cls='Assault')
        w.fighters.append(near)
        m.known_threats = [far, near]
        m.intention = 'Withdraw'
        self.assertFalse(melee.try_lunge(w, m))
        m.intention = 'Engage'
        w.islands = [(V(100, 350), 30)]                                 # rock in the way
        self.assertFalse(melee.try_lunge(w, m))
        w.islands = []
        self.assertTrue(melee.try_lunge(w, m))

    def test_mid_air_dash_replaces_the_drift(self):
        """v0.40.1: a drifting Melee dashes at an enemy in any direction, even straight back."""
        m = fighter((400, 350), state='drifting', vel=V(-200, 0), precision=1)
        e = fighter((650, 350), team=1, cls='Assault', state='drifting')
        w = scene(m, e)
        m.known_threats, m.intention = [e], 'Engage'
        self.assertTrue(melee.try_lunge(w, m))
        self.assertAlmostEqual(m.vel.length(), w.settings.power*LUNGE_SPEED)
        self.assertGreater(m.vel.x, 0)                                  # turned round toward the enemy
        self.assertEqual((m.lunges, m.state, m.lunge_target), (1, 'drifting', e))
        fly(w)
        self.assertEqual(m.strike_hits, 1)
        m.lunge_timer, m.intention = 0, 'Regroup'
        self.assertFalse(melee.try_lunge(w, m))                         # no dash while regrouping

    def test_armour_softens_guns_not_blasts_or_blades(self):
        """v0.40.1: a Melee takes MELEE_ARMOUR of gun damage; blades and (v1.13.0) blasts hurt in full."""
        m, gun, other = fighter((100, 350)), fighter((300, 350), team=1, cls='Assault'), fighter((500, 350))
        w = scene(m, gun, other)
        w.damage_fighter(m, gun, 20)
        self.assertAlmostEqual(m.max_health-m.health, 20*MELEE_ARMOUR)
        w.friendly_damage(m, other, 10)
        self.assertAlmostEqual(m.max_health-m.health, 20*MELEE_ARMOUR+10)     # a teammate's blast
        before = m.health
        w.damage_fighter(m, gun, 10, blade=True)
        self.assertAlmostEqual(before-m.health, 10)
        a = fighter((100, 350), cls='Assault')
        w.damage_fighter(a, gun, 20)
        self.assertAlmostEqual(a.max_health-a.health, 20)               # other classes unchanged

    def test_every_blast_hurts_a_melee_in_full(self):
        """v1.13.0 (the user): a grenade, a concussion grenade and a mine hurt a Melee as much as anyone."""
        def lost(cls, weapon):
            g = fighter((100, 350), cls='Sniper' if weapon == 'mine' else 'Grenadier')
            m = fighter((420, 350), team=1, cls=cls)
            w = scene(g, m)
            if weapon == 'mine':
                w.mines = [dict(team=0, pos=V(400, 350), owner=g, armed=0)]
                powers.update_mines(w)
            else:
                explode(w, Grenade(V(400, 350), V(), g, 0, concussion=weapon == 'concussion'), V(400, 350))
            return m.max_health-m.health
        for weapon in ('grenade', 'concussion', 'mine'):
            with self.subTest(weapon):
                self.assertGreater(lost('Assault', weapon), 0)
                self.assertAlmostEqual(lost('Melee', weapon), lost('Assault', weapon))

    def test_strike_scales_with_speed_and_needs_speed(self):
        for speed, scale in ((100, None), (200, 200/STRIKE_REF), (STRIKE_REF, 1.0), (600, STRIKE_SCALE[1])):
            m = fighter((100, 350), state='drifting', vel=V(speed, 0))
            e = fighter((140, 350), team=1, cls='Assault', state='drifting')
            w = scene(m, e)
            fly(w, 60)
            lost = e.max_health-e.health
            if scale is None: self.assertEqual((m.strikes, lost), (0, 0))         # a bump, not a strike
            else: self.assertAlmostEqual(lost, m.hit_damage*scale, places=4)
            if scale: self.assertEqual(m.strikes, 1)                              # once per contact (cooldown)

    def test_a_landed_strike_readies_the_next_lunge(self):
        # v0.45 (6f tuning): lunge every 2 s, and a strike that lands readies the next one within 1 s.
        self.assertEqual((LUNGE_COOLDOWN, CHAIN_READY), (2.0, 1.0))
        m = fighter((100, 350), state='drifting', vel=V(STRIKE_REF, 0))
        e = fighter((140, 350), team=1, cls='Assault', state='drifting')
        w = scene(m, e)
        m.lunge_timer = LUNGE_COOLDOWN
        fly(w, 10)
        self.assertEqual(m.strike_hits, 1)
        self.assertLessEqual(m.lunge_timer, CHAIN_READY)
        m2 = fighter((100, 350), state='drifting', vel=V(100, 0))              # a bump readies nothing
        e2 = fighter((140, 350), team=1, cls='Assault', state='drifting')
        w2 = scene(m2, e2)
        m2.lunge_timer = LUNGE_COOLDOWN
        fly(w2, 10)
        self.assertEqual(m2.strike_hits, 0)
        self.assertGreater(m2.lunge_timer, CHAIN_READY)

    def test_teammates_are_never_struck(self):
        m = fighter((100, 350), state='drifting', vel=V(420, 0))
        ally = fighter((140, 350), cls='Assault', state='drifting')
        w = scene(m, ally)
        fly(w, 60)
        self.assertEqual((m.strikes, ally.health), (0, ally.max_health))

    def test_raised_shield_takes_the_blow(self):
        m = fighter((200, 350), state='drifting', vel=V(420, 0))
        tank = fighter((260, 350), team=1, cls='Tank', angle=180)     # facing the Melee
        w = scene(m, tank)
        tank.shield_wanted = True
        for _ in range(60): update_shields(w, STEP)
        self.assertTrue(tank.shield_up)
        before = tank.shield_hp
        fly(w, 60)
        self.assertEqual((m.strikes, m.strikes_blocked, m.strike_hits), (1, 1, 0))
        self.assertEqual(tank.health, tank.max_health)
        self.assertLess(tank.shield_hp, before)

    def test_blade_kill_is_reported(self):
        m = fighter((100, 350), state='drifting', vel=V(420, 0))
        e = fighter((140, 350), team=1, cls='Assault', state='drifting')
        e.health = 5
        w = scene(m, e)
        fly(w, 60)
        self.assertFalse(e.alive)
        self.assertEqual((m.kills, w.kill_log[-1].get('blade')), (1, True))
        text = match_report.moments(dict(kills=w.kill_log, time=10, winner=0, result='CYAN WINS'), {}, ['A', 'B'])[0]['text']
        self.assertIn('cuts down', text)


class MeleeRoleTests(unittest.TestCase):
    def test_roles_send_melees_forward(self):
        self.assertEqual(R.auto_roles(['Assault', 'Assault', 'Melee', 'Healer', 'Tank']),
                         ['Flank', 'Escort', 'Advance', 'Support', 'Hold'])
        self.assertEqual(R.auto_roles(['Melee', 'Melee', 'Assault', 'Healer', 'Tank'])[:2], ['Advance', 'Flank'])
        self.assertEqual(R.auto_roles(['Assault', 'Assault', 'Assault', 'Healer', 'Tank']),
                         ['Advance', 'Flank', 'Escort', 'Support', 'Hold'])     # unchanged without Melees
        warn = R.warnings(['Hold', 'Advance', 'Flank', 'Support', 'Hold'], ['Melee', 'Assault', 'Assault', 'Healer', 'Tank'])
        self.assertTrue(any('Melee on Hold' in x for x in warn))


class MeleeMatchTests(unittest.TestCase):
    def test_match_with_melees_finishes_and_records_strikes(self):
        roster = load_roster()
        ids = [c.character_id for c in random.Random(7).sample(roster, 10)]
        classes = ['Assault', 'Melee', 'Melee', 'Healer', 'Tank']
        a = dict(id='A', name='A', members=ids[:5], classes=classes, revision=1, roles=R.auto_roles(classes))
        b = dict(id='B', name='B', members=ids[5:], classes=['Melee', 'Assault', 'Assault', 'Healer', 'Tank'], revision=1)
        w = World(13, map_index=1, teams=[a, b])
        while not w.round_over: w.step()
        melees = [f for f in w.fighters if f.fighter_class == 'Melee']
        self.assertEqual(len(melees), 3)
        self.assertEqual(sum(f.shots for f in melees), 0)
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/'history.sqlite3'
            CareerStore(db).update('run1', w, '0.40.0', set())
            con = sqlite3.connect(db)
            rows = [json.loads(r[0]) for r in con.execute('select settings from observations')]
            con.close()                                                 # Windows: release the file first
            mine = [r for r in rows if r['fighter_class'] == 'Melee']
            self.assertEqual(sum(r['lunges'] for r in mine), sum(f.lunges for f in melees))
            self.assertEqual(sum(r['strike_hits'] for r in mine), sum(f.strike_hits for f in melees))


if __name__ == '__main__': unittest.main()
