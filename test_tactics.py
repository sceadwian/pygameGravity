import unittest
from pygame import Vector2 as V
from simulation import World, Fighter, Settings
from tactics import assess, destination_score, observe_all
from rifle import update_rifles


class TacticsTests(unittest.TestCase):
    def scene(self):
        w = World()
        w.islands = []
        a = Fighter(1, 0, V(300, 350), health=200, max_health=200, aggression=.5)
        b = Fighter(1, 1, V(700, 350))
        w.fighters = [a, b]
        return w, a, b

    def test_mentalities_change_choices_in_same_situation(self):
        outcomes = []
        for mentality in (-1, 1):
            w, a, b = self.scene()
            w.mentalities[0] = mentality
            a.health = 110
            assess(w, a, .1)
            outcomes.append(a.intention)
        self.assertEqual(outcomes, ['Withdraw', 'Engage'])

    def test_low_ammo_seeks_cover_before_reload(self):
        w, a, b = self.scene()
        a.ammo = 7
        assess(w, a, .1)
        self.assertEqual(a.intention, 'Reload safely')
        self.assertFalse(a.reload_requested)
        w.islands = [(V(500, 350), 80)]
        assess(w, a, .4)
        self.assertTrue(a.reload_requested)
        self.assertTrue(a.hold_anchor)
        update_rifles(w, .01)
        self.assertGreater(a.reload, 6)
        self.assertEqual(a.shots, 0)

    def test_reload_fallback_when_no_cover_reached(self):
        w, a, b = self.scene()
        a.ammo = 6
        assess(w, a, .1)
        w.time = 3.1
        assess(w, a, .4)
        self.assertTrue(a.reload_requested)

    def test_cover_anchor_scores_above_exposed_anchor(self):
        w, a, b = self.scene()
        w.islands = [(V(500, 350), 80)]
        a.known_threats = [b]
        a.intention = 'Withdraw'
        safe = destination_score(w, a, V(409, 350), 109)
        exposed = destination_score(w, a, V(300, 100), 250)
        self.assertGreater(safe, exposed)

    def test_manual_and_movement_only_bypass_intentions(self):
        w, a, b = self.scene()
        a.human = True
        a.ammo = 3
        assess(w, a, .1)
        self.assertEqual(a.intention, 'Manual')
        self.assertFalse(a.reload_requested)
        a.human = False
        a.hold_anchor = True
        w.settings.shooting = False
        assess(w, a, .1)
        self.assertFalse(a.hold_anchor)
        self.assertEqual(a.intention, 'Traverse')

    def test_intention_commitment_prevents_instant_flips(self):
        w, a, b = self.scene()
        assess(w, a, .1)
        self.assertEqual(a.intention, 'Engage')
        b.pos = V(2000, 2000)
        w.time = .4
        assess(w, a, .4)
        self.assertEqual(a.intention, 'Engage')
        w.time = 1.1
        assess(w, a, .4)
        self.assertEqual(a.intention, 'Engage')  # Engage is held for 2.5s to stay readable
        w.time = 2.6
        assess(w, a, .4)
        self.assertEqual(a.intention, 'Reposition')

    def test_view_cone_hides_unnoticed_enemy_behind(self):
        w, a, b = self.scene()
        a.angle = 180  # facing away from b
        observe_all(w)
        self.assertEqual(a.known_threats, [])
        self.assertTrue(a.exposed)  # still counted as exposed: the danger is real
        b.pos = V(450, 350)         # inside near-sense range
        observe_all(w)
        self.assertEqual(a.known_threats, [b])
        b.pos = V(700, 350)         # moved away, but stays known for a while
        w.time = 1.5
        observe_all(w)
        self.assertEqual(a.known_threats, [b])
        w.time = 3.6
        observe_all(w)
        self.assertEqual(a.known_threats, [])

    def test_hit_from_unseen_shooter_reveals_it_and_interrupts(self):
        w, a, b = self.scene()
        a.angle = 180
        a.ammo = 30
        assess(w, a, .1)
        self.assertEqual(a.known_threats, [])
        a.intention, a.intent_since = 'Reposition', w.time  # freshly committed
        w.time = .5
        w.damage_fighter(a, b, 12)
        self.assertEqual(a.surprise_hits, 1)
        self.assertIn(b, a.known_threats)
        self.assertEqual(a.think_timer, 0)
        assess(w, a, .01)
        self.assertEqual(a.intention, 'Engage')  # switched despite the 2.5s commitment
        self.assertIn('Hit by unseen', a.reason)
        w.time = .9
        w.damage_fighter(a, b, 12)
        self.assertEqual(a.surprise_hits, 1)  # already aware: not a second surprise


if __name__ == '__main__': unittest.main()
