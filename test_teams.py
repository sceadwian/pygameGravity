import copy
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import random
import runpy
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
from characters import load_roster, master_only
from teams import TeamStore, draft_teams, team_report
from team_builder import TeamBuilder
from menu import MainMenu
from simulation import World
from career_stats import CareerStore
from telemetry import Recorder
from telemetry_reader import read_run


class TeamTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.roster = load_roster()
        self.ids = [c.character_id for c in self.roster]
        self.store = TeamStore(self.folder/'presets.json', self.roster)

    def test_save_reload_edit_revision_and_validation(self):
        team = self.store.save('Orbit', self.ids[:5])
        self.store.assign(0, team['id'])
        loaded = TeamStore(self.store.path, self.roster)
        self.assertEqual(loaded.matchup(), [team, None])
        renamed = loaded.save('Orbit A', self.ids[:5], team['id'])
        self.assertEqual(renamed['revision'], 1)
        edited = loaded.save('Orbit A', self.ids[1:6], team['id'])
        self.assertEqual(edited['id'], team['id'])
        self.assertEqual(edited['revision'], 2)
        before = self.store.path.read_bytes()
        for name, members in (('', self.ids[:5]), ('bad', self.ids[:4]), ('bad', [self.ids[0]]*5),
                              ('bad', self.ids[:4]+['missing']), ('Orbit A', self.ids[5:10])):
            with self.assertRaises(ValueError): loaded.save(name, members)
        self.assertEqual(self.store.path.read_bytes(), before)
        with patch('teams.os.replace', side_effect=OSError('disk full')):
            with self.assertRaises(OSError): loaded.save('Unsaved', self.ids[5:10])
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertFalse(any(t['name'] == 'Unsaved' for t in loaded.teams))

    def test_bad_file_is_preserved_and_missing_competitors_can_be_repaired(self):
        self.store.path.write_text('{broken', encoding='utf-8')
        broken = TeamStore(self.store.path, self.roster)
        self.assertTrue(broken.error)
        with self.assertRaises(ValueError): broken.save('Team', self.ids[:5])
        self.assertEqual(self.store.path.read_text(), '{broken')
        self.store.path.unlink()
        team = self.store.save('Repair', self.ids[:5])
        self.store.assign(0, team['id'])
        trimmed = self.roster[1:]
        loaded = TeamStore(self.store.path, trimmed)
        self.assertFalse(loaded.error)
        with self.assertRaises(ValueError): loaded.matchup()
        loaded.save('Repair', self.ids[1:6], team['id'])
        self.assertEqual(loaded.matchup()[0]['revision'], 2)

    def test_draft_preserves_old_seed_and_excludes_selected_players(self):
        expected = random.Random(42+310).sample(master_only(self.roster), 10)   # v0.51: never the extras
        players, _ = draft_teams(self.roster, 42)
        self.assertEqual(players, expected)
        team = self.store.save('Fixed', self.ids[:5])
        for side in (0, 1):
            presets = [None, None]
            presets[side] = team
            world = World(42, teams=presets)
            self.assertEqual([f.character_id for f in world.fighters[side*5:side*5+5]], team['members'])
            self.assertEqual(len({f.character_id for f in world.fighters}), 10)
            again = World(42, teams=presets)
            for _ in range(60): world.step(); again.step()
            self.assertEqual([f.pos for f in world.fighters], [f.pos for f in again.fighters])
        world = World(teams=[team, None])
        team['members'][0] = self.ids[6]
        self.assertEqual(world.team_presets[0]['members'][0], self.ids[0])

    def test_overlapping_opponents_are_rejected(self):
        a = self.store.save('A', self.ids[:5])
        b = self.store.save('B', self.ids[4:9])
        self.store.assign(0, a['id'])
        with self.assertRaises(ValueError): self.store.assign(1, b['id'])
        self.assertEqual(self.store.assignments, [a['id'], None])
        with self.assertRaises(ValueError): World(teams=[a, b])

    def test_team_results_count_matches_once_with_filters_and_historical_lineups(self):
        a = self.store.save('A', self.ids[:5])
        b = self.store.save('B', self.ids[5:10])
        path = self.folder/'history.sqlite3'
        history = CareerStore(path)
        world = World(teams=[a, b])
        world.time, world.round_over, world.winner = 60, True, 0
        world.fighters[0].shots, world.fighters[0].hits = 10, 4
        history.update('1_win', world, 'test', set())
        history.update('1_win', world, 'test', set())  # checkpoint replaces, never doubles.
        world.winner = 1
        history.update('2_loss', world, 'test', set())
        world.winner = None
        history.update('3_draw', world, 'test', set())
        world.round_over = False
        history.update('4_partial', world, 'test', set())
        world.round_over, world.winner = True, 0
        history.update('5_manual', world, 'test', {world.fighters[-1].character_id})
        # Same characters under a random draft must not acquire team credit.
        unassigned = copy.deepcopy(world)
        unassigned.team_presets = [None, None]
        history.update('6_random', unassigned, 'test', set())
        edited = self.store.save('A updated', self.ids[1:6], a['id'])
        report = team_report(path, edited)
        self.assertIn('Completed: 3   Wins: 1   Draws: 1   Losses: 1   Unfinished: 0', report)
        self.assertIn('Win rate: 33.3%', report)
        self.assertIn('Revision 1', report)
        self.assertIn(', '.join(a['members']), report)
        self.assertNotIn('6_random', report)
        self.assertIn('Completed: 4   Wins: 2', team_report(path, a, include_manual=True))
        self.assertIn('Unfinished: 1', team_report(path, a, include_partial=True))
        self.assertIn('Completed: 3   Wins: 1', team_report(path, b))

    def test_telemetry_header_keeps_team_snapshot(self):
        team = self.store.save('Orbit', self.ids[:5])
        world = World(teams=[None, team])
        logger = Recorder(self.folder/'logs')
        logger.start(world)
        logger.close()
        records, bad = read_run(logger.path)
        self.assertEqual(bad, 0)
        self.assertEqual(records[0]['teams'], [None, team])

    def test_real_menu_build_save_assign_apply_restart_and_reopen(self):
        builder = TeamBuilder(self.store.path, self.folder/'history.sqlite3')
        layout = MainMenu(builder.history_path, team_path=self.store.path)
        click = lambda rect: pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)
        key = lambda code: pg.event.Event(pg.KEYDOWN, key=code)
        batches = iter([
            [click(layout.buttons['teams'])],
            [click(builder.name_box), pg.event.Event(pg.TEXTINPUT, text='Orbit')],
            [click(pg.Rect(318, 252+i*24, 650, 23)) for i in range(5)],
            [click(builder.buttons['save'])], [click(builder.buttons['cyan'])],
            [click(builder.buttons['history'])], [key(pg.K_ESCAPE)],
            [click(builder.buttons['apply'])], [key(pg.K_RETURN)],
            [key(pg.K_r)], [key(pg.K_n)], [],
        ])
        store_type = TeamStore
        with patch('team_builder.TeamStore', side_effect=lambda path, roster: store_type(self.store.path, roster)), \
             patch('sys.argv', ['main.py', '--smoke', '--menu', '--no-telemetry', '--smoke-seconds', '0.2']), \
             patch('pygame.event.get', side_effect=lambda: next(batches, [])), patch('pygame.image.save'):
            state = runpy.run_path(str(Path(__file__).with_name('main.py')))
        world = state['world']
        self.assertEqual(world.seed, 43)
        self.assertEqual(world.team_presets[0]['name'], 'Orbit')
        expected = [c.character_id for c in builder.roster[:5]]
        self.assertEqual([f.character_id for f in world.fighters[:5]], expected)
        self.assertEqual(TeamStore(self.store.path, self.roster).matchup(), world.team_presets)
        self.assertEqual(len({f.character_id for f in world.fighters}), 10)


if __name__ == '__main__': unittest.main()
