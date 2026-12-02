"""v0.24 statistics screens: tables, sorting, filter chips, player selection, team overview."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import tempfile
import unittest
from pathlib import Path
import pygame as pg
from career_stats import CareerStore
from characters import load_roster
from paint import Painter
from simulation import World
from stats_screen import StatsScreen, team_matches, version_key, run_time
from telemetry_trends import load_observations


def click(rect, button=1):
    return pg.event.Event(pg.MOUSEBUTTONDOWN, button=button, pos=pg.Rect(rect).center)


class StatsScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.init()
        cls.folder = tempfile.TemporaryDirectory()
        cls.path = Path(cls.folder.name)/'history.sqlite3'
        roster = sorted(load_roster(), key=lambda c: c.character_id)
        cls.team = dict(id='team-a', name='Orbit', revision=1, members=[c.character_id for c in roster[:5]],
                        classes=['Assault', 'Assault', 'Healer', 'Assault', 'Tank'], color='Lime')
        other = dict(id='team-b', name='Comets', revision=1, members=[c.character_id for c in roster[5:10]],
                     classes=['Assault']*5, color='Gold')
        store = CareerStore(cls.path)
        for i, (version, seed) in enumerate((('0.22.0', 42), ('0.22.0', 43), ('0.23.0', 44))):
            w = World(seed, map_index=i, teams=[cls.team, other])
            for _ in range(240*60):
                if w.round_over: break
                w.step()
            w.round_over = True
            store.update(f'2026120{i+1}T10{i}000_run{i}.jsonl', w, version, set())

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def screen(self, team=None):
        s = StatsScreen(self.path)
        s.open(team)
        return s

    def test_tables_sorting_and_selection(self):
        s = self.screen()
        self.assertEqual(len(s.tables['players']), 10)
        self.assertEqual({r['key'] for r in s.tables['classes']}, {'Assault', 'Healer', 'Tank'})
        self.assertEqual(len(s.tables['arenas']), 3)
        damage = [r['values']['damage_min'] for r in s.sorted_rows('players')]
        self.assertEqual(damage, sorted(damage, reverse=True))           # default: damage per minute, best first
        s.handle(click(s.header_rects()['label']), s.header_rects()['label'].center)
        names = [r['label'].casefold() for r in s.sorted_rows('players')]
        self.assertEqual(names, sorted(names))
        s.handle(click(s.header_rects()['label']), s.header_rects()['label'].center)
        self.assertEqual([r['label'].casefold() for r in s.sorted_rows('players')], sorted(names, reverse=True))
        third = s.sorted_rows('players')[2]
        row = pg.Rect(s.table_rect().x+20, s.table_rect().y+44+2*26+5, 10, 10)
        s.handle(click(row), row.center)
        self.assertEqual(s.selected, third['key'])

    def test_filter_chips_cycle_versions_and_arenas(self):
        s = self.screen()
        self.assertEqual(s.versions, ['0.22.0', '0.23.0'])
        s.handle(click(s.filters['version']), s.filters['version'].center)
        self.assertEqual(s.version, '0.22.0')
        self.assertEqual(len({r['run'] for r in s.rows}), 2)
        s.handle(click(s.filters['version'], 3), s.filters['version'].center)   # right-click goes back
        self.assertIsNone(s.version)
        s.handle(click(s.filters['arena']), s.filters['arena'].center)
        self.assertEqual({r['arena'] for r in s.rows}, {s.arena})
        self.assertIn('Map: '+s.arena, '\n'.join(s.lines))
        self.assertEqual(s.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE)), 'back')

    def test_team_overview_and_matches(self):
        s = self.screen(self.team)
        self.assertEqual(s.tab, 'overview')
        matches = s.tables['matches']
        self.assertEqual(len(matches), 3)
        self.assertTrue(all(m['opponent'] == 'Comets' for m in matches))
        self.assertEqual(matches[0]['classes'], 'AAHAT')
        rows = [r for r in load_observations(self.path) if r['context'].get('team_id') == 'team-a']
        self.assertEqual(len(s.rows), len(rows))
        self.assertIn('Orbit', '\n'.join(s.lines))
        self.assertEqual([t for t, _ in s.tabs()], ['overview', 'matches', 'players', 'revisions', 'arenas', 'report'])

    def test_every_tab_draws(self):
        surface = pg.Surface((1440, 860))
        for team in (None, self.team):
            s = self.screen(team)
            for key, rect in s.tab_rects().items():
                s.handle(click(rect), rect.center)
                self.assertEqual(s.tab, key)
                s.draw(Painter(surface, mouse=(600, 400)))
        empty = StatsScreen(Path(self.folder.name)/'missing.sqlite3')
        empty.open()
        for key in [k for k, _ in empty.tabs()]:
            empty.tab = key
            empty.draw(Painter(surface))

    def test_helpers(self):
        self.assertLess(version_key('0.9.0'), version_key('0.10.0'))
        self.assertEqual(run_time('20261202T083445_303014d9.jsonl'), '2026-12-02 08:34')
        self.assertEqual(team_matches([]), [])


if __name__ == '__main__': unittest.main()
