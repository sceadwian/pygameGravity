"""Stage 2b: Healer sidearm, healing beam, medkit pool and Healer AI."""
import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, STEP
from fighter_classes import (apply_class, HEAL_RANGE, HEAL_POOL, WEAPONS, HEAL_SELF, HEAL_REGEN_DELAY, SAVE_SECONDS,
                             RESTOCK_UNTIL, RESTOCK_STILL)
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

    def test_healer_self_heals_from_medkit_and_medkit_regenerates(self):
        w, h, patient, enemy = self.scene()
        patient.health = patient.max_health  # nobody else needs healing
        h.health = 100
        pool = h.heal_pool
        for _ in range(120): update_healing(w, STEP)
        gained = h.health-100
        self.assertAlmostEqual(gained, h.heal_rate*HEAL_SELF, delta=.5)   # half the beam rate
        self.assertAlmostEqual(h.healing_self, gained, places=6)
        self.assertAlmostEqual(h.heal_pool, pool-gained, places=6)
        self.assertEqual(h.healing_done, 0)  # self-healing is not counted as healing teammates
        # Just shot: no self-healing until two calm seconds have passed.
        w.time, h.last_damage_time, h.health = 50, 49.5, 100
        for _ in range(60): update_healing(w, STEP)
        self.assertEqual(h.health, 100)
        w.time = 52
        for _ in range(60): update_healing(w, STEP)
        self.assertGreater(h.health, 100)
        h.healing_self = 0
        # Full health and idle: the medkit refills slowly after the delay, never above its maximum.
        h.health = h.max_health
        spent = h.heal_pool
        for _ in range(int((HEAL_REGEN_DELAY-.1)/STEP)): update_healing(w, STEP)
        self.assertEqual(h.heal_pool, spent)
        for _ in range(240): update_healing(w, STEP)
        self.assertGreater(h.heal_pool, spent)
        self.assertAlmostEqual(h.medkit_regenerated, h.heal_pool-spent, places=6)
        h.heal_pool = h.heal_pool_max-.01
        for _ in range(240): update_healing(w, STEP)
        self.assertEqual(h.heal_pool, h.heal_pool_max)

    def test_save_counts_a_teammate_beamed_in_danger_who_survives(self):
        w, h, patient, enemy = self.scene()
        patient.health = 40  # below 35% of 200
        h.heal_target = patient
        for _ in range(120):
            update_healing(w, STEP); update_rifles(w, STEP)
        self.assertIs(patient.rescue_by, h)
        h.heal_target = None
        w.time = patient.rescue_since+SAVE_SECONDS+.1
        update_healing(w, STEP)
        self.assertEqual(h.heal_saves, 1)
        self.assertIsNone(patient.rescue_by)
        # A beamed teammate who dies first is not a save.
        patient.health = 40
        h.heal_target = patient
        for _ in range(10): update_healing(w, STEP); update_rifles(w, STEP)
        w.damage_fighter(patient, enemy, 500)
        w.time += SAVE_SECONDS+1
        update_healing(w, STEP)
        self.assertEqual(h.heal_saves, 1)
        self.assertEqual(enemy.kills_by_class, {'Assault': 1})
        self.assertGreater(patient.damage_taken, 0)

    def test_assault_only_teams_have_no_healing(self):
        w = World(42)
        for _ in range(600): w.step()
        self.assertFalse(any(f.heal_pool_max or f.healing_received for f in w.fighters))

    def test_empty_medkit_locks_until_restocked_and_refills_faster_when_hidden(self):
        w, h, patient, enemy = self.scene()
        h.heal_pool, h.heal_target = 3, patient
        for _ in range(30): update_healing(w, STEP)
        self.assertTrue(h.medkit_restocking)
        self.assertEqual(h.restocks, 1)
        # Locked: no beam and no self-heal, so the refill delay is not restarted by trickles.
        h.health, h.last_damage_time = h.max_health-50, -99
        for _ in range(int((HEAL_REGEN_DELAY+1)/STEP)): update_healing(w, STEP)
        self.assertIsNone(h.beam_target)
        self.assertEqual(h.health, h.max_health-50)
        self.assertGreater(h.heal_pool, 0)
        # Anchored out of enemy sight: double rate. Drifting or seen: normal rate.
        h.state, h.exposed = 'anchored', False
        before = h.heal_pool
        update_healing(w, STEP)
        self.assertAlmostEqual(h.heal_pool-before, h.heal_regen*RESTOCK_STILL*STEP)
        h.exposed = True
        before = h.heal_pool
        update_healing(w, STEP)
        self.assertAlmostEqual(h.heal_pool-before, h.heal_regen*STEP)
        # Unlocks at the restock level; then the beam works again.
        h.exposed = False
        for _ in range(int(60/STEP)):
            update_healing(w, STEP)
            if not h.medkit_restocking: break
        self.assertFalse(h.medkit_restocking)
        self.assertAlmostEqual(h.heal_pool, RESTOCK_UNTIL*h.heal_pool_max, delta=1)
        self.assertGreater(h.restock_still_time, 0)
        update_healing(w, STEP)
        update_rifles(w, STEP)
        self.assertTrue(h.beam_wanted)

    def test_restocking_healer_holds_still_in_cover(self):
        w, h, patient, enemy = self.scene()
        h.medkit_restocking, h.heal_pool, h.state = True, 0, 'anchored'
        w.islands = [(V(600, 350), 60)]  # blocks the enemy's view
        patient.health = 60
        assess(w, h, .4)
        self.assertEqual(h.intention, 'Restock medkit')
        self.assertIsNone(h.heal_target)
        self.assertTrue(h.hold_anchor)
        self.assertIn('restock faster', h.reason)
        # In plain sight it moves to find cover instead of holding.
        w.islands, h.think_timer = [], 0
        assess(w, h, .4)
        self.assertEqual(h.intention, 'Restock medkit')
        self.assertFalse(h.hold_anchor)
        self.assertIn('finding cover', h.reason)

if __name__ == '__main__': unittest.main()
