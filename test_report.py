"""v0.36 (Stage 5d): match reports, and three-round matches counted once in team records.
Every file written here lives in a temporary folder."""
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
from teams import TeamStore, team_report
from match_series import Series, SINGLE, THREE, core_moments, match_points_after
from career_stats import CareerStore, group_matches
from tournament import Tournament
from tournament_ui import TournamentScreen
import match_report
from match_report_ui import ReportView

HERE = Path(__file__).resolve().parent


def fake_round(winner, alive=(5, 5), lineups=None, kills=(), result=None, time=50.):
    fighters = []
    for side in (0, 1):
        ids = lineups[side] if lineups else [f'C{side}{i}' for i in range(5)]
        for i, cid in enumerate(ids):
            fighters.append(NS(team=side, alive=i < alive[side], character_id=cid, name='N'+cid, short_name=cid[:3],
                               fighter_class='Assault', kills=1, damage=100., healing_done=0., damage_blocked=0.,
                               shots=10, hits=5))
    result = result or ('DRAW / TIME LIMIT' if winner is None else ('CYAN' if winner == 0 else 'CORAL')+' WINS')
    return NS(winner=winner, fighters=fighters, round_over=True, result=result, time=time, seed=1,
              kill_log=list(kills), call_history=[dict(t=12.3, team=0, call='Push', reason='1 up, healthier')],
              order_history=[dict(t=3., team=1, instruction='mentalities', value=1)], core_control=[0., 0.],
              core_history=[])


class RecordTests(unittest.TestCase):
    def test_kill_log_keeps_every_elimination(self):
        w = World(42)
        while not w.round_over: w.step()
        self.assertEqual(len(w.kill_log), sum(f.kills for f in w.fighters))
        self.assertEqual([k['t'] for k in w.kill_log], sorted(k['t'] for k in w.kill_log))
        dead = {f.character_id for f in w.fighters if not f.alive}
        self.assertEqual({k['victim'] for k in w.kill_log}, dead)

    def test_points_before_each_round_and_match_points_after(self):
        s = Series(THREE, 42, 0, [None, None])
        self.assertEqual(s.info()['points'], [0, 0])
        s.record(fake_round(0, (3, 0)))
        self.assertEqual(s.info()['points'], [3, 0])
        w = fake_round(1, (0, 4))
        w.series = s.info()
        self.assertEqual(match_points_after(w), [3, 4])
        w.series = None
        self.assertIsNone(match_points_after(w))

    def test_core_moments_drop_flicker(self):
        history = [dict(t=30, holder=0), dict(t=30.5, holder='contested'), dict(t=31, holder=0), dict(t=40, holder=None),
                   dict(t=41, holder=1)]
        self.assertEqual(core_moments(history), [dict(t=31, holder=0), dict(t=41, holder=1)])


class ReportTests(unittest.TestCase):
    def series(self):
        s = Series(THREE, 42, 1, [{'name': 'Iron Line', 'color': 'Sky'}, None], 'core')
        a = [f'A{i}' for i in range(5)]
        b = [f'B{i}' for i in range(5)]
        kills = [dict(t=5., killer='A0', victim='B0', team=0), dict(t=7., killer='A0', victim='B1', team=0),
                 dict(t=9., killer='B2', victim='A3', team=1)]
        s.record(fake_round(0, (3, 0), [a, b], kills))
        s.record(fake_round(1, (0, 4), [['S0']+a[1:], b]))                  # a substitute started round 2
        s.record(fake_round(None, (2, 2), [['S0']+a[1:], b], result='DRAW / CORE LEVEL', time=120.))
        return s

    def test_report_contents(self):
        r = match_report.build(self.series(), '0.36.0')
        json.dumps(r)                                                        # plain data
        self.assertEqual((r['teams'], r['points'], r['winner'], r['finished']), (['Iron Line', 'Right random draft'], [3, 4], 1, True))
        self.assertEqual(match_report.headline(r), 'Right random draft win 4 : 3 on survivor points')
        r1, r2, r3 = r['rounds']
        self.assertEqual(r2['subs'], [dict(side=0, slot=0, off='NA0', on='NS0')])
        self.assertEqual(r3['subs'], [])
        texts = [m['text'] for m in r1['moments']]
        self.assertTrue(texts[0].startswith('First blood: NA0 downs NB0'))
        self.assertIn('(double)', texts[1])
        self.assertTrue(texts[-1].startswith('Iron Line win the round'))
        self.assertEqual(r3['how'], 'Core level at the limit')
        self.assertEqual(r1['calls'][0]['call'], 'Push')
        self.assertEqual(r1['orders'][0]['instruction'], 'mentalities')
        self.assertEqual(len(r['players'][0]), 6)                            # five starters and the substitute

    def test_single_round_headline_and_how(self):
        s = Series(SINGLE, 42, 0, [None, None])
        s.record(fake_round(1, (0, 2)))
        r = match_report.build(s)
        self.assertEqual((r['points'], match_report.headline(r)), (None, 'Right random draft win  /  elimination'))
        self.assertEqual(match_report.how_decided('CORAL TAKES THE CORE'), 'Took the Core')

    def test_view_draws_every_tab_and_handles_input(self):
        from paint import Painter
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        view = ReportView(match_report.build(self.series()))
        canvas = Painter.for_window(screen)
        canvas.mouse = (2000, 2000)
        for tab in range(4):
            view.tab = tab
            view.draw(canvas, (40, 110, 1060, 690))
        self.assertIsNone(view.click(view.rects[('tab', 2)].center))
        self.assertEqual(view.tab, 2)
        view.key(pg.K_RIGHT)
        self.assertEqual(view.tab, 3)
        self.assertEqual(view.click(view.rects['close'].center), 'close')
        self.assertEqual(view.key(pg.K_ESCAPE), 'close')


def observation(run, team, winner, complete=True, series=None, points=None):
    return dict(run=run, complete=complete, arena='Crossroads', seed=1, version='0.36.0',
                context=dict(team=team, winner=winner, series=series, match_points=points, opponent_name='X'))


class GroupingTests(unittest.TestCase):
    def test_three_rounds_are_one_match_decided_on_points(self):
        sid = dict(id='abc', format='three', rounds=3)
        rows = [observation('r1', 1, 1, series=dict(sid, round=1), points=[0, 3]),
                observation('r2', 1, 0, series=dict(sid, round=2), points=[4, 3]),
                observation('r3', 1, 1, series=dict(sid, round=3), points=[4, 5]),
                observation('s1', 0, None)]
        matches = group_matches(rows)
        self.assertEqual(len(matches), 2)
        three = next(m for m in matches if m['rounds'] == 3)
        self.assertEqual((three['outcome'], three['points']), ('WIN', [5, 4]))      # team 1's view
        self.assertEqual(next(m for m in matches if m['rounds'] == 1)['outcome'], 'DRAW')

    def test_unfinished_and_older_three_round_matches(self):
        sid = dict(id='old', format='three', rounds=3)
        rows = [observation(f'r{k}', 0, w, series=dict(sid, round=k)) for k, w in ((1, 0), (2, 0), (3, 1))]
        self.assertEqual(group_matches(rows)[0]['outcome'], 'WIN')          # v0.34-0.35: rounds won
        self.assertEqual(group_matches(rows[:2])[0]['outcome'], 'UNFINISHED')

    def test_team_report_counts_a_three_round_match_once(self):
        roster = load_roster()
        ids = [c.character_id for c in roster]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            store = TeamStore(folder/'presets.json', roster)
            a = store.save('A', ids[:5])
            b = store.save('B', ids[5:10])
            history = CareerStore(folder/'history.sqlite3')
            s = Series(THREE, 7, 0, [a, b])
            for k in range(3):
                seed, teams, draft = s.world_args()
                w = World(seed, map_index=0, teams=teams, draft_seed=draft)
                w.series = s.info()
                while not w.round_over: w.step()
                s.record(w)
                history.update(f'run{k}', w, '0.36.0', set())
            report = team_report(folder/'history.sqlite3', a)
            self.assertIn('Completed: 1', report)
            self.assertIn('3 rounds played', report)
            outcome = {0: 'WIN', 1: 'LOSS', None: 'DRAW'}[s.winner()]
            self.assertIn({'WIN': 'Wins: 1', 'LOSS': 'Losses: 1', 'DRAW': 'Draws: 1'}[outcome], report)


class TournamentReportTests(unittest.TestCase):
    def test_fixtures_keep_their_report_and_the_hub_opens_it(self):
        roster = load_roster()
        ids = [c.character_id for c in roster]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            store = TeamStore(folder/'presets.json', roster)
            teams = [store.save(n, ids[i*5:i*5+5]) for i, n in enumerate(('A', 'B', 'C'))]
            screen = TournamentScreen(folder/'tournament.json', store)
            screen.picked = [t['id'] for t in teams]
            self.assertTrue(screen.start(5))
            screen.queue = [0]
            for _ in range(400):
                screen.tick(None, budget=1.)
                if not screen.busy(): break
            saved = Tournament.load(folder/'tournament.json')
            report = saved.fixtures[0]['result']['report']
            self.assertEqual((report['played'], report['teams'][0]), (1, saved.name_of(saved.fixtures[0]['left'])))
            i, rect = screen.fixture_rows()[0]
            self.assertIsNone(screen.handle_hub(rect.center))
            self.assertIsNotNone(screen.report_view)
            esc = pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, mod=0)
            self.assertIsNone(screen.handle(esc, None))                    # Esc closes the report first
            self.assertIsNone(screen.report_view)
            del screen.t.fixtures[0]['result']['report']                   # played before v0.36
            screen.open_report(0)
            self.assertIsNone(screen.report_view)
            self.assertIn('before v0.36', screen.message)


class MainReportTests(unittest.TestCase):
    def test_v_opens_the_report_after_a_round(self):
        real_init = World.__init__
        def init(self, *args, **kw):
            real_init(self, *args, **kw)
            while not self.round_over: self.step()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'team_presets.json'
            real_store = TeamStore
            key = lambda k: [pg.event.Event(pg.KEYDOWN, key=k, mod=0)]
            frames = iter([[], [], key(pg.K_RETURN), [], key(pg.K_v), [], key(pg.K_RIGHT), []])
            with patch.object(simulation.World, '__init__', init), \
                    patch('team_builder.TeamStore', side_effect=lambda p, ros: real_store(path, ros)), \
                    patch('sys.argv', ['main.py', '--smoke', '--no-telemetry', '--smoke-seconds', '0.14']), \
                    patch('pygame.event.get', side_effect=lambda *a, **k: next(frames, [])), patch('pygame.image.save'):
                state = runpy.run_path(str(HERE/'main.py'))
        view = state['report_view']
        self.assertIsNotNone(view)
        self.assertEqual((view.tab, view.report['played']), (1, 1))


if __name__ == '__main__': unittest.main()
