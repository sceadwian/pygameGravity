"""v0.32 (Stage 4a/4c): personality in decisions. Patience is subtle and capped, panic needs low
discipline and composure and a cornered fighter, nothing else overrides orders, and personality off
plays exactly as before."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from pygame import Vector2 as V
from characters import derive, load_roster, apply_character, WEIGHTS
from simulation import World, Fighter
from tactics import assess, destination_score
import personality as P
import tactical_metrics as M
import trait_sweep

HERE = Path(__file__).resolve().parent


class AlwaysZero:
    """Stands in for the panic stream: every roll succeeds."""
    def random(self): return 0.


def scene(health=30, steadiness=.5, aggression=.5, personality=True):
    w = World(personality=personality)
    w.islands = []
    a = Fighter(1, 0, V(300, 350), health=health, max_health=200, aggression=aggression, steadiness=steadiness)
    b = Fighter(1, 1, V(700, 350))
    b.short_name = 'B1'
    w.fighters = [a, b]
    return w, a, b


class TraitTests(unittest.TestCase):
    def test_roster_values_become_patience_and_steadiness(self):
        row = {key: '50' for weights in WEIGHTS.values() for key in weights}
        row.update(character_id='x', patience='99', discipline='1', composure='21')
        c = derive(row)
        self.assertEqual(c.ratings['patience'], 99)
        self.assertEqual(c.ratings['steadiness'], 11)
        f = Fighter(1, 0, V())
        apply_character(f, c)
        self.assertAlmostEqual(f.patience, 1)
        self.assertAlmostEqual(f.steadiness, 10/98)
        self.assertTrue(all(0 <= g.ratings['steadiness'] <= 99 for g in load_roster()))

    def test_loyalty_is_not_used_in_decisions(self):
        for name in ('personality.py', 'tactics.py', 'team_call.py', 'roles.py'):
            code = (HERE/name).read_text(encoding='utf-8').replace('Loyalty is not used', '')
            self.assertNotIn('loyalty', code.lower(), name)

    def test_patience_is_capped_and_off_means_unchanged(self):
        w = World()
        f = Fighter(1, 0, V(), patience=1.)
        self.assertAlmostEqual(P.commit_time(w, f, 2.), 2.3)
        self.assertAlmostEqual(P.switch_margin(w, f, 8), 11)
        self.assertAlmostEqual(P.anchor_wait(w, f, .5), .575)
        f.patience = 0.
        self.assertAlmostEqual(P.commit_time(w, f, 2.), 1.7)
        self.assertAlmostEqual(P.switch_margin(w, f, 8), 5)
        w.personality = False
        self.assertEqual((P.commit_time(w, f, 2.), P.switch_margin(w, f, 8), P.anchor_wait(w, f, .5)), (2., 8, .5))

    def test_panic_chance(self):
        f = Fighter(1, 0, V())
        for steady, chance in ((1, 0), (.5, 0), (.25, .2), (0, .4)):
            f.steadiness = steady
            self.assertAlmostEqual(P.panic_chance(f), chance)

    def test_aggression_note(self):
        w = World()
        f = Fighter(1, 0, V(), aggression=1.)
        self.assertEqual(P.aggression_note(w, f, {'Engage': 60, 'Reposition': 57}, 'Engage'), 'Bold')
        self.assertEqual(P.aggression_note(w, f, {'Engage': 70, 'Reposition': 57}, 'Engage'), '')
        f.aggression = 0.
        self.assertEqual(P.aggression_note(w, f, {'Engage': 55, 'Reposition': 58}, 'Reposition'), 'Cautious')
        f.aggression = .55
        self.assertEqual(P.aggression_note(w, f, {'Engage': 55, 'Reposition': 58}, 'Reposition'), '')


class PanicTests(unittest.TestCase):
    def test_steady_fighter_never_panics_or_rolls(self):
        w, a, b = scene(steadiness=.5)
        state = w.mind_rng.getstate()
        assess(w, a, .1)
        self.assertEqual(a.intention, 'Withdraw')          # the old forced withdraw, unchanged
        self.assertNotIn('Desperate', a.reason)
        self.assertTrue(a.cornered)
        self.assertEqual(a.tactical['cornered_spells'], 1)
        self.assertEqual(a.tactical['panics'], 0)
        self.assertEqual(w.mind_rng.getstate(), state)

    def test_aggressive_unsteady_fighter_charges(self):
        w, a, b = scene(steadiness=0., aggression=.8)
        w.mind_rng = AlwaysZero()
        a.role, a.home = 'Hold', a.pos.copy()             # panic ignores the role for its moment
        assess(w, a, .1)
        self.assertEqual((a.intention, a.desperate), ('Engage', 'charge'))
        self.assertEqual(a.reason, 'Desperate at 15%: charging B1')
        self.assertFalse(a.hold_anchor)
        self.assertEqual(a.tactical['panic_charges'], 1)

    def test_calm_tempered_unsteady_fighter_bolts_into_the_open(self):
        w, a, b = scene(steadiness=0., aggression=.2)
        w.mind_rng = AlwaysZero()
        assess(w, a, .1)
        self.assertEqual((a.intention, a.desperate), ('Withdraw', 'bolt'))
        self.assertIn('bolting into the open', a.reason)
        # Normally cover wins; in a panic the far, open spot wins.
        w.islands = [(V(420, 470), 60)]
        hidden, open_far = V(420, 545), V(40, 120)
        self.assertGreater(destination_score(w, a, open_far, 300), destination_score(w, a, hidden, 220))
        a.desperate = ''
        self.assertGreater(destination_score(w, a, hidden, 220), destination_score(w, a, open_far, 300))

    def test_one_roll_per_spell_and_it_wears_off(self):
        w, a, b = scene(steadiness=0., aggression=.2)
        w.mind_rng = AlwaysZero()
        self.assertEqual(P.desperation(w, a, .15, [b], 400), 'bolt')
        self.assertEqual(P.desperation(w, a, .15, [b], 400), 'bolt')
        self.assertEqual(a.tactical['cornered_spells'], 1)
        w.time += P.PANIC_SECONDS+.1
        self.assertEqual(P.desperation(w, a, .15, [b], 400), '')      # over, and no new roll this spell
        self.assertEqual(a.tactical['panics'], 1)
        self.assertEqual(P.desperation(w, a, .5, [b], 400), '')       # healed: the spell ends
        self.assertFalse(a.cornered)
        self.assertEqual(P.desperation(w, a, .15, [b], 400), 'bolt')  # a new spell rolls again
        self.assertEqual(a.tactical['panics'], 2)

    def test_not_cornered_without_a_close_enemy(self):
        w, a, b = scene(steadiness=0.)
        w.mind_rng = AlwaysZero()
        self.assertEqual(P.desperation(w, a, .15, [b], 800), '')
        self.assertEqual(P.desperation(w, a, .15, [], 9999), '')
        self.assertEqual(P.desperation(w, a, .25, [b], 300), '')
        self.assertFalse(a.cornered)

    def test_personality_off_never_panics(self):
        w, a, b = scene(steadiness=0., personality=False)
        w.mind_rng = AlwaysZero()
        assess(w, a, .1)
        self.assertEqual((a.intention, a.desperate), ('Withdraw', ''))
        self.assertEqual(a.tactical['cornered_spells'], 0)


class MatchTests(unittest.TestCase):
    def test_patience_shows_in_a_match_and_off_adds_nothing(self):
        on, off = World(11, map_index=1), World(11, map_index=1, personality=False)
        state = off.mind_rng.getstate()
        for _ in range(120*40):
            on.step(); off.step()
        patient = [f for f in on.fighters if f.patience > .55]
        hasty = [f for f in on.fighters if f.patience < .5]
        self.assertGreater(sum(f.tactical['patient_holds'] for f in patient), 0)
        self.assertEqual(sum(f.tactical['patient_holds'] for f in hasty), 0)
        self.assertTrue(all(f.tactical['switches'] > 0 for f in on.fighters if f.alive))
        self.assertTrue(all(f.trait_note == '' and f.desperate == '' and f.tactical['patient_holds'] == 0
                            for f in off.fighters))
        self.assertEqual(off.mind_rng.getstate(), state)


class ReportTests(unittest.TestCase):
    def test_personality_table(self):
        tactical = dict(M.new_metrics(), sampled_seconds=60, switches=6, anchored_seconds=20,
                        cornered_spells=1, panics=1, panic_bolts=1)
        row = dict(run=0, seconds=60, kills=1, damage=100, died=1,
                   context=dict(personality=True, tactical=tactical, intention_time={'Engage': 30},
                                source_attributes=dict(aggression=80, patience=20, discipline=20, composure=30)))
        text = '\n'.join(M.personality_table([row]))
        self.assertRegex(text, r'Aggression +high +1 ')
        self.assertRegex(text, r'Patience +low +1 ')
        self.assertRegex(text, r'\nunder 35 +1 +1 +1 +100%')
        old = dict(row, context=dict(row['context'], tactical={}))
        self.assertIn('available from v0.32.0', M.personality_table([old])[1])

    def test_sweep_writes_only_its_own_report(self):
        watched = [HERE/'team_presets.json', HERE/'tournament.json', HERE/'telemetry_runs'/'character_history.sqlite3']
        before = [(p.stat().st_mtime, p.stat().st_size) if p.exists() else None for p in watched]
        self.assertEqual(trait_sweep.jobs(2000, 3, True), [(2000, True), (2000, False), (2001, True), (2001, False),
                                                           (2002, True), (2002, False)])
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            path = trait_sweep.main(['--seeds', '1', '--first', '2000', '--workers', '1', '--out', directory])
            text = path.read_text(encoding='utf-8')
            data = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
            self.assertEqual(sorted(p.suffix for p in Path(directory).iterdir()), ['.json', '.txt'])
        self.assertIn('BY PERSONALITY', text)
        self.assertIn('STYLE SHIFT', text)
        self.assertIn('BROKEN-CHARACTER CHECK', text)
        self.assertEqual([m['personality'] for m in data['matches']], [True, False])
        self.assertEqual([(p.stat().st_mtime, p.stat().st_size) if p.exists() else None for p in watched], before)


if __name__ == '__main__': unittest.main()
