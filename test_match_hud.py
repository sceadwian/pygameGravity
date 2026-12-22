"""v0.22 match screen (UI makeover U2): in-match tactics pills, arena picker, tucked arena dials,
wide-window layout."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
from teams import TeamStore
import paint
from paint import Painter


def click(pos):
    return pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos)


def restart():
    """pygame and its fonts as the tests after this one expect them."""
    pg.init()
    paint.reset()


class MatchHudTests(unittest.TestCase):
    def run_main(self, batches):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            store_class = TeamStore
            frames = iter(batches)
            with patch('team_builder.TeamStore', side_effect=lambda _, roster: store_class(path, roster)), \
                 patch('sys.argv', ['main.py', '--smoke', '--no-telemetry', '--smoke-seconds', '0.12']), \
                 patch('pygame.event.get', side_effect=lambda: next(frames, [])), patch('pygame.image.save'):
                self.addCleanup(restart)      # main ends with pygame.quit()
                return runpy.run_path(str(Path(__file__).with_name('main.py')))

    def test_tactics_pill_map_picker_and_dials(self):
        # Logical positions at the 1440x860 smoke window (arena x 24..1100, sidebar from x 1116).
        coral_mentality = (805, 76)          # second team's MENTALITY pill
        aggressive = (800, 92+6+2*28+14)     # third option in its picker
        map_button, slalom = (562, 76), (562, 92+6+2*26+13)
        dials = (1266, 812)
        state = self.run_main([[click(coral_mentality)], [click(aggressive)], [click(map_button)], [click(slalom)],
                               [click(dials)], []])
        w = state['world']
        self.assertEqual(w.mentalities, [0, 1])   # changed during the match, kept through the map restart
        self.assertEqual(w.map_index, 2)
        self.assertTrue(state['tactics_used'])
        self.assertTrue(state['dials_open'])
        self.assertIsNone(state['popover'])

    def test_click_outside_closes_picker_without_change(self):
        state = self.run_main([[click((259, 76))], [click((700, 500))], []])
        self.assertIsNone(state['popover'])
        self.assertEqual(state['world'].spacing, [1, 1])

    def test_wide_window_keeps_arena_beside_sidebar(self):
        surface = pg.Surface((2560, 1080))
        painter = Painter.for_window(surface, grow=True)
        self.assertGreater(painter.width, 1440)
        self.assertAlmostEqual(painter.scale, 1080/860)
        menu = Painter.for_window(surface)
        self.assertEqual(menu.width, 1440)


if __name__ == '__main__': unittest.main()
