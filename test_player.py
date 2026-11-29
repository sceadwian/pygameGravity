import unittest
from pygame import Vector2 as V
from simulation import World, Settings, STEP
from rifle import update_rifles, front_arc


class PlayerTests(unittest.TestCase):
    def test_takeover_holds_anchor_and_release_resumes_ai(self):
        w = World(settings=Settings(shooting=False))
        w.take_control(0)
        f = w.fighters[0]
        start = f.pos.copy()
        for _ in range(100): w.step()
        self.assertEqual(f.pos, start)
        self.assertEqual(f.launches, 0)
        w.take_control()
        w.step()
        self.assertEqual(f.launches, 1)

    def test_manual_launch_rejects_surface_then_pushes_out(self):
        w = World(settings=Settings(shooting=False))
        w.take_control(0)
        f = w.fighters[0]
        f.aim_point = f.pos-V(100, 0)
        f.launch_requested = True
        w.step()
        self.assertEqual(f.state, 'anchored')
        f.aim_point = f.pos+V(100, 0)
        f.launch_requested = True
        w.step()
        self.assertEqual(f.state, 'drifting')
        self.assertGreater(f.vel.x, 200)

    def test_thrusters_accelerate_and_release_preserves_drift(self):
        w = World(settings=Settings(shooting=False))
        w.islands = []
        w.take_control(0)
        f = w.fighters[0]
        w.fighters = [f]
        f.pos = V(400, 350)
        f.state = 'drifting'
        f.move_input = V(1, 1)
        for _ in range(120): w.step()
        self.assertAlmostEqual(f.vel.length(), 90)
        f.move_input.update(0, 0)
        before = f.vel.copy()
        for _ in range(60): w.step()
        self.assertEqual(before, f.vel)

    def test_manual_trigger_does_not_require_enemy_and_respects_reload(self):
        w = World()
        w.take_control(0)
        f = w.fighters[0]
        w.fighters = [f]
        f.aim_point = f.pos+V(100, 0)
        f.gun_timer = 0
        update_rifles(w, STEP)
        self.assertEqual(f.shots, 0)
        f.trigger = True
        update_rifles(w, STEP)
        self.assertEqual(f.shots, 1)
        self.assertTrue(front_arc(f, f.aim))
        f.reload_requested = True
        update_rifles(w, STEP)
        self.assertGreater(f.reload, 5)
        update_rifles(w, 1)
        self.assertEqual(f.shots, 1)

    def test_switch_and_dead_selection_clear_previous_inputs(self):
        w = World()
        w.take_control(0)
        w.fighters[0].trigger = True
        w.take_control(2)
        self.assertEqual(sum(f.human for f in w.fighters), 1)
        self.assertFalse(w.fighters[0].trigger)
        w.fighters[1].alive = False
        w.take_control(1)
        self.assertFalse(any(f.human for f in w.fighters))


if __name__ == '__main__': unittest.main()
