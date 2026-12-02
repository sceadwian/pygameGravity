import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pygame as pg
from menu import MainMenu
from stats_screen import REPORT_LINES
from career_stats import CareerStore
from simulation import World


class MenuTests(unittest.TestCase):
    def click(self, rect):
        return pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    def test_history_filters_and_scroll(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'history.sqlite3'
            world = World()
            world.time = 60
            world.fighters[0].shots = 10
            store = CareerStore(path)
            store.update('partial', world, 'test', set())
            menu = MainMenu(path)
            menu.page = 'stats'
            menu.refresh()
            self.assertIn('No matching records', '\n'.join(menu.lines))
            event = self.click(menu.filters['partial'])
            menu.handle(event, event.pos)
            self.assertIn('ALL SELECTED DATA', '\n'.join(menu.lines))
            self.assertIn('CHARACTER COMPARISON', '\n'.join(menu.lines))
            self.assertIn('MAP BREAKDOWN', '\n'.join(menu.lines))
            self.assertTrue(menu.stats.tables['players'])          # v0.24 tables built from the same records
            event = self.click(menu.stats.tab_rects()['report'])
            menu.handle(event, event.pos)
            menu.handle(pg.event.Event(pg.MOUSEWHEEL, y=-500))
            self.assertEqual(menu.scroll, len(menu.lines)-REPORT_LINES)
            menu.handle(pg.event.Event(pg.MOUSEWHEEL, y=500))
            self.assertEqual(menu.scroll, 0)
            world.round_over = True
            store.update('manual', world, 'test', {world.fighters[0].character_id})
            menu.partial = False
            menu.refresh()
            self.assertIn('No matching records', '\n'.join(menu.lines))
            event = self.click(menu.filters['manual'])
            menu.handle(event, event.pos)
            self.assertIn('ALL SELECTED DATA', '\n'.join(menu.lines))

    def test_application_menu_freezes_match_and_isolates_game_input(self):
        # Exercise actual event dispatch and rendering without a visible window.
        with tempfile.TemporaryDirectory() as folder:
            layout = MainMenu(Path(folder)/'missing.sqlite3')
            key = lambda code: pg.event.Event(pg.KEYDOWN, key=code)
            batches = iter([
                [], [self.click(layout.cards[9])], [key(pg.K_RETURN)],
                [key(pg.K_p)], [key(pg.K_ESCAPE)],
                [key(pg.K_r), key(pg.K_n), key(pg.K_SPACE), key(pg.K_1)],
                [self.click(layout.buttons['stats'])], [self.click(layout.back)],
                [key(pg.K_ESCAPE)], [],
            ])
            seen = []
            original = MainMenu.draw
            def draw(menu, canvas, fonts, world):
                seen.append((menu.page, world.ticks))
                original(menu, canvas, fonts, world)
            with patch('sys.argv', ['main.py', '--smoke', '--menu', '--no-telemetry', '--smoke-seconds', '0.1667']), \
                 patch('pygame.event.get', side_effect=lambda: next(batches, [])), \
                 patch.object(MainMenu, 'draw', draw), patch('pygame.image.save'):
                state = runpy.run_path(str(Path(__file__).with_name('main.py')))
            world = state['world']
            self.assertEqual(world.map_index, 9)
            self.assertEqual(world.seed, 42)
            self.assertTrue(world.fighters[0].human)
            self.assertEqual(world.ticks, 8)  # Only four live frames, two ticks each.
            self.assertEqual([tick for _, tick in seen], [0, 0, 4, 4, 4, 4])
            self.assertEqual(seen[-2][0], 'stats')
            self.assertIsNone(state['telemetry'].path)


if __name__ == '__main__': unittest.main()
