"""v0.34 (Stage 5b): single-round or three-round matches scored by survivor points, substitutions
only between rounds, a remembered format choice, and three-round tournaments. A single round must
play exactly as before."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import pygame as pg
import simulation
from simulation import World
from characters import load_roster
from teams import TeamStore, preset_bench
from match_series import Series, SINGLE, THREE, round_points, round_seed, substitute
from round_break import RoundBreak
from tournament import Tournament
from tournament_ui import TournamentScreen

HERE = Path(__file__).resolve().parent


def fake_round(winner, alive=(5, 5), seed=1):
    """A finished round: `alive` fighters left per side (the loser's count is ignored if it won)."""
    fighters = []
    for side in (0, 1):
        for i in range(5):
            fighters.append(NS(team=side, alive=i < alive[side], character_id=f'C{side}{i}', name=f'P{side}{i}',
                               short_name=f'P{side}{i}', fighter_class='Assault', kills=1, damage=100., healing_done=0.,
                               damage_blocked=0., shots=10, hits=5))
    result = 'DRAW / TIME LIMIT' if winner is None else ('CYAN' if winner == 0 else 'CORAL')+' WINS'
    return NS(winner=winner, fighters=fighters, round_over=True, result=result, time=50., seed=seed)


class SeriesTests(unittest.TestCase):
    def test_survivor_points(self):
        self.assertEqual(round_points(fake_round(0, (3, 0))), [3, 0])
        self.assertEqual(round_points(fake_round(1, (0, 5))), [0, 5])
        self.assertEqual(round_points(fake_round(None, (2, 2))), [0, 0])

    def test_three_rounds_are_all_played_and_points_decide(self):
        s = Series(THREE, 42, 0, [None, None])
        for w in (fake_round(0, (3, 0)), fake_round(1, (0, 2)), fake_round(None, (1, 1))):
            self.assertIsNone(s.winner())
            s.record(w)
        self.assertTrue(s.over())
        self.assertEqual((s.points(), s.winner()), ([3, 2], 0))
        self.assertEqual(s.totals(0)['points'], 3)
        self.assertEqual(s.totals(0)['kills'], 15)
        self.assertEqual(s.players(0)[0]['rounds'], 3)
        with self.assertRaisesRegex(ValueError, 'All rounds'):
            s.record(fake_round(0))
        level = Series(THREE, 42, 0, [None, None])
        for w in (fake_round(0, (2, 0)), fake_round(1, (0, 2)), fake_round(None)):
            level.record(w)
        self.assertEqual((level.points(), level.winner()), ([2, 2], None))      # equal points: a draw

    def test_a_single_round_is_the_round_result(self):
        s = Series(SINGLE, 42, 0, [None, None])
        self.assertEqual(s.total, 1)
        s.record(fake_round(1, (0, 1)))
        self.assertEqual((s.over(), s.winner()), (True, 1))
        with self.assertRaisesRegex(ValueError, 'not finished'):
            Series(SINGLE, 42, 0, [None, None]).record(NS(round_over=False))

    def test_round_one_is_the_old_world_and_random_sides_keep_their_players(self):
        self.assertEqual(round_seed(42, 0), 42)
        s = Series(THREE, 42, 0, [None, None])
        seed, teams, draft = s.world_args()
        a, b = World(42), World(seed, teams=teams, draft_seed=draft)
        for _ in range(600): a.step(); b.step()
        self.assertEqual([tuple(f.pos) for f in a.fighters], [tuple(f.pos) for f in b.fighters])
        rosters, seeds = [], []
        for _ in range(3):
            seed, teams, draft = s.world_args()
            w = World(seed, teams=teams, draft_seed=draft)
            rosters.append([f.character_id for f in w.fighters])
            seeds.append(seed)
            s.rounds.append({})       # pretend the round was played
        self.assertEqual(rosters[0], rosters[1])
        self.assertEqual(rosters[0], rosters[2])
        self.assertEqual(len(set(seeds)), 3)


class SubstitutionTests(unittest.TestCase):
    def setUp(self):
        roster = load_roster()
        self.ids = [c.character_id for c in roster]
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = TeamStore(Path(self.temp.name)/'presets.json', roster)
        self.team = self.store.save('Deep', self.ids[:5], classes=['Assault', 'Healer', 'Assault', 'Tank', 'Assault'],
                                    roles=['Escort', 'Hold', 'Free', 'Free', 'Free'], partners=[self.ids[1]]+[None]*4,
                                    bench=self.ids[5:7], bench_classes=['Tank', 'Healer'])

    def test_substitute_swaps_player_and_class_and_keeps_the_slot_role(self):
        t = substitute(self.team, 1, 1)
        self.assertEqual(t['members'][1], self.ids[6])
        self.assertEqual(preset_bench(t), ([self.ids[5], self.ids[1]], ['Tank', 'Healer']))
        self.assertEqual(t['classes'][1], 'Healer')
        self.assertEqual(t['roles'], self.team['roles'])
        self.assertEqual(t['partners'][0], self.ids[6])       # the Escort now guards the substitute
        self.assertEqual(self.team['members'][1], self.ids[1])  # the saved preset is untouched
        World(42, teams=[t, None])                               # the round lineup is a valid team
        with self.assertRaises(ValueError): substitute(self.team, 0, 2)

    def test_break_clicks_swap_within_one_team(self):
        s = Series(THREE, 42, 0, [self.team, None])
        s.record(fake_round(0, (2, 0)))
        rb = RoundBreak({c: c for c in self.ids})
        r = rb.layout(pg.Rect(24, 100, 1076, 710))
        self.assertIsNone(rb.click(s, r[('starter', 0, 2)].center))
        self.assertIsNone(rb.click(s, r[('bench', 0, 0)].center))
        self.assertEqual(s.teams[0]['members'][2], self.ids[5])
        self.assertEqual(s.teams[0]['classes'][2], 'Tank')
        self.assertIn('off', rb.message)
        rb.click(s, r[('bench', 0, 1)].center); rb.click(s, r[('starter', 0, 0)].center)   # bench first works too
        self.assertEqual(s.teams[0]['members'][0], self.ids[6])
        rb.click(s, r[('starter', 1, 0)].center)
        self.assertIn('random side has no bench', rb.message)
        self.assertEqual(rb.click(s, r['next'].center), 'next')
        self.assertEqual(s.start_teams[0]['members'], self.ids[:5])   # a rematch starts from the picks

    def test_a_career_bench_of_five_can_all_come_on(self):
        """v1.2: career squads of 10 bring five substitutes; every one has a row in the break."""
        from paint import Painter
        team = dict(self.team, bench=self.ids[5:10], bench_classes=['Tank', 'Healer', 'Assault', 'Assault', 'Tank'])
        s = Series(THREE, 42, 0, [team, None])
        s.record(fake_round(0, (2, 0)))
        rb = RoundBreak({c: c for c in self.ids})
        r = rb.layout(pg.Rect(24, 100, 1076, 710))
        rows = [r[('bench', 0, i)] for i in range(5)]
        self.assertTrue(all(row.bottom < r['next'].top-20 for row in rows))      # clear of the buttons
        rb.click(s, r[('starter', 0, 4)].center)
        rb.click(s, rows[4].center)
        self.assertEqual((s.teams[0]['members'][4], s.teams[0]['classes'][4]), (self.ids[9], 'Tank'))
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        canvas = Painter.for_window(screen)
        canvas.mouse = (2000, 2000)
        rb.draw(canvas, s, [team, None])
        short = Series(THREE, 42, 0, [self.team, None])                         # a bench of two: no fifth row
        short.record(fake_round(0, (2, 0)))
        self.assertIsNone(rb.click(short, rows[4].center))
        self.assertEqual(short.teams[0]['members'], self.ids[:5])

    def test_break_draws(self):
        from paint import Painter
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        s = Series(THREE, 42, 0, [self.team, None])
        s.record(fake_round(None))
        rb = RoundBreak({})
        rb.layout(pg.Rect(24, 100, 1076, 710))
        canvas = Painter.for_window(screen)
        canvas.mouse = (2000, 2000)
        rb.draw(canvas, s, [self.team, None])


class FormatStoreTests(unittest.TestCase):
    def test_format_is_remembered_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            store = TeamStore(path, load_roster())
            self.assertEqual(store.match_format, SINGLE)
            store.set_match_format(THREE)
            self.assertEqual(TeamStore(path, load_roster()).match_format, THREE)
            with self.assertRaises(ValueError): store.set_match_format('five')
            store.set_match_format(SINGLE)
            self.assertNotIn('match_format', json.loads(path.read_text(encoding='utf-8')))   # reads like before
            data = json.loads(path.read_text(encoding='utf-8'))
            data['match_format'] = 'best of 9'
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertIn('Invalid match format', TeamStore(path, load_roster()).error)


class TournamentRoundTests(unittest.TestCase):
    def setUp(self):
        roster = load_roster()
        ids = [c.character_id for c in roster]
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.store = TeamStore(self.folder/'presets.json', roster)
        self.teams = [self.store.save(n, ids[i*5:i*5+5]) for i, n in enumerate(('A', 'B', 'C'))]

    def test_old_tournaments_are_single_rounds(self):
        t = Tournament.create('T', self.teams, [0], 7)
        del t.data['format']
        self.assertEqual(t.format, SINGLE)
        with self.assertRaises(ValueError): Tournament.create('T', self.teams, [0], 7, match_format='nine')

    def test_three_round_results_store_points_and_rank_on_point_difference(self):
        t = Tournament.create('T', self.teams, [0], 7, match_format=THREE)
        for index, rounds in ((0, ((0, (4, 0)), (None, (1, 1)), (1, (0, 1)))), (1, ((1, (0, 5)), (1, (0, 5)), (0, (1, 0))))):
            s = Series(THREE, 7, 0, [None, None])
            for winner, alive in rounds: s.record(fake_round(winner, alive))
            self.assertTrue(t.record(index, None, s))
            self.assertFalse(t.record(index, None, s))               # never overwritten
        r = t.fixtures[0]['result']
        self.assertEqual((r['points'], len(r['rounds'])), ([4, 1], 3))
        self.assertEqual(r['winner'], t.fixtures[0]['left'])
        rows = {row['team']: row for row in t.table()}
        f0, f1 = t.fixtures[0], t.fixtures[1]
        only = ({f0['left'], f0['right']}-{f1['left'], f1['right']}).pop()      # played fixture 0 only
        self.assertEqual(rows[only]['sdiff'], 3 if only == f0['left'] else -3)   # point difference 4:1
        self.assertEqual(sum(row['sdiff'] for row in rows.values()), 0)

    def test_simulated_three_round_fixture(self):
        screen = TournamentScreen(self.folder/'tournament.json', self.store)
        screen.match_format = THREE
        screen.picked = [t['id'] for t in self.teams]
        self.assertTrue(screen.start(5))
        runs = []
        screen.on_simulated = lambda world, run: runs.append((run, world.series['round']))
        screen.queue = [0]
        for _ in range(400):
            screen.tick(None, budget=1.)
            if not screen.busy(): break
        result = screen.t.fixtures[0]['result']
        self.assertEqual(len(result['rounds']), 3)
        self.assertEqual([r for _, r in runs], [1, 2, 3])
        self.assertTrue(runs[0][0].endswith('-1-r1'))
        self.assertEqual(sum(result['points']), sum(max(r['points']) for r in result['rounds']))
        self.assertEqual(Tournament.load(self.folder/'tournament.json').format, THREE)


class MainRoundTests(unittest.TestCase):
    def test_three_round_match_in_the_app_with_a_substitution(self):
        """Each round ends at once (the world is played out at creation); the break swaps a player in."""
        roster = sorted(load_roster(), key=lambda c: c.name.casefold())
        ids = [c.character_id for c in roster]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'team_presets.json'
            store = TeamStore(path, roster)
            a = store.save('A', ids[:5], bench=ids[5:6])
            store.assign(0, a['id'])
            store.set_match_format(THREE)
            real_init = World.__init__
            def init(self, *args, **kw):
                real_init(self, *args, **kw)
                while not self.round_over: self.step()
            real_store = TeamStore
            rb = RoundBreak({})
            r = rb.layout(pg.Rect(24, 100, 1076, 710))
            click = lambda pos: [pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos),
                                 pg.event.Event(pg.MOUSEBUTTONUP, button=1, pos=pos)]
            enter = [pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN, mod=0)]
            frames = iter([[], [], click(r[('starter', 0, 0)].center), click(r[('bench', 0, 0)].center), enter,
                           [], [], enter, [], []])
            with patch.object(simulation.World, '__init__', init), \
                    patch('team_builder.TeamStore', side_effect=lambda p, ros: real_store(path, ros)), \
                    patch('sys.argv', ['main.py', '--smoke', '--no-telemetry', '--smoke-seconds', '0.17']), \
                    patch('pygame.event.get', side_effect=lambda *a, **k: next(frames, [])), patch('pygame.image.save'):
                state = runpy.run_path(str(HERE/'main.py'))
        series = state['series']
        self.assertTrue(series.over())
        self.assertEqual(series.rounds[0]['lineups'][0][0], ids[0])
        self.assertEqual(series.rounds[1]['lineups'][0][0], ids[5])     # the substitute started round 2
        self.assertEqual(series.rounds[2]['lineups'][0][0], ids[5])
        self.assertEqual(state['world'].series['round'], 3)
        self.assertEqual(series.points(), [sum(rd['points'][0] for rd in series.rounds),
                                           sum(rd['points'][1] for rd in series.rounds)])


if __name__ == '__main__': unittest.main()
