import hashlib
import unittest
from pygame import Vector2 as V
from characters import load_roster, derive, apply_character, ROSTER_PATH, WEIGHTS
from simulation import World, Fighter
from rifle import update_rifles, Bullet


class CharacterTests(unittest.TestCase):
    def test_reload_range_rewards_handling_without_removing_cost(self):
        for rating, seconds in ((1, 9), (50, 7.5), (99, 6)):
            row = {key: str(rating) for w in WEIGHTS.values() for key in w}
            row['character_id'] = 'TEST'
            fighter = Fighter(1, 0, V())
            apply_character(fighter, derive(row))
            self.assertAlmostEqual(fighter.reload_duration, seconds)

    def test_mapping_and_bounds(self):
        row = {key: '50' for w in WEIGHTS.values() for key in w}
        row['character_id'] = 'EXAMPLE'
        self.assertTrue(all(abs(x-50) < 1e-9 for x in derive(row).ratings.values()))
        for c in load_roster():
            self.assertTrue(all(1 <= x <= 99 for x in c.ratings.values()))
        row['resilience'] = '100'
        with self.assertRaises(ValueError): derive(row)

    def test_roster_is_read_only_and_draft_is_repeatable(self):
        before = hashlib.sha256(ROSTER_PATH.read_bytes()).digest()
        a, b = World(42), World(42)
        self.assertEqual([f.character_id for f in a.fighters], [f.character_id for f in b.fighters])
        self.assertEqual(len({f.character_id for f in a.fighters}), 10)
        for _ in range(120): a.step()
        self.assertEqual(before, hashlib.sha256(ROSTER_PATH.read_bytes()).digest())

    def test_death_is_once_and_dead_cannot_shoot_or_collide(self):
        w = World()
        a, b = w.fighters[:2]
        b.team = 1
        w.fighters = [a, b]
        w.damage_fighter(b, a, 1000)
        w.damage_fighter(b, a, 1000)
        self.assertFalse(b.alive)
        self.assertEqual(b.health, 0)
        self.assertEqual(a.kills, 1)
        self.assertEqual(a.damage, b.max_health)
        b.gun_timer = 0
        update_rifles(w, 1)
        self.assertEqual(b.shots, 0)
        a.pos, b.pos = V(400, 400), V(405, 400)
        a.vel, b.vel = V(100, 0), V(-100, 0)
        w.collide_players()
        self.assertEqual(a.vel, V(100, 0))
        w.step()
        self.assertTrue(w.round_over)
        self.assertEqual(w.winner, 0)

    def test_live_round_finishes_without_respawn(self):
        w = World(42)
        dead = set()
        for _ in range(120*121):
            w.step()
            for f in w.fighters:
                self.assertGreaterEqual(f.health, 0)
                if f.character_id in dead: self.assertFalse(f.alive)
                if not f.alive: dead.add(f.character_id)
            if w.round_over: break
        self.assertTrue(w.round_over)
        self.assertGreater(len(dead), 0)
        self.assertEqual(sum(f.kills for f in w.fighters), len(dead))

    def test_last_projectile_can_produce_double_elimination(self):
        w = World()
        w.islands = []
        a = Fighter(1, 0, V(400, 300), health=12, wait=20)
        b = Fighter(1, 1, V(600, 300), wait=20)
        w.fighters = [a, b]
        w.bullets = [Bullet(V(450, 300), V(-1000, 0), b)]
        w.damage_fighter(b, a, 1000)
        w.step()
        self.assertFalse(w.round_over)
        for _ in range(20): w.step()
        self.assertFalse(a.alive)
        self.assertEqual(b.kills, 1)
        self.assertTrue(w.round_over)
        self.assertIsNone(w.winner)

    def test_time_limit_draw_preserves_survivors(self):
        w = World()
        w.time = 120
        w.step()
        self.assertTrue(w.round_over)
        self.assertIsNone(w.winner)
        self.assertTrue(all(f.alive for f in w.fighters))


if __name__ == '__main__': unittest.main()
