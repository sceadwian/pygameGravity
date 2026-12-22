"""v0.42 (Stage 6e): the Slinger, its slugs and the pry; v0.42.1 stagger on every hit and the Healer jolt. Every file written here lives in a temporary folder."""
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
from characters import load_roster, WEIGHTS
from career_stats import CareerStore
from fighter_classes import (apply_class, CLASSES, SLING_DAMAGE, SLING_RANGE, SLUG_SPEED, PRY_SPEED, SLUG_SHOVE,
                             STAGGER, BEAM_CUT, MEDKIT_SPILL, SLAM_MIN, SLAM_DAMAGE, SET_UP, SET_UP_TIME,
                             valid_classes)
from rifle import update_rifles, update_bullets, Bullet
from abilities import update_shields, can_heal
import core_mode
import sling
import match_report
import roles as R
import team_builder


def fighter(pos, team=0, cls='Slinger', state='anchored', fit=50, **kw):
    f = Fighter(1+team, team, V(pos), short_name=f'T{team}{pos[0]}', character_id=f'T{team}{pos[0]}', wait=99,
                state=state, **kw)
    f.ratings = {'slinger_fit': fit, 'tank_fit': 50, 'healer_fit': 50}
    f.source_attributes = {'strength': 50}
    apply_class(f, cls)
    return f


def scene(*fighters):
    w = World()
    w.islands = []
    w.damaged_terrain = {}
    w.fighters = list(fighters)
    return w


def run(w, seconds):
    """Weapons and rounds only (no thinking, no movement)."""
    for _ in range(int(seconds/STEP)):
        before = {id(f): f.pos.copy() for f in w.fighters}
        update_rifles(w, STEP)
        update_bullets(w, STEP, before)


def slug_at(owner, victim, travel):
    return Bullet(victim.pos-travel*20, travel*SLUG_SPEED, owner, 1.0, True)


class SlingerClassTests(unittest.TestCase):
    def test_equipment_and_fit(self):
        self.assertIn('Slinger', CLASSES)
        self.assertTrue(valid_classes(['Slinger']*5))
        low, high = fighter((0, 0), fit=1), fighter((0, 0), fit=99)
        self.assertEqual((low.weapon, low.weapon_range, low.magazine, low.bullet_speed), ('Sling', SLING_RANGE, 8, SLUG_SPEED))
        self.assertAlmostEqual(low.hit_damage, SLING_DAMAGE[0])
        self.assertAlmostEqual(high.hit_damage, SLING_DAMAGE[1])
        self.assertLess(low.reload_duration, 5.2)
        for c in load_roster()[:20]: self.assertTrue(1 <= c.ratings['slinger_fit'] <= 99)
        self.assertIn('fit:Slinger', [c[0] for c in team_builder.COLUMNS])

    def test_fit_shares_no_attribute_with_another_class(self):
        # The user's call: a good Slinger is not simply good at a similar class. Since v0.47 (the user's
        # attribute review) the Healer also uses creativity; nothing else is shared.
        mine = set(WEIGHTS['slinger_fit'])
        for name, weights in WEIGHTS.items():
            if name.endswith('_fit') and name != 'slinger_fit':
                self.assertEqual(mine & set(weights), {'creativity'} if name == 'healer_fit' else set(), name)


class SlugTests(unittest.TestCase):
    def test_slug_flies_hits_and_shoves_a_drifting_target(self):
        s, e = fighter((100, 350)), fighter((400, 350), team=1, cls='Assault', state='drifting')
        w = scene(s, e)
        for _ in range(240):
            run(w, STEP)
            if s.slugs: break
        self.assertEqual(s.slugs, 1)
        self.assertTrue(w.bullets and all(b.slug for b in w.bullets))
        run(w, .5)
        self.assertEqual(s.slug_hits, 1)
        self.assertAlmostEqual(e.damage_taken, s.hit_damage, places=4)
        self.assertGreater(e.vel.x, SLUG_SHOVE*.9)                       # shoved along the slug's line
        self.assertEqual((s.knock_offs, e.times_knocked), (0, 0))         # a shove, not a pry ...
        self.assertEqual((e.stagger, s.grab_blocks), (STAGGER, 1))        # ... but it still cannot grab a rock
        self.assertGreaterEqual(e.cooldown, STAGGER)

    def test_pry_lifts_off_the_rock_even_from_the_front(self):
        # Rock behind the target (normal points at the Slinger): a straight push would press it into the rock.
        s = fighter((100, 350))
        e = fighter((400, 350), team=1, cls='Assault', normal=V(-1, 0))
        w = scene(s, e)
        self.assertTrue(sling.slug_hit(w, slug_at(s, e, V(1, 0)), e))
        self.assertEqual(e.state, 'drifting')
        self.assertGreater(e.vel.dot(e.normal), PRY_SPEED*.9)             # away from the rock
        self.assertGreaterEqual(e.cooldown, STAGGER)
        self.assertEqual((s.knock_offs, e.times_knocked, e.stagger), (1, 1, STAGGER))

    def test_pry_direction_takes_the_slug_sideways(self):
        n = V(0, -1)                                                      # standing on top of a rock
        straight = sling.pry_direction(n, V(0, 1))
        self.assertAlmostEqual(straight.dot(n), 1)
        across = sling.pry_direction(n, V(1, 0))
        self.assertGreater(across.x, .5)
        self.assertGreater(across.dot(n), .5)

    def test_braced_tank_holds_and_a_shield_stops_slugs(self):
        s = fighter((100, 350))
        tank = fighter((400, 350), team=1, cls='Tank', normal=V(-1, 0))
        w = scene(s, tank)
        self.assertFalse(sling.slug_hit(w, slug_at(s, tank, V(1, 0)), tank))
        self.assertEqual(tank.state, 'anchored')
        tank.angle = 180
        tank.shield_wanted = True
        for _ in range(60): update_shields(w, STEP)
        self.assertTrue(tank.shield_up)
        run(w, 1.0)
        self.assertGreater(s.slugs, 0)
        self.assertEqual((tank.health, tank.times_knocked), (tank.max_health, 0))
        self.assertGreater(s.shots_blocked, 0)

    def test_slug_cuts_a_healers_beam_and_spills_its_medkit(self):
        s = fighter((100, 350))
        h = fighter((400, 350), team=1, cls='Healer', state='drifting')
        mate = fighter((500, 350), team=1, cls='Assault', state='drifting')
        mate.health = 50
        h.angle = 0
        w = scene(s, h, mate)
        self.assertTrue(can_heal(w, h, mate))
        pool, idle = h.heal_pool, h.heal_idle
        sling.slug_hit(w, slug_at(s, h, V(1, 0)), h)
        self.assertEqual((h.beam_jam, s.beam_cuts), (BEAM_CUT, 1))
        self.assertAlmostEqual(pool-h.heal_pool, MEDKIT_SPILL)
        self.assertAlmostEqual(h.medkit_spilled, MEDKIT_SPILL)
        self.assertEqual(h.heal_idle, idle)                               # the refill timer is not restarted
        self.assertFalse(can_heal(w, h, mate))
        for _ in range(int(BEAM_CUT/STEP)+2): sling.tick(h, STEP)
        self.assertEqual((h.beam_jam, h.stagger), (0, 0))
        self.assertTrue(can_heal(w, h, mate))
        h.heal_pool = 10                                                  # never spills more than is left
        sling.slug_hit(w, slug_at(s, h, V(1, 0)), h)
        self.assertEqual(h.heal_pool, 0)

    def test_stagger_stops_a_catch(self):
        w = World(13, map_index=1)
        f = w.fighters[0]
        f.state, f.vel, f.cooldown = 'drifting', V(-120, 0), STAGGER
        w.surface_hit(f, V(1, 0))
        self.assertEqual(f.state, 'drifting')                            # bounced off, no grip

    def test_wall_slam_after_a_slug(self):
        # v0.46 (6f tuning): a staggered fighter that hits rock hard takes 15-30, once per slug, credited to the Slinger.
        w = World(13, map_index=1)
        s, f = w.fighters[0], w.fighters[5]
        f.state, f.vel = 'drifting', V(-500, 0)
        sling.stagger(f, s)
        health = f.health
        w.surface_hit(f, V(1, 0))                                         # full speed: full damage
        self.assertAlmostEqual(health-f.health, SLAM_DAMAGE[1])
        self.assertEqual((s.slams, s.slam_damage, f.slam_by, f.state), (1, SLAM_DAMAGE[1], None, 'drifting'))
        f.vel, health = V(-500, 0), f.health
        w.surface_hit(f, V(1, 0))                                         # only once per slug
        self.assertEqual((f.health, s.slams), (health, 1))
        sling.stagger(f, s)
        f.vel = V(-(SLAM_MIN-10), 0)                                      # too slow: no slam, still pending
        w.surface_hit(f, V(1, 0))
        self.assertEqual((f.health, f.slam_by), (health, s))
        f.stagger, f.vel = 0, V(-500, 0)                                  # stagger over: no slam
        w.surface_hit(f, V(1, 0))
        self.assertEqual((f.health, f.slam_by), (health, None))
        sling.stagger(f, s)
        f.health, f.vel = 10, V(-500, 0)                                  # a slam can finish a fighter
        w.surface_hit(f, V(1, 0))
        self.assertEqual((f.alive, f.state, s.kills, w.kill_log[-1].get('slug')), (False, 'dead', 1, True))

    def test_teammates_hit_a_fighter_knocked_loose_harder(self):
        # v1.13.1 (the user): 20% more from the Slinger's teammates for SET_UP_TIME (v1.13.2), grip or no grip.
        s, mate, e, foe = (fighter((100, 350)), fighter((100, 200), cls='Assault'),
                           fighter((400, 350), team=1, cls='Assault'), fighter((600, 350), team=1, cls='Assault'))
        w = scene(s, mate, e, foe)
        e.normal = V(-1, 0)

        def hurt(attacker):
            e.health = 90
            w.damage_fighter(e, attacker, 20)
            return 90-e.health
        self.assertEqual(hurt(mate), 20)
        sling.slug_hit(w, slug_at(s, e, V(1, 0)), e)
        self.assertEqual((e.state, e.exposed_by), ('drifting', s))
        self.assertAlmostEqual(hurt(mate), 20*SET_UP)
        extra = 20*SET_UP-20
        self.assertAlmostEqual(s.set_up_damage, extra)
        self.assertAlmostEqual(s.damage, extra)                          # the extra is the Slinger's damage
        self.assertAlmostEqual(mate.damage, 40)
        self.assertEqual((hurt(s), hurt(foe)), (20, 20))                  # not the Slinger itself, nor its own side
        e.stagger = 0
        e.state = 'anchored'
        sling.tick_set_up(e, SET_UP_TIME-.1)
        self.assertAlmostEqual(hurt(mate), 20*SET_UP)                     # it has a grip again: still set up
        sling.stagger(e, s)
        self.assertEqual(e.set_up_left, SET_UP_TIME)                      # a new slug starts the time over
        w.step()
        self.assertAlmostEqual(e.set_up_left, SET_UP_TIME-STEP)
        sling.tick_set_up(e, SET_UP_TIME)
        self.assertEqual((hurt(mate), e.exposed_by), (20, None))
        e.health, e.state, s.set_up_damage = 10, 'drifting', 0            # overkill is not counted
        sling.stagger(e, s)
        kills = mate.kills
        w.damage_fighter(e, mate, 20)
        self.assertEqual((e.alive, s.set_up_damage, mate.kills, s.kills), (False, 0, kills+1, 0))

    def test_a_braced_tank_is_not_set_up(self):
        s, tank = fighter((100, 350)), fighter((400, 350), team=1, cls='Tank')
        tank.normal = V(-1, 0)
        sling.slug_hit(scene(s, tank), slug_at(s, tank, V(1, 0)), tank)
        self.assertIsNone(tank.exposed_by)

    def test_slug_kill_is_reported(self):
        s, e = fighter((100, 350)), fighter((400, 350), team=1, cls='Assault', state='drifting')
        e.health = 5
        w = scene(s, e)
        run(w, .9)
        self.assertFalse(e.alive)
        self.assertEqual((s.kills, w.kill_log[-1].get('slug')), (1, True))
        text = match_report.moments(dict(kills=w.kill_log, time=10, winner=0, result='CYAN WINS'), {}, ['A', 'B'])[0]['text']
        self.assertIn('flattens', text)

    def test_target_order(self):
        s = fighter((100, 350))
        near = fighter((150, 350), team=1, cls='Assault', state='drifting')
        held = fighter((200, 350), team=1, cls='Assault')
        held.still_time = sling.HELD_SPOT+1
        fresh = fighter((180, 350), team=1, cls='Assault')               # anchored, but only just
        sniper = fighter((300, 350), team=1, cls='Sniper')
        flying_sniper = fighter((120, 350), team=1, cls='Sniper', state='drifting')
        w = scene(s, near, held, fresh, sniper, flying_sniper)
        order = sorted([near, held, fresh, sniper, flying_sniper], key=lambda p: sling.target_key(w, s, p))
        self.assertEqual(order, [sniper, held, flying_sniper, near, fresh])
        healer = fighter((600, 350), team=1, cls='Healer', state='drifting')
        self.assertEqual(sling.target_tier(w, healer), 3)
        healer.beam_wanted = True                                         # beaming, even while drifting: first
        self.assertEqual(sling.target_tier(w, healer), 0)
        w.mode = core_mode.CORE
        w.width, w.height = 1600, 900
        inside = fighter((800, 450), team=1, cls='Assault', state='drifting')
        self.assertEqual(sling.target_tier(w, inside), 1)


class SlingerMatchTests(unittest.TestCase):
    def test_roles_treat_it_as_an_attacker(self):
        # v0.43 measured Flank for Slingers: one Slinger did worse (39% / 32% against 46% / 44%), so it stays
        # placed like an Assault.
        self.assertEqual(R.auto_roles(['Assault', 'Assault', 'Slinger', 'Healer', 'Tank']),
                         R.auto_roles(['Assault', 'Assault', 'Assault', 'Healer', 'Tank']))

    def test_match_with_slingers_finishes_and_records_slugs(self):
        roster = load_roster()
        ids = [c.character_id for c in random.Random(7).sample(roster, 10)]
        classes = ['Assault', 'Slinger', 'Slinger', 'Healer', 'Tank']
        a = dict(id='A', name='A', members=ids[:5], classes=classes, revision=1, roles=R.auto_roles(classes))
        b = dict(id='B', name='B', members=ids[5:], classes=['Slinger', 'Sniper', 'Assault', 'Healer', 'Tank'], revision=1)
        w = World(13, map_index=1, teams=[a, b])
        while not w.round_over: w.step()
        slingers = [f for f in w.fighters if f.fighter_class == 'Slinger']
        self.assertEqual(len(slingers), 3)
        self.assertGreater(sum(f.slugs for f in slingers), 0)
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/'history.sqlite3'
            CareerStore(db).update('run1', w, '0.42.0', set())
            con = sqlite3.connect(db)
            rows = [json.loads(r[0]) for r in con.execute('select settings from observations')]
            con.close()                                                 # Windows: release the file first
            mine = [r for r in rows if r['fighter_class'] == 'Slinger']
            self.assertEqual(sum(r['slugs'] for r in mine), sum(f.slugs for f in slingers))
            self.assertEqual(sum(r['knock_offs'] for r in mine), sum(f.knock_offs for f in slingers))
            self.assertEqual(sum(r['times_knocked'] for r in rows), sum(f.times_knocked for f in w.fighters))


if __name__ == '__main__': unittest.main()
