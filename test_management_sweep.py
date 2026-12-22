"""v0.37 (Stage 5e): the headless management sweep. Output goes to a temporary folder only."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import management_sweep as M


class SweepTests(unittest.TestCase):
    def test_setups_cover_every_build_and_style(self):
        self.assertEqual(len(M.SETUPS), len(M.BUILDS)*len(M.STYLES)+1)
        self.assertEqual(M.SETUPS['two_tanks_aggressive'][1:], ('two_tanks', 1, True))
        self.assertEqual(M.SETUPS['standard_free'][3], False)
        self.assertEqual(len(M.jobs(['standard_balanced'], M.MODES, 5, 3, True)), 12)

    def test_teams_use_the_suggested_roles(self):
        t = M.team('A', [f'C{i}' for i in range(5)], 'two_tanks', True)
        self.assertEqual(t['classes'], M.BUILDS['two_tanks'])
        self.assertEqual(sorted(t['roles']), sorted(['Advance', 'Flank', 'Hold', 'Escort', 'Support']))
        self.assertNotIn('roles', M.team('A', [f'C{i}' for i in range(5)], 'standard', False))

    def test_one_match_from_both_sides_and_modes(self):
        for mode in M.MODES:
            for swapped in (False, True):
                r = M.play(('two_healers_defensive', mode, 2001, swapped))
                self.assertIn(r['result'], ('win', 'loss', 'draw'))
                self.assertEqual(r['mode'], mode)
                if r['result'] == 'win': self.assertGreater(r['points_for'], 0)
                if mode == 'elimination': self.assertEqual(r['core_for']+r['core_against'], 0)
        # The same seed with the teams swapped is the same match seen from the other side.
        left, right = M.play(('standard_balanced', 'elimination', 2002, False)), M.play(('standard_balanced', 'elimination', 2002, True))
        self.assertEqual(left['map'], right['map'])

    def test_main_writes_a_report_to_the_folder_given(self):
        with tempfile.TemporaryDirectory() as folder:
            path = M.main(['--seeds', '1', '--no-swap', '--workers', '1', '--setups', 'standard_balanced,all_assault_aggressive',
                           '--out', folder])
            text = Path(path).read_text(encoding='utf-8')
            for part in ('ELIMINATION', 'CORE', 'BY BUILD', 'BY STYLE', 'MODE CHANGE', 'all_assault_aggressive'):
                self.assertIn(part, text)
            data = json.loads(Path(str(path).replace('.txt', '.json')).read_text(encoding='utf-8'))
            self.assertEqual(len(data['matches']), 4)
            self.assertEqual(len(list(Path(folder).iterdir())), 2)


if __name__ == '__main__': unittest.main()
