"""Stage 2c: Tank shield (one-way front arc with its own HP), heavier body, and Tank AI."""
import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, STEP
from fighter_classes import (apply_class, SHIELD_HP, SHIELD_LOCKOUT, SHIELD_RECHARGE_DELAY, SHIELD_RAISE_TIME,
                             TANK_LAUNCH, WEAPONS)
from abilities import update_shields
from rifle import Bullet, update_bullets, update_rifles, BULLET_SPEED
from tactics import assess, destination_score, tank_bonus


def tank(pos, team=0, fit=50, strength=50, **kw):
    f = Fighter(1, team, pos, short_name='TNK', character_id='TNK', wait=20, **kw)
    f.ratings = {'tank_fit': fit}
    f.source_attributes = {'strength': strength}
    apply_class(f, 'Tank')
    return f


def raise_shield(w, f):
    f.shield_wanted = True
    for _ in range(int(SHIELD_RAISE_TIME/STEP)+2): update_shields(w, STEP)
    assert f.shield_up


def fire(w, shooter, start, toward):
    """One bullet from start toward a point, stepped until it lands."""
    w.bullets = [Bullet(V(start), (V(toward)-V(start)).normalize()*BULLET_SPEED, shooter)]
    positions = {id(f): f.pos.copy() for f in w.fighters}
    for _ in range(120):
        if not w.bullets: break
        update_bullets(w, STEP, positions)


class TankTests(unittest.TestCase):
    def scene(self):
        w = World()
        w.islands = []
        t = tank(V(500, 350))  # facing +x (angle 0)
        enemy = Fighter(1, 1, V(800, 350), short_name='ENE', character_id='ENE', wait=20)
        ally = Fighter(2, 0, V(470, 350), short_name='ALY', character_id='ALY', wait=20)
        w.fighters = [t, enemy, ally]
        return w, t, enemy, ally

    def test_tank_stats_come_from_attributes(self):
        weak, strong = tank(V(0, 0), fit=10, strength=10), tank(V(0, 0), fit=95, strength=95)
        self.assertLess(weak.shield_max, strong.shield_max)
        self.assertLess(weak.mass, strong.mass)
        self.assertTrue(1.6 <= weak.mass < strong.mass <= 2.0)
        self.assertAlmostEqual(tank(V(0, 0)).shield_max, sum(SHIELD_HP)/2, delta=5)
        plain = Fighter(1, 0, V(0, 0))
        self.assertAlmostEqual(weak.launch_multiplier, plain.launch_multiplier*TANK_LAUNCH)
        self.assertEqual((weak.weapon, weak.magazine), ('Rifle', WEAPONS['Rifle']['magazine']))
        self.assertEqual(weak.max_health, plain.max_health)  # no extra health: the shield is the defence
        self.assertEqual(plain.mass, 1.0)

    def test_shield_stops_enemy_fire_from_the_front_only(self):
        w, t, enemy, ally = self.scene()
        raise_shield(w, t)
        fire(w, enemy, enemy.pos, t.pos)
        self.assertEqual(t.health, t.max_health)
        self.assertEqual(t.damage_blocked, enemy.hit_damage)
        self.assertAlmostEqual(t.shield_hp, t.shield_max-enemy.hit_damage)
        self.assertEqual(enemy.hits, 0)
        # The teammate tucked behind is covered by the same arc.
        fire(w, enemy, V(800, 360), ally.pos+V(0, 10))
        self.assertEqual(ally.health, ally.max_health)
        # From behind the shield is no help.
        fire(w, enemy, V(250, 150), t.pos)
        self.assertLess(t.health, t.max_health)

    def test_teammates_shoot_through_their_own_shield(self):
        w, t, enemy, ally = self.scene()
        raise_shield(w, t)
        enemy.pos = V(800, 370)
        # Line y=370 crosses the arc in front of the Tank but misses its body.
        fire(w, ally, V(440, 370), enemy.pos)
        self.assertLess(enemy.health, enemy.max_health)
        self.assertEqual(t.damage_blocked, 0)
        # The same line fired by the enemy is stopped.
        fire(w, enemy, enemy.pos, V(440, 370))
        self.assertGreater(t.damage_blocked, 0)
        self.assertEqual(ally.health, ally.max_health)

    def test_no_firing_while_raised_but_reload_continues(self):
        w, t, enemy, ally = self.scene()
        t.human, t.trigger = True, True
        t.aim_point = enemy.pos
        raise_shield(w, t)
        t.reload = 1.0
        for _ in range(240):
            update_shields(w, STEP)
            update_rifles(w, STEP)
        self.assertEqual(t.shots, 0)
        self.assertEqual(t.reload, 0)
        self.assertEqual(t.ammo, t.magazine)
        t.shield_wanted = False
        for _ in range(120):
            update_shields(w, STEP)
            update_rifles(w, STEP)
        self.assertGreater(t.shots, 0)

    def test_break_locks_out_then_recharges_when_lowered(self):
        w, t, enemy, ally = self.scene()
        raise_shield(w, t)
        t.shield_hp = 5
        fire(w, enemy, enemy.pos, t.pos)
        self.assertEqual((t.shield_hp, t.shield_breaks, t.shield_up), (0, 1, False))
        self.assertEqual(t.shield_lockout, SHIELD_LOCKOUT)
        for _ in range(int(2/STEP)): update_shields(w, STEP)
        self.assertEqual(t.shield_raise, 0)  # wanted, but locked out
        for _ in range(int((SHIELD_LOCKOUT+1)/STEP)): update_shields(w, STEP)
        self.assertGreater(t.shield_hp, 0)   # recharging since it was lowered
        t.shield_wanted, t.shield_hp = False, 100
        for _ in range(int((SHIELD_RECHARGE_DELAY-.2)/STEP)): update_shields(w, STEP)
        self.assertEqual(t.shield_hp, 100)   # not yet: recharge waits for the delay
        for _ in range(60): update_shields(w, STEP)
        self.assertGreater(t.shield_hp, 100)

    def test_heavy_body_in_collisions_and_braced_anchor(self):
        w, t, enemy, ally = self.scene()
        w.fighters = [t, ally]
        t.state, ally.state = 'drifting', 'drifting'
        t.vel, ally.vel = V(), V(-150, 0)
        ally.pos = V(t.pos.x+21, t.pos.y)
        w.collide_players()
        self.assertGreater(ally.vel.x, 0)          # the light fighter rebounds off the heavy one
        self.assertLess(t.vel.length(), 100)       # equal masses would give each about 124
        self.assertAlmostEqual(t.vel.x*t.mass+ally.vel.x*ally.mass, -150, places=6)  # momentum kept
        # Braced Tank: a weak bump bounces off without dislodging it.
        t.state, t.vel, t.pos = 'anchored', V(), V(500, 350)
        ally.pos, ally.vel, ally.state = V(521, 350), V(-150, 0), 'drifting'
        w.collide_players()
        self.assertEqual((t.state, t.pos, t.vel), ('anchored', V(500, 350), V()))
        self.assertGreater(ally.vel.x, 0)
        # A hard hit still knocks it loose.
        ally.pos, ally.vel = V(521, 350), V(-400, 0)
        w.collide_players()
        self.assertEqual(t.state, 'drifting')

    def test_ai_tank_shields_a_reloading_teammate(self):
        w, t, enemy, ally = self.scene()
        ally.reload = 5
        ally.known_threats = [enemy]
        assess(w, t, .4)
        self.assertEqual(t.intention, 'Shield teammate')
        self.assertIs(t.support_target, ally)
        self.assertTrue(t.shield_wanted)
        self.assertTrue(t.hold_anchor)
        self.assertIn('ALY', t.reason)
        # The rifle code turns the raised shield toward the threat and stays quiet.
        t.angle = 90
        for _ in range(240):
            update_shields(w, STEP)
            update_rifles(w, STEP)
        self.assertLess(abs(((t.angle+180) % 360)-180), 5)
        self.assertEqual(t.shots, 0)
        # The ward is done: the Tank lowers the shield and can fight again.
        ally.reload = 0
        w.time = 3
        assess(w, t, .4)
        self.assertNotEqual(t.intention, 'Shield teammate')
        self.assertFalse(t.shield_wanted)

    def test_shield_telemetry_counts_blocks_for_ward_lockout_and_bumps(self):
        w, t, enemy, ally = self.scene()
        raise_shield(w, t)
        t.intention, t.support_target = 'Shield teammate', ally
        fire(w, enemy, enemy.pos, t.pos)
        self.assertEqual(enemy.shots_blocked, 1)
        self.assertEqual(t.blocked_for_ward, enemy.hit_damage)
        t.shield_hp = 1
        fire(w, enemy, enemy.pos, t.pos)
        for _ in range(int(2/STEP)): update_shields(w, STEP)
        self.assertAlmostEqual(t.shield_lockout_time, 2, delta=.02)
        t.state, t.pos, t.vel = 'anchored', V(500, 350), V()
        ally.pos, ally.vel, ally.state = V(521, 350), V(-150, 0), 'drifting'
        w.collide_players()
        self.assertEqual(t.braced_bumps, 1)

    def test_tank_shields_itself_only_when_badly_hurt(self):
        w, t, enemy, ally = self.scene()
        w.fighters = [t, enemy]
        t.last_hit_time, t.last_hit_by = 0, enemy
        t.health = .6*t.max_health
        assess(w, t, .4)
        self.assertFalse(t.shield_wanted)      # healthy enough to keep shooting
        t.health, t.think_timer = .3*t.max_health, 0
        assess(w, t, .4)
        self.assertTrue(t.shield_wanted)
        self.assertIn('under heavy fire', t.reason)

    def test_wounded_teammates_value_cover_behind_a_tank(self):
        w, t, enemy, ally = self.scene()
        ally.health = 60
        ally.threat_memory = {id(enemy): (enemy.pos.copy(), 0)}
        behind, in_front = V(460, 350), V(560, 350)
        self.assertGreater(tank_bonus(w, ally, behind), 0)
        self.assertEqual(tank_bonus(w, ally, in_front), 0)
        t.shield_lockout = 3
        self.assertEqual(tank_bonus(w, ally, behind), 0)

    def test_tank_moves_toward_the_threat_side_of_its_ward(self):
        w, t, enemy, ally = self.scene()
        ally.reload = 5
        ally.known_threats = [enemy]
        t.pos = V(300, 600)
        assess(w, t, .4)
        self.assertEqual(t.intention, 'Shield teammate')
        self.assertFalse(t.hold_anchor)
        self.assertGreater(destination_score(w, t, V(515, 350), 300), destination_score(w, t, V(425, 350), 300))


if __name__ == '__main__': unittest.main()
