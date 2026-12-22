"""v0.44 (Stage 6f step 3): the headless class-vs-class sweep. Output goes to a temporary folder only."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import class_sweep as C
from characters import load_roster


class ClassSweepTests(unittest.TestCase):
    def test_every_entrant_has_a_tank_and_a_healer(self):
        roster = load_roster()
        self.assertEqual(len(C.ENTRANTS), 10)
        self.assertEqual(len(C.jobs(C.ENTRANTS, C.MODES, 2000, 12)), 45*2*12*2)
        for e in C.ENTRANTS:
            for k in range(0, 60, 5):
                classes = C.classes_for(e, roster[k:k+5])
                self.assertGreaterEqual(classes.count('Tank'), 1, e)
                self.assertGreaterEqual(classes.count('Healer'), 1, e)
            t = C.team('A', roster[:5], e)
            self.assertEqual(len(t['roles']), 5)

    def test_trading_builds_trades_players_and_sides(self):
        a = C.play(('standard', 'one_melee', 'elimination', 2001, False))
        b = C.play(('standard', 'one_melee', 'elimination', 2001, True))
        self.assertEqual(a['map'], b['map'])
        self.assertEqual(sorted(a['sides']['one_melee']['classes']), sorted(C.BUILDS['one_melee']))
        self.assertEqual(sorted(b['sides']['standard']['classes']), sorted(C.BUILDS['standard']))
        for r in (a, b): self.assertIn(r['result'], ('win', 'loss', 'draw'))
        # Seen from each side, results mirror each other.
        mine, theirs = C.seen_by([a], 'standard')[0], C.seen_by([a], 'one_melee')[0]
        self.assertEqual(C.FLIP[mine['result']], theirs['result'])
        self.assertEqual(mine['opponent'], 'one_melee')

    def test_main_writes_a_report_to_the_folder_given(self):
        with tempfile.TemporaryDirectory() as folder:
            path = C.main(['--seeds', '1', '--no-swap', '--workers', '1', '--entrants', 'standard,mixed',
                           '--modes', 'core', '--out', folder])
            text = Path(path).read_text(encoding='utf-8')
            for part in ('STANDINGS', 'HEAD TO HEAD, CORE', 'MIXED BY FIT DRAFTS', 'BY CLASS', 'mixed'):
                self.assertIn(part, text)
            data = json.loads(Path(path).with_suffix('.json').read_text(encoding='utf-8'))
            self.assertEqual(len(data['matches']), 1)
            self.assertEqual(len(list(Path(folder).iterdir())), 2)


if __name__ == '__main__': unittest.main()
