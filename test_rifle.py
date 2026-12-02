import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, Settings, STEP
from rifle import Bullet, update_bullets, update_rifles, front_arc, facing


class RifleTests(unittest.TestCase):
    def test_rear_target_requires_visible_body_turn(self):
        world, a, b = self.fixture()
        a.pos = V(600, 300)
        b.pos = V(300, 300)
        a.angle = 0
        update_rifles(world, STEP)
        self.assertEqual(a.shots, 0)
        self.assertLess(abs((a.angle+180) % 360-180), 2)
        self.assertTrue(front_arc(a, a.aim))
        # Outside the view cone and unnoticed: the rear enemy is not answered at all.
        for _ in range(240):
            update_rifles(world, STEP)
        self.assertEqual(a.shots, 0)
        self.assertLess(abs((a.angle+180) % 360-180), 2)
        # Once noticed (seen, reported or hit), the fighter turns its body before firing.
        a.noticed[id(b)] = world.time
        for _ in range(240):
            update_rifles(world, STEP)
            self.assertTrue(front_arc(a, a.aim))
            if a.shots: break
        self.assertGreater(a.shots, 0)
        self.assertTrue(front_arc(a, world.bullets[-1].vel.normalize()))

    def test_spread_cannot_cross_rear_arc_boundary(self):
        for angle in (89.9, -89.9, 0, 179, -179):
            world, a, b = self.fixture()
            a.angle = 0
            b.pos = a.pos+V(200, 0).rotate(angle)
            a.accuracy = 0
            for _ in range(100):
                a.gun_timer = 0
                a.ammo = 30
                before = len(world.bullets)
                update_rifles(world, STEP)
                self.assertTrue(front_arc(a, a.aim))
                if len(world.bullets) > before:
                    self.assertGreaterEqual(facing(a).dot(world.bullets[-1].vel), -1e-6)

    def fixture(self):
        world = World()
        world.islands = []
        a = Fighter(1, 0, V(100, 300), gun_timer=0)
        b = Fighter(1, 1, V(500, 300), gun_timer=100)
        world.fighters = [a, b]
        return world, a, b

    def test_nearest_cover_stops_bullet_before_enemy(self):
        world, a, b = self.fixture()
        world.islands = [(V(300, 300), 50)]
        world.bullets = [Bullet(a.pos.copy(), V(1000, 0), a)]
        update_bullets(world, .5, {})
        self.assertEqual(b.hits_taken, 0)
        self.assertEqual(len(world.bullets), 0)
        update_rifles(world, STEP)
        self.assertEqual(a.shots, 0)

    def test_swept_hit_and_teammate_blocking(self):
        world, a, b = self.fixture()
        world.bullets = [Bullet(a.pos.copy(), V(1000, 0), a)]
        update_bullets(world, .5, {})
        self.assertEqual(b.hits_taken, 1)
        self.assertEqual(a.hits, 1)
        friend = Fighter(2, 0, V(300, 300))
        world.fighters.append(friend)
        world.bullets = [Bullet(a.pos.copy(), V(1000, 0), a)]
        update_bullets(world, .5, {})
        self.assertEqual(b.hits_taken, 1)
        self.assertEqual(friend.hits_taken, 0)
        update_rifles(world, STEP)
        self.assertEqual(a.shots, 0)

    def test_target_crossing_between_steps_is_hit(self):
        world, a, b = self.fixture()
        b.pos = V(300, 400)
        world.bullets = [Bullet(V(200, 300), V(200, 0), a)]
        update_bullets(world, 1, {id(b): V(300, 200)})
        self.assertEqual(b.hits_taken, 1)

    def test_burst_reload_and_recoil(self):
        world, a, b = self.fixture()
        a.state = 'drifting'
        update_rifles(world, STEP)
        self.assertEqual(a.ammo, 29)
        self.assertLess(a.vel.x, 0)
        self.assertAlmostEqual(a.vel.length(), 6)
        update_rifles(world, .15)
        self.assertEqual(a.shots, 1)
        update_rifles(world, .02)
        self.assertEqual(a.shots, 2)
        a.ammo = 0
        update_rifles(world, STEP)
        self.assertEqual(a.reload, a.reload_duration)
        shots = a.shots
        # An empty rifle remains unusable for almost the entire long reload.
        update_rifles(world, a.reload_duration-.05)
        self.assertEqual(a.shots, shots)
        self.assertEqual(a.ammo, 0)
        self.assertGreater(a.reload, 0)
        update_rifles(world, .06)
        self.assertEqual(a.ammo, 30)
        self.assertEqual(a.shots, shots)
        update_rifles(world, STEP)
        self.assertEqual(a.shots, shots+1)

    def test_disabled_rifles_and_repeatable_combat(self):
        off = World(settings=Settings(shooting=False))
        for _ in range(500): off.step()
        self.assertEqual(sum(f.shots for f in off.fighters), 0)
        a, b = World(42), World(42)
        for _ in range(7200):
            a.step(); b.step()
            self.assertLess(len(a.bullets), 100)
        self.assertGreater(a.rifle_hits, 0)
        self.assertGreater(sum(f.shots for f in a.fighters), 30)
        self.assertEqual(a.rifle_hits, b.rifle_hits)
        self.assertEqual([f.pos for f in a.fighters], [f.pos for f in b.fighters])


if __name__ == '__main__':
    unittest.main()
