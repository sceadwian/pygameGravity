"""v0.70 (road to v1.0 step 5): class powers, one per class, on a shared charge. Nothing here writes a file."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, STEP
from fighter_classes import apply_class, CLASSES, SHIELD_MIN_RAISE, LUNGE_COOLDOWN, SLUG_SPEED
from rifle import update_bullets, Bullet
from grenades import Grenade, update_grenades
import powers as PW
import melee
import shock


def fighter(pos, team=0, cls='Assault', state='anchored', **kw):
    f = Fighter(1+team, team, V(pos), short_name=f'T{team}{pos[0]}', character_id=f'T{team}{pos[0]}', wait=99,
                state=state, **kw)
    f.ratings = {k: 50 for k in ('slinger_fit', 'tank_fit', 'healer_fit', 'melee_fit', 'shock_fit', 'sniper_fit',
                                 'grenadier_fit', 'aim', 'grip', 'launch')}
    f.source_attributes = {'strength': 50}
    apply_class(f, cls)
    f.normal = V(1 if team == 0 else -1, 0)
    return f


def scene(*fighters, powers=True):
    w = World(powers=powers)
    w.islands = []
    w.damaged_terrain = {}
    w.fighters = list(fighters)
    return w


def charged(f):
    f.power_charge = PW.CHARGE_TIME
    return f


def bullets(w, seconds):
    for _ in range(int(seconds/STEP)):
        before = {id(f): f.pos.copy() for f in w.fighters}
        update_bullets(w, STEP, before)


class ChargeTests(unittest.TestCase):
    def test_every_class_has_a_power(self):
        self.assertEqual(set(PW.USE), set(CLASSES))
        self.assertEqual(set(PW.NAMES), set(CLASSES))

    def test_charge_fills_in_thirty_seconds_and_damage_speeds_it(self):
        a, b = fighter((100, 300)), fighter((200, 300))
        w = scene(a, b)
        for _ in range(int(10/STEP)): PW.update(w, a, STEP)
        self.assertAlmostEqual(a.power_charge, 10, delta=.05)
        a.damage += 250                                    # 250 damage dealt: ten more seconds
        PW.update(w, a, STEP)
        self.assertAlmostEqual(a.power_charge, 20, delta=.05)
        for _ in range(int(15/STEP)): PW.update(w, b, STEP)
        self.assertLess(b.power_charge, PW.CHARGE_TIME)
        a.power_charge = 99
        PW.charge(a, STEP)
        self.assertEqual(a.power_charge, PW.CHARGE_TIME)  # capped

    def test_powers_off_leaves_everything_alone(self):
        a = fighter((100, 300))
        w = scene(a, powers=False)
        PW.update(w, a, 1.0)
        self.assertEqual((a.power_charge, a.power_uses), (0, 0))

    def test_rounds_replay_exactly_with_powers(self):
        def play(seed):
            w = World(seed, map_index=1, random_classes='mixed')
            for _ in range(int(40/STEP)): w.step()
            return [(round(f.pos.x, 6), round(f.health, 6), f.power_uses) for f in w.fighters]
        self.assertEqual(play(7), play(7))

    def test_powers_get_used_in_a_real_round(self):
        w = World(11, map_index=1, random_classes='mixed')
        while not w.round_over: w.step()
        self.assertGreater(sum(f.power_uses for f in w.fighters), 0)
        self.assertTrue(all(f.power_uses <= 1+w.time/PW.CHARGE_TIME*1.5 for f in w.fighters))


class BubbleTests(unittest.TestCase):
    def test_healer_bubbles_under_fire_and_takes_nothing(self):
        h, e = charged(fighter((100, 300), cls='Healer')), fighter((300, 300), team=1)
        w = scene(h, e)
        PW.update(w, h, STEP)
        self.assertEqual(h.power_uses, 0)                  # healthy and not under fire: holds the charge
        h.health, h.last_damage_time = .4*h.max_health, w.time
        PW.update(w, h, STEP)
        self.assertEqual(h.power_uses, 1)
        self.assertGreater(h.bubble, 0)
        before = h.health
        w.damage_fighter(h, e, 50)
        w.friendly_damage(h, h, 10)
        self.assertEqual(h.health, before)
        self.assertFalse(shock.jolt(w, e, h))
        h.state = 'drifting'
        from grenades import push
        push(h, V(1, 0), 1)
        self.assertEqual(h.vel, V())

    def test_assault_thruster_turns_in_flight_with_a_bubble(self):
        a = charged(fighter((300, 300), state='drifting', vel=V(200, 0)))
        e = fighter((700, 300), team=1)
        w = scene(a, e)
        PW.update(w, a, STEP)
        self.assertEqual(a.power_uses, 0)                  # not in danger
        a.ammo, a.reload = 3, .8
        a.last_damage_time = w.time
        PW.update(w, a, STEP)
        self.assertEqual(a.power_uses, 1)
        self.assertGreater(a.bubble, 0)
        self.assertAlmostEqual(a.vel.length(), w.settings.power, delta=1)
        self.assertEqual((a.ammo, a.reload), (a.magazine, 0))   # v0.70.1: the burst reloads the rifle

    def test_player_uses_the_power_with_the_key(self):
        a = charged(fighter((300, 300), state='drifting', vel=V(200, 0)))
        a.human, a.aim_point = True, V(300, 100)
        w = scene(a)
        PW.update(w, a, STEP)
        self.assertEqual(a.power_uses, 0)                  # the player's fighter waits for the key
        a.power_requested = True
        PW.update(w, a, STEP)
        self.assertEqual(a.power_uses, 1)
        self.assertLess(a.vel.y, -100)                     # toward the pointer


class SlingerTests(unittest.TestCase):
    def test_knockout_slug_downs_a_shield_and_throws_a_braced_tank(self):
        s, t = fighter((100, 300), cls='Slinger'), fighter((300, 300), team=1, cls='Tank')
        t.shield_raise = .5
        w = scene(s, t)
        w.bullets = [Bullet(V(280, 300), V(SLUG_SPEED, 0), s, 1.0, True, knockout=True)]
        before = t.health
        bullets(w, .1)
        self.assertAlmostEqual(before-t.health, PW.KO_DAMAGE)
        self.assertEqual((t.shield_raise, t.shield_up), (0, False))
        self.assertGreaterEqual(t.shield_lockout, PW.KO_SHIELD_LOCK-.01)
        self.assertEqual(t.state, 'drifting')
        self.assertGreater(t.vel.length(), 150)
        self.assertEqual(t.stagger, PW.KO_STAGGER)
        self.assertIs(t.slam_by, s)
        self.assertEqual(s.power_hits, 1)

    def test_knockout_slug_cuts_a_healer(self):
        s, h = fighter((100, 300), cls='Slinger'), fighter((300, 300), team=1, cls='Healer')
        w = scene(s, h)
        pool = h.heal_pool
        w.bullets = [Bullet(V(280, 300), V(SLUG_SPEED, 0), s, 1.0, True, knockout=True)]
        bullets(w, .1)
        self.assertEqual(h.beam_jam, PW.KO_BEAM_CUT)
        self.assertAlmostEqual(pool-h.heal_pool, PW.KO_SPILL)

    def test_slinger_fires_the_knockout_at_a_tank_first(self):
        s = charged(fighter((100, 300), cls='Slinger'))
        a, t = fighter((300, 250), team=1), fighter((450, 340), team=1, cls='Tank')
        w = scene(s, a, t)
        PW.update(w, s, STEP)
        self.assertEqual(s.power_uses, 1)
        self.assertTrue(w.bullets[0].knockout)
        self.assertGreater(w.bullets[0].vel.y, 0)          # toward the Tank, not the nearer Assault


class MeleeShockTests(unittest.TestCase):
    def test_blood_blade_heals_by_the_damage(self):
        m, e = charged(fighter((100, 300), cls='Melee')), fighter((300, 300), team=1)
        m.health = .5*m.max_health
        w = scene(m, e)
        m.state, m.lunge_timer = 'drifting', LUNGE_COOLDOWN
        PW.update(w, m, STEP)
        self.assertEqual(m.power_uses, 1)
        self.assertGreater(m.blood, 0)
        before, enemy = m.health, e.health
        melee.strike(w, m, e, 300)
        self.assertAlmostEqual(m.health-before, enemy-e.health)
        self.assertGreater(m.power_heal, 0)

    def test_drain_arc_heals_the_shock(self):
        x, e = charged(fighter((100, 300), cls='Shock')), fighter((250, 300), team=1)
        x.health = 100
        w = scene(x, e)
        x.known_threats = [e]
        x.noticed[id(e)] = w.time
        PW.update(w, x, STEP)
        self.assertGreater(x.drain, 0)
        shock.fire_arc(w, x, V(1, 0))
        self.assertAlmostEqual(e.max_health-e.health, PW.DRAIN_DAMAGE)
        self.assertAlmostEqual(x.health, 100+PW.DRAIN_DAMAGE)
        self.assertEqual(x.drain, 0)
        shock.fire_arc(w, x, V(1, 0))                       # the next arc is an ordinary one
        self.assertAlmostEqual(e.max_health-e.health, PW.DRAIN_DAMAGE+x.hit_damage)


class TankSniperGrenadierTests(unittest.TestCase):
    def test_shield_charge_rams_the_first_enemy(self):
        t, e = charged(fighter((100, 300), cls='Tank')), fighter((330, 300), team=1)
        w = scene(t, e)
        t.known_threats = [e]
        t.noticed[id(e)] = w.time
        PW.update(w, t, STEP)
        self.assertEqual(t.power_uses, 1)
        self.assertEqual((t.state, t.shield_raise), ('drifting', 1))
        self.assertGreater(t.ram, 0)
        before = e.health
        PW.ram(w, t, e, 350)
        self.assertGreater(before-e.health, PW.RAM_DAMAGE)
        self.assertEqual(t.ram, 0)
        self.assertGreater(e.stagger, 0)

    def test_ram_heals_the_tank_by_the_damage_it_did(self):
        t, e = fighter((100, 300), cls='Tank'), fighter((140, 300), team=1)
        w = scene(t, e)
        t.health = t.max_health-100
        before = e.health
        PW.ram(w, t, e, 350)
        dealt = before-e.health
        self.assertGreater(dealt, 0)
        self.assertAlmostEqual(t.health, t.max_health-100+dealt)
        self.assertAlmostEqual(t.power_heal, dealt)
        t.health = t.max_health-5                  # never past full health
        e.health = e.max_health
        PW.ram(w, t, e, 350)
        self.assertEqual(t.health, t.max_health)

    def test_assault_bubble_lasts_three_and_a_half_seconds(self):
        self.assertEqual(PW.THRUST_BUBBLE, 3.5)

    def test_shield_charge_needs_a_shield(self):
        t, e = charged(fighter((100, 300), cls='Tank')), fighter((330, 300), team=1)
        t.shield_hp = SHIELD_MIN_RAISE-1
        w = scene(t, e)
        t.known_threats = [e]
        PW.update(w, t, STEP)
        self.assertEqual(t.power_uses, 0)

    def test_mine_goes_off_on_an_enemy_and_shorts_a_shock(self):
        s = charged(fighter((100, 300), cls='Sniper'))
        x, ally = fighter((400, 300), team=1, cls='Shock'), fighter((150, 300))
        w = scene(s, x, ally)
        PW.update(w, s, STEP)
        self.assertEqual(len(w.mines), 1)
        PW.update(w, charged(s), STEP)
        self.assertEqual((len(w.mines), s.power_uses), (1, 1))      # one at a time on one spot
        w.time += 1
        PW.update_mines(w)
        self.assertEqual(len(w.mines), 1)                  # an unhurt teammate close by does not set it off
        x.pos = V(130, 300)
        PW.update_mines(w)
        self.assertEqual(w.mines, [])
        self.assertAlmostEqual(x.max_health-x.health, PW.MINE_DAMAGE)
        self.assertEqual(x.shorted, PW.MINE_OUT)
        self.assertEqual(ally.health, ally.max_health)

    def test_mine_heals_a_hurt_teammate_who_sets_it_off(self):
        # v1.13.0 (the user)
        s = charged(fighter((100, 300), cls='Sniper'))
        ally, far = fighter((250, 300)), fighter((400, 300))
        w = scene(s, ally, far)
        PW.update(w, s, STEP)
        for f in (s, ally, far): f.health = f.max_health-50
        w.time += 1
        PW.update_mines(w)
        self.assertEqual((len(w.mines), s.healing_done), (1, 0))     # the Sniper on it does not set it off
        ally.pos = V(100+PW.MINE_REACH-5, 300)
        ally.health = ally.max_health-PW.MINE_HEAL+1
        PW.update_mines(w)
        self.assertEqual(len(w.mines), 1)                            # a scratch does not waste it
        ally.health = ally.max_health-50
        w.events.clear()
        PW.update_mines(w)
        self.assertEqual(w.mines, [])
        self.assertEqual([f.max_health-f.health for f in (s, ally, far)], [50-PW.MINE_HEAL, 50-PW.MINE_HEAL, 50])
        self.assertEqual((s.healing_done, ally.healing_received, s.damage), (2*PW.MINE_HEAL, PW.MINE_HEAL, 0))
        self.assertEqual([e[0] for e in w.events], ['mine_heal'])
        self.assertEqual((ally.state, ally.vel), ('anchored', V()))  # no push

    def test_mine_set_off_by_an_enemy_still_heals_teammates(self):
        s = charged(fighter((100, 300), cls='Sniper'))
        e, ally = fighter((400, 300), team=1), fighter((140, 300))
        w = scene(s, e, ally)
        PW.update(w, s, STEP)
        ally.health = ally.max_health-10
        w.time += 1
        e.pos = V(60, 300)
        PW.update_mines(w)
        self.assertEqual(w.mines, [])
        self.assertAlmostEqual(e.max_health-e.health, PW.MINE_DAMAGE)
        self.assertEqual((ally.health, s.healing_done), (ally.max_health, 10))     # never above full health
        self.assertEqual({k[0] for k in w.events} & {'mine', 'mine_heal'}, {'mine', 'mine_heal'})

    def test_mine_behind_rock_heals_nobody(self):
        s = charged(fighter((100, 300), cls='Sniper'))
        ally = fighter((180, 300))
        w = scene(s, ally)
        PW.update(w, s, STEP)
        w.islands = [(V(140, 300), 20)]
        ally.health = ally.max_health-50
        w.time += 1
        PW.update_mines(w)
        self.assertEqual((len(w.mines), s.healing_done), (1, 0))

    def test_concussion_dazes_and_lightly_hurts_enemies_only(self):
        g = fighter((100, 300), cls='Grenadier')
        e1, e2, ally = fighter((400, 300), team=1), fighter((440, 320), team=1), fighter((410, 330))
        w = scene(g, e1, e2, ally)
        w.grenades = [Grenade(V(420, 300), V(), g, .01, concussion=True)]
        update_grenades(w, STEP, {})
        update_grenades(w, STEP, {})
        self.assertEqual((e1.daze, e2.daze, ally.daze), (PW.DAZE_TIME, PW.DAZE_TIME, 0))
        self.assertEqual([f.health for f in (e1, e2, ally)],
                         [e1.max_health-PW.DAZE_DAMAGE, e2.max_health-PW.DAZE_DAMAGE, ally.max_health])
        self.assertEqual(g.power_hits, 2)

    def test_concussion_reaches_wide_and_stops_a_melee_lunging(self):
        # v1.1.0 (the user): a much wider blast, and a Melee caught cannot lunge while dazed.
        g = fighter((100, 300), cls='Grenadier')
        m, far = fighter((420, 300), team=1, cls='Melee'), fighter((570, 300), team=1)
        m.normal = V(-1, 0)
        w = scene(g, m, far)
        w.grenades = [Grenade(V(420, 300), V(), g, .01, concussion=True)]
        update_grenades(w, STEP, {})
        update_grenades(w, STEP, {})
        self.assertEqual((m.daze, far.daze), (PW.DAZE_MELEE, PW.DAZE_TIME))     # 150 away: caught (110 before)
        m.known_threats = [g]
        self.assertFalse(melee.try_lunge(w, m))
        m.daze = 0
        self.assertTrue(melee.try_lunge(w, m))

    def test_concussion_goes_at_a_melee_before_a_crowd(self):
        # v1.15 (the user)
        def thrown(daze=0):
            g = charged(fighter((100, 300), cls='Grenadier'))
            crowd = [fighter((400, 200+i*30), team=1) for i in range(3)]
            m = fighter((500, 480), team=1, cls='Melee')
            m.daze = daze
            w = scene(g, m, *crowd)
            PW.update(w, g, STEP)
            self.assertEqual(len(w.grenades), 1)
            return w.grenades[0].vel.y
        self.assertGreater(thrown(), 0)                                 # down toward the Melee
        self.assertLess(thrown(daze=2), 0)                              # dazed already: the crowd

    def test_mine_reaches_further(self):
        s = charged(fighter((100, 300), cls='Sniper'))
        x = fighter((400, 300), team=1)
        w = scene(s, x)
        PW.update(w, s, STEP)
        w.time += 1
        x.pos = V(100+PW.MINE_REACH-5, 300)                # 85 away: it goes off (60 before v1.1.0)
        PW.update_mines(w)
        self.assertEqual(w.mines, [])
        self.assertLess(x.health, x.max_health)

    def test_charging_shield_rams_a_near_miss(self):
        # v1.1.0: an enemy within RAM_REACH in front is rammed without touching and pushed off its rock.
        t = fighter((100, 300), cls='Tank', state='drifting')
        e, behind = fighter((130, 322), team=1), fighter((70, 300), team=1)
        w = scene(t, e, behind)
        t.vel, t.ram = V(500, 0), PW.RAM_TIME
        PW.ram_reach(w, t)
        self.assertEqual(t.ram, 0)
        self.assertLess(e.health, e.max_health)
        self.assertEqual(e.state, 'drifting')
        self.assertGreater(e.stagger, 0)
        self.assertEqual(behind.health, behind.max_health)

    def test_shield_charge_reaches_further(self):
        t, e = charged(fighter((100, 300), cls='Tank')), fighter((540, 300), team=1)   # 440 away: past a lunge
        w = scene(t, e)
        t.known_threats = [e]
        t.noticed[id(e)] = w.time
        PW.update(w, t, STEP)
        self.assertEqual(t.power_uses, 1)


if __name__ == '__main__': unittest.main()
