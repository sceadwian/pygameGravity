import unittest
from arena_maps import MAPS
from simulation import World, Settings, RADIUS, WIDTH, HEIGHT


class MapTests(unittest.TestCase):
    def test_maps_preserve_draft_and_have_clear_spawns(self):
        expected = [f.character_id for f in World(42).fighters]
        for index in range(len(MAPS)):
            w = World(42, map_index=index)
            self.assertEqual([f.character_id for f in w.fighters], expected)
            for f in w.fighters:
                for center, radius in w.islands:
                    self.assertGreater((f.pos-center).length(), radius+RADIUS)
            for i, (center, radius) in enumerate(w.islands):
                for other, r in w.islands[i+1:]:
                    self.assertGreater((center-other).length(), radius+r+2*RADIUS)

    def test_movement_stays_valid_on_every_map(self):
        for index in range(len(MAPS)):
            w = World(42, Settings(shooting=False), index)
            for tick in range(120*40):
                w.step()
                for f in w.fighters:
                    self.assertTrue(RADIUS-1e-6 <= f.pos.x <= w.width-RADIUS+1e-6)
                    self.assertTrue(RADIUS-1e-6 <= f.pos.y <= w.height-RADIUS+1e-6)
                    for center, radius in w.islands:
                        self.assertGreaterEqual((f.pos-center).length(), radius+RADIUS-1e-6)
            self.assertTrue(all(f.launches > 2 for f in w.fighters), MAPS[index][0])
            self.assertGreater(sum(f.laps for f in w.fighters), 0)

    def test_expanse_is_larger_without_speeding_up_fighters(self):
        a, b = World(), World(map_index=4)
        self.assertEqual((b.width, b.height), (a.width*2, a.height*2))
        self.assertEqual([f.launch_multiplier for f in a.fighters], [f.launch_multiplier for f in b.fighters])
        self.assertGreater(b.fighters[-1].pos.x, WIDTH)

    def test_bullets_survive_in_expanded_world(self):
        from pygame import Vector2 as V
        from rifle import Bullet, update_bullets
        w = World(map_index=4)
        w.islands = []
        w.bullets = [Bullet(V(1400, 1000), V(1000, 0), w.fighters[0])]
        update_bullets(w, .01, {})
        self.assertEqual(len(w.bullets), 1)


if __name__ == '__main__': unittest.main()
