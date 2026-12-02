"""Stage 2b: Healer sidearm, healing beam, medkit pool and Healer AI."""
import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, STEP
from fighter_classes import apply_class, HEAL_RANGE, HEAL_POOL, WEAPONS
from abilities import update_healing
from rifle import update_rifles
from tactics import assess, observe_all, destination_score, healer_bonus


def healer(pos, fit=50, **kw):
    f = Fighter(1, 0, pos, short_name='MED', character_id='MED', wait=20, **kw)
    f.ratings = {'healer_fit': fit}
    apply_class(f, 'Healer')
    return f


class HealerTests(unittest.TestCase):
    def scene(self):
        w = World()
        w.islands = []
        h = healer(V(300, 350))
        patient = Fighter(2, 0, V(450, 350), short_name='PAT', character_id='PAT', wait=20, health=100, max_health=200)
        enemy = Fighter(1, 1, V(900, 350), short_name='ENE', character_id='ENE', wait=20)
        w.fighters = [h, patient, enemy]
        return w, h, patient, enemy

    def test_sidearm_and_pool_scale_with_attributes(self):
        weak, strong = healer(V(0, 0), fit=20), healer(V(0, 0), fit=90)
        self.assertEqual((weak.weapon, weak.magazine, weak.ammo, weak.burst_size), ('Sidearm', 12, 12, 1))
        self.assertLess(weak.hit_damage, WEAPONS['Rifle']['hit_damage'])
        self.assertLess(weak.reload_duration, 7.5)
        self.assertLess(weak.heal_pool, strong.heal_pool)
        self.assertLess(weak.heal_rate, strong.heal_rate)
        self.assertAlmostEqual(healer(V(0, 0), fit=50).heal_pool, sum(HEAL_POOL)/2, delta=5)  # about 300

    def test_beam_heals_within_range_and_sight_and_spends_pool(self):
        w, h, patient, enemy = self.scene()
        h.heal_target = patient
        pool = h.heal_pool
        for _ in range(120):
            update_healing(w, STEP)
            update_rifles(w, STEP)
        healed = patient.health-100
        self.assertGreater(healed, 10)
        self.assertAlmostEqual(h.heal_pool, pool-healed, places=6)
        self.assertAlmostEqual(h.healing_done, healed, places=6)
        self.assertAlmostEqual(patient.healing_received, healed, places=6)
        self.assertEqual(h.shots, 0)  # no firing while beaming
        # Never above full health.
        patient.health = patient.max_health-1
        for _ in range(60): update_healing(w, STEP)
        self.assertEqual(patient.health, patient.max_health)
        # Not through terrain, not beyond range, not the dead, not enemies.
        patient.health = 100
        w.islands = [(V(375, 350), 30)]
        update_healing(w, STEP)
        self.assertIsNone(h.beam_target)
        w.islands = []
        patient.pos = V(300+HEAL_RANGE+5, 350)
        update_healing(w, STEP)
        self.assertIsNone(h.beam_target)
        h.heal_target, enemy.health = enemy, 50
        update_healing(w, STEP)
        self.assertIsNone(h.beam_target)

    def test_beam_needs_patient_in_front_and_turns_toward_them(self):
        w, h, patient, enemy = self.scene()
        h.angle = 180  # back to the patient
        h.heal_target = patient
        update_healing(w, STEP)
        self.assertIsNone(h.beam_target)
        for _ in range(240):
            update_healing(w, STEP)
            update_rifles(w, STEP)
            if h.beam_target: break
        self.assertIs(h.beam_target, patient)

    def test_empty_medkit_stops_healing(self):
        w, h, patient, enemy = self.scene()
        h.heal_target, h.heal_pool = patient, 5
        for _ in range(120): update_healing(w, STEP)
        self.assertEqual(h.heal_pool, 0)
        self.assertAlmostEqual(patient.health, 105)

    def test_ai_healer_chooses_patient_and_holds_in_range(self):
        w, h, patient, enemy = self.scene()
        assess(w, h, .4)
        self.assertEqual(h.intention, 'Heal teammate')
        self.assertIs(h.heal_target, patient)
        self.assertIs(h.support_target, patient)
        self.assertTrue(h.hold_anchor)
        self.assertIn('Healing PAT', h.reason)
        # Patient topped up: the healer moves on at once rather than holding the commitment.
        patient.health = patient.max_health
        w.time = .5
        assess(w, h, .4)
        self.assertNotEqual(h.intention, 'Heal teammate')
        self.assertIsNone(h.heal_target)

    def test_healer_moves_to_reach_far_patient_and_wounded_seek_healer(self):
        w, h, patient, enemy = self.scene()
        patient.pos = V(300, 700-11)
        assess(w, h, .4)
        self.assertEqual(h.intention, 'Heal teammate')
        self.assertFalse(h.hold_anchor)
        near, far = V(300, 600), V(300, 100)
        self.assertGreater(destination_score(w, h, near, 250), destination_score(w, h, far, 250))
        # A wounded teammate values cover within the healer's reach.
        patient.health = 60
        self.assertGreater(healer_bonus(w, patient, V(330, 360)), 0)
        self.assertEqual(healer_bonus(w, patient, V(1000, 600)), 0)
        h.heal_pool = 0
        self.assertEqual(healer_bonus(w, patient, V(330, 360)), 0)

    def test_assault_only_teams_have_no_healing(self):
        w = World(42)
        for _ in range(600): w.step()
        self.assertFalse(any(f.heal_pool_max or f.healing_received for f in w.fighters))


if __name__ == '__main__': unittest.main()
