"""v0.33 (Stage 5a): a bench of up to three substitutes per saved team. The bench is saved, validated
and shown in the builder; it never changes who starts, so matches play exactly as before."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster
from teams import TeamStore, draft_teams, preset_bench, squad, BENCH_SIZE
from team_builder import TeamBuilder, bench_card, bench_class_chip, bench_up_chip
from tournament import check_entrants, shared_players


class BenchStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'presets.json'
        self.roster = load_roster()
        self.ids = [c.character_id for c in self.roster]
        self.store = TeamStore(self.path, self.roster)

    def test_bench_saves_reloads_and_keeps_the_revision(self):
        team = self.store.save('Deep', self.ids[:5], bench=self.ids[5:8], bench_classes=['Assault', 'Healer', 'Tank'])
        self.assertEqual(team['revision'], 1)
        again = TeamStore(self.path, self.roster).get(team['id'])
        self.assertEqual(preset_bench(again), (self.ids[5:8], ['Assault', 'Healer', 'Tank']))
        self.assertEqual(squad(again), self.ids[:8])
        # Changing only the bench keeps the lineup revision: the revision describes the five who start.
        team = self.store.save('Deep', self.ids[:5], team['id'], bench=self.ids[9:10])
        self.assertEqual((team['revision'], preset_bench(team)), (1, (self.ids[9:10], ['Assault'])))
        # Leaving the bench out keeps it, minus anyone who now starts.
        team = self.store.save('Deep', self.ids[:4]+self.ids[9:10], team['id'])
        self.assertEqual(team['revision'], 2)
        self.assertNotIn('bench', team)
        # An empty bench removes the field, so the file reads like an older preset.
        team = self.store.save('Deep', self.ids[:5], team['id'], bench=self.ids[5:6])
        team = self.store.save('Deep', self.ids[:5], team['id'], bench=[])
        self.assertNotIn('bench', team)

    def test_older_presets_have_an_empty_bench(self):
        team = self.store.save('Old', self.ids[:5])
        self.assertEqual(preset_bench(team), ([], []))
        self.assertEqual(preset_bench(None), ([], []))
        self.assertEqual(squad(team), self.ids[:5])

    def test_bad_benches_are_refused(self):
        bad = ((self.ids[5:9], None, 'up to 3'), ([self.ids[5]]*2, None, 'only once'),
               ([self.ids[0]], None, 'starter'), (self.ids[5:6], ['Wizard'], 'class'),
               (['NOPE'], None, 'missing'))
        for bench, classes, words in bad:
            with self.assertRaisesRegex(ValueError, words):
                self.store.save('Bad', self.ids[:5], bench=bench, bench_classes=classes)
        self.assertFalse(self.path.exists())
        self.assertEqual(BENCH_SIZE, 3)

    def test_bad_bench_in_the_file_is_reported_and_the_file_left_alone(self):
        self.store.save('Deep', self.ids[:5], bench=self.ids[5:7])
        data = json.loads(self.path.read_text(encoding='utf-8'))
        data['teams'][0]['bench'] = [self.ids[0]]
        data['teams'][0]['bench_classes'] = ['Assault']
        text = json.dumps(data)
        self.path.write_text(text, encoding='utf-8')
        store = TeamStore(self.path, self.roster)
        self.assertIn('starter cannot also sit on the bench', store.error)
        self.assertEqual(self.path.read_text(encoding='utf-8'), text)

    def test_substitutes_cannot_face_their_own_team_or_be_drafted(self):
        a = self.store.save('A', self.ids[:5], bench=self.ids[5:8])
        b = self.store.save('B', self.ids[10:15], bench=[self.ids[7]])
        self.store.assign(0, a['id'])
        with self.assertRaisesRegex(ValueError, 'share competitors'):
            self.store.assign(1, b['id'])
        # A random opponent never takes a substitute, across many seeds.
        for seed in range(40):
            players, _ = draft_teams(self.roster, seed, [a, None])
            self.assertFalse({p.character_id for p in players[5:]} & set(squad(a)))
            self.assertEqual([p.character_id for p in players[:5]], self.ids[:5])   # the bench never starts

    def test_drafts_without_a_bench_are_unchanged(self):
        team = self.store.save('A', self.ids[:5])
        before = [p.character_id for p in draft_teams(self.roster, 7, [team, None])[0]]
        self.assertEqual(before, [p.character_id for p in draft_teams(self.roster, 7, [dict(team, bench=[]), None])[0]])

    def test_tournament_entrants_cannot_share_substitutes(self):
        a = self.store.save('A', self.ids[:5], bench=self.ids[5:6])
        b = self.store.save('B', self.ids[10:15], bench=self.ids[5:6])
        c = self.store.save('C', self.ids[20:25])
        self.assertEqual(shared_players(a, b), self.ids[5:6])
        problems = check_entrants([a, b, c])
        self.assertEqual(len(problems), 1)
        self.assertIn('A and B share players', problems[0])


class BenchBuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.b = TeamBuilder(self.folder/'presets.json', self.folder/'none.sqlite3')

    def click(self, pos):
        self.b.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos), pos)

    def roster_row(self, i):
        return pg.Rect(318, 252+i*24, 650, 23).center

    def test_sixth_to_eighth_picks_join_the_bench_then_the_squad_is_full(self):
        b = self.b
        for i in range(9): self.click(self.roster_row(i))
        roster = [c.character_id for c in b.roster]
        self.assertEqual(b.members, roster[:5])
        self.assertEqual(b.bench, roster[5:8])
        self.assertIn('Squad is full', b.message)
        self.click(bench_class_chip(1).center)
        self.assertEqual(b.bench_classes, ['Assault', 'Healer', 'Assault'])
        self.click(self.roster_row(6))                       # clicking a substitute in the roster removes them
        self.assertEqual(b.bench, [roster[5], roster[7]])
        self.click(bench_card(0).midleft)                    # so does clicking the row itself
        self.assertEqual(b.bench, [roster[7]])

    def test_to_lineup_needs_a_free_slot_and_keeps_the_class(self):
        b = self.b
        for i in range(7): self.click(self.roster_row(i))
        self.click(bench_class_chip(1).center); self.click(bench_class_chip(1).center)     # Tank
        self.click(bench_up_chip(1).center)
        self.assertIn('Lineup full', b.message)
        self.assertEqual(len(b.bench), 2)
        self.click(pg.Rect(994, 250, 390, 30).midleft)       # remove starter 1
        self.click(bench_up_chip(1).center)
        self.assertEqual((len(b.members), len(b.bench)), (5, 1))
        self.assertEqual((b.classes[-1], b.roles[-1]), ('Tank', 'Free'))

    def test_bench_must_be_saved_before_assigning(self):
        b = self.b
        b.name = 'Deep'
        for i in range(6): self.click(self.roster_row(i))
        self.click(b.buttons['save'].center)
        saved = TeamStore(self.folder/'presets.json', b.roster).get(b.team_id)
        self.assertEqual(len(preset_bench(saved)[0]), 1)
        self.click(bench_class_chip(0).center)
        self.click(b.buttons['cyan'].center)
        self.assertEqual(b.message, 'Save your team changes first.')
        self.click(b.buttons['save'].center)
        self.click(b.buttons['cyan'].center)
        self.assertEqual(b.store.assignments[0], b.team_id)
        self.click(b.buttons['clear'].center)
        self.assertEqual((b.members, b.bench), ([], []))

    def test_builder_draws_with_a_bench(self):
        from paint import Painter
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        for i in range(8): self.click(self.roster_row(i))
        canvas = Painter.for_window(screen)
        canvas.mouse = (2000, 2000)
        self.b.draw(canvas, None, None)


if __name__ == '__main__': unittest.main()
