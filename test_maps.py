import unittest
from arena_maps import MAPS
from simulation import World, Settings, RADIUS, WIDTH, HEIGHT
from terrain import key, first_hit
from pygame import Vector2 as V


class MapTests(unittest.TestCase):
    def test_thin_walls_can_be_breached_by_repeated_rifle_impacts(self):
        from rifle import Bullet, update_bullets
        for map_index, x in ((5, 250), (7, 235)):
            w = World(map_index=map_index)
            shooter = w.fighters[0]
            start, end = V(x-40, 350), V(x+60, 350)
            self.assertIsNotNone(first_hit(w, start, end)[0])
            for shots in range(12):
                w.bullets = [Bullet(start.copy(), V(1000, 0), shooter)]
                update_bullets(w, .1, {})
                if first_hit(w, start, end)[0] is None: break
            self.assertLess(shots, 3)  # v0.20: 11-unit walls breach in about two impacts
            w.bullets = [Bullet(start.copy(), V(1000, 0), shooter)]
            update_bullets(w, .1, {})
            self.assertEqual(len(w.bullets), 1)
            self.assertAlmostEqual(w.bullets[0].pos.x, end.x)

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
                    if index < 5:
                        self.assertGreater((center-other).length(), radius+r+2*RADIUS)
                    else:
                        a = w.damaged_terrain[key(center, radius)]
                        b = w.damaged_terrain[key(other, r)]
                        offset = b.origin-a.origin
                        self.assertIsNone(a.mask.overlap(b.mask, (round(offset.x), round(offset.y))))

    def test_movement_stays_valid_on_every_map(self):
        for index in range(len(MAPS)):
            w = World(42, Settings(shooting=False), index)
            for tick in range(120*40):
                w.step()
                for f in w.fighters:
                    self.assertTrue(RADIUS-1e-6 <= f.pos.x <= w.width-RADIUS+1e-6)
                    self.assertTrue(RADIUS-1e-6 <= f.pos.y <= w.height-RADIUS+1e-6)
                    for center, radius in w.islands:
                        rock = w.damaged_terrain.get(key(center, radius))
                        if rock:
                            self.assertFalse(rock.overlap(f.pos, RADIUS), MAPS[index][0])
                        else:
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

    def test_harbour_bay_is_empty_but_its_back_wall_blocks_and_chips(self):
        w = World(map_index=7)
        rock = w.damaged_terrain[key(*w.islands[0])]
        self.assertFalse(rock.overlap(V(340, 350), RADIUS))
        self.assertIsNone(first_hit(w, V(340, 350), V(500, 350))[0])
        hit, index = first_hit(w, V(340, 350), V(240, 350))
        self.assertEqual(index, 0)
        impact = V(340, 350).lerp(V(240, 350), hit)
        original = rock.mask.count()
        w.chip_terrain(index, impact)
        self.assertLess(rock.mask.count(), original)
        self.assertTrue(rock.overlap(V(240, 250)))  # rest of the 11-unit back wall (x 235-246) intact

    def test_polygon_surface_stops_a_body_without_blocking_empty_bounds(self):
        w = World(map_index=5)
        f = w.fighters[0]
        f.pos.update(350, 300)  # Inside the L's circular bound, outside its material.
        before = f.pos.copy()
        w.constrain(f, False)
        self.assertEqual(f.pos, before)
        f.pos.update(280, 300)
        w.constrain(f, False)
        self.assertFalse(w.damaged_terrain[key(*w.islands[0])].overlap(f.pos, RADIUS))


if __name__ == '__main__': unittest.main()
