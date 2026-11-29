import math
import unittest
from pygame import Vector2 as V
from simulation import World, Settings, Fighter, STEP, RADIUS, WIDTH, HEIGHT


class PhysicsTests(unittest.TestCase):
    def test_free_drift_preserves_momentum(self):
        world = World(settings=Settings(shooting=False))
        world.islands = []
        f = Fighter(1, 0, V(400, 300), vel=V(100, 30), state='drifting')
        world.fighters = [f]
        for _ in range(120): world.step()
        self.assertLess((f.pos-V(500, 330)).length(), 1e-8)
        self.assertEqual(f.vel, V(100, 30))

    def test_equal_mass_collision_conserves_momentum(self):
        world = World(settings=Settings(bounce=.8))
        a = Fighter(1, 0, V(400, 300), vel=V(200, 0), state='drifting')
        b = Fighter(1, 1, V(421, 300), vel=V(-100, 0), state='drifting')
        world.fighters = [a, b]
        before = a.vel+b.vel
        energy = a.vel.length_squared()+b.vel.length_squared()
        world.collide_players()
        self.assertLess((a.vel+b.vel-before).length(), 1e-8)
        self.assertLessEqual(a.vel.length_squared()+b.vel.length_squared(), energy)
        self.assertLess(a.vel.x, b.vel.x)
        self.assertEqual(world.collisions, 1)
        self.assertGreaterEqual((a.pos-b.pos).length(), 2*RADIUS)

    def test_grip_and_arrival_angle_change_catch_rate(self):
        def catches(grip, velocity):
            world = World(settings=Settings(grip=grip))
            count = 0
            for _ in range(1000):
                f = Fighter(1, 0, V(11, 300), vel=V(velocity), state='drifting', skill=1)
                world.surface_hit(f, V(1, 0))
                count += f.state != 'drifting'
            return count
        self.assertGreater(catches(.95, (-300, 0)), catches(.1, (-300, 0))+450)
        self.assertGreater(catches(.7, (-300, 0)), catches(.7, (-60, 294))+120)

    def test_seeded_runs_repeat_exactly(self):
        a, b = World(8), World(8)
        for _ in range(1800):
            a.step(); b.step()
        for x, y in zip(a.fighters, b.fighters):
            self.assertEqual(x.pos, y.pos)
            self.assertEqual(x.vel, y.vel)
            self.assertEqual(x.state, y.state)

    def test_long_runs_stay_outside_solids_and_keep_moving(self):
        for settings in (Settings(), Settings(480, .05, .95, 1), Settings(140, 1, .1, 0)):
            settings.shooting = False
            world = World(42, settings)
            max_overlap = 0
            for tick in range(120*120):
                world.step()
                for i, f in enumerate(world.fighters):
                    self.assertTrue(math.isfinite(f.pos.x+f.pos.y+f.vel.length()))
                    self.assertTrue(RADIUS-1e-6 <= f.pos.x <= WIDTH-RADIUS+1e-6)
                    self.assertTrue(RADIUS-1e-6 <= f.pos.y <= HEIGHT-RADIUS+1e-6)
                    for center, radius in world.islands:
                        self.assertGreaterEqual((f.pos-center).length(), radius+RADIUS-1e-6)
                    for other in world.fighters[i+1:]:
                        max_overlap = max(max_overlap, 2*RADIUS-(f.pos-other.pos).length())
            self.assertLess(max_overlap, 3, 'Unresolved body penetration')
            self.assertGreater(world.collisions, 0)
            self.assertTrue(all(f.launches > 2 for f in world.fighters))
            if settings.grip > .5:
                self.assertTrue(all(f.laps > 0 for f in world.fighters))


if __name__ == '__main__':
    unittest.main()
