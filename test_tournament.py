"""v0.23: tournament schedule, results, table, final; team colours and clash handling."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import itertools
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
import theme as T
from characters import load_roster
from simulation import World
from teams import TeamStore
from tournament import Tournament, schedule, check_entrants


def make_teams(n):
    ids = [c.character_id for c in sorted(load_roster(), key=lambda c: c.character_id)]
    colors = T.PALETTE_NAMES
    return [dict(id=f't{i}', name=f'Team {i}', revision=1, members=ids[i*5:i*5+5], classes=['Assault']*5,
                 color=colors[i % len(colors)]) for i in range(n)]


class FakeWorld:
    """Just what Tournament.record reads."""
    def __init__(self, winner, survivors=(2, 0), damage=(300, 200)):
        class F:
            def __init__(self, team, alive, damage):
                self.team, self.alive, self.kills, self.damage = team, alive, 0, damage
        self.round_over, self.winner, self.time, self.map_name = True, winner, 50, 'Test'
        self.result = 'X'
        self.fighters = [F(s, i < survivors[s], damage[s]/5) for s in (0, 1) for i in range(5)]


class TournamentTests(unittest.TestCase):
    def test_schedule_pairs_everyone_once_and_alternates_sides(self):
        for n in (3, 4, 5, 6, 8):
            fixtures = schedule(range(n))
            self.assertEqual(sorted(tuple(sorted(f)) for f in fixtures), list(itertools.combinations(range(n), 2)))
            left = [sum(f[0] == t for f in fixtures) for t in range(n)]
            self.assertLessEqual(max(left)-min(left), 2)
        double = schedule(range(4), double=True)
        self.assertEqual(len(double), 12)
        self.assertEqual(len(set(double)), 12)   # every pair once on each side

    def test_entrants_must_not_share_players(self):
        teams = make_teams(3)
        self.assertEqual(check_entrants(teams), [])
        teams[2]['members'][0] = teams[0]['members'][0]
        self.assertTrue(any('share players' in p for p in check_entrants(teams)))
        self.assertTrue(check_entrants(teams[:2]))  # too few

    def test_league_table_final_and_champion(self):
        teams = make_teams(4)
        t = Tournament.create('Cup', teams, [0, 1], seed=100)
        self.assertEqual(len(t.fixtures), 6)
        self.assertEqual([fx['arena'] for fx in t.fixtures][:3], [0, 1, 0])
        self.assertEqual([fx['seed'] for fx in t.fixtures][:2], [100, 101])
        # t0 wins everything, t1 wins against t2 and t3, t2 and t3 draw.
        rank = {'t0': 0, 't1': 1, 't2': 2, 't3': 2}
        for i, fx in enumerate(t.fixtures):
            a, b = rank[fx['left']], rank[fx['right']]
            winner = None if a == b else (0 if a < b else 1)
            self.assertTrue(t.record(i, FakeWorld(winner)))
            self.assertFalse(t.record(i, FakeWorld(1)))   # never overwritten
        table = t.table()
        self.assertEqual([row['team'] for row in table[:2]], ['t0', 't1'])
        self.assertEqual((table[0]['points'], table[1]['points']), (9, 6))
        self.assertTrue(t.league_done())
        final = t.next_index()
        self.assertEqual(t.fixtures[final]['stage'], 'final')
        self.assertEqual({t.fixtures[final]['left'], t.fixtures[final]['right']}, {'t0', 't1'})
        # A drawn final is replayed with sides swapped; then a win decides it.
        t.record(final, FakeWorld(None))
        replay = t.next_index()
        self.assertEqual(t.fixtures[replay]['replay'], 1)
        self.assertEqual(t.fixtures[replay]['left'], t.fixtures[final]['right'])
        t.record(replay, FakeWorld(0))
        self.assertTrue(t.finished())
        self.assertEqual(t.data['champion'], t.fixtures[replay]['left'])
        self.assertIsNone(t.next_index())

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'tournament.json'
            t = Tournament.create('Cup', make_teams(3), [2], seed=7, double=True)
            t.record(0, FakeWorld(0))
            t.save(path)
            again = Tournament.load(path)
            self.assertEqual(again.data, t.data)
            self.assertEqual(len(again.fixtures), 6)

    def test_real_match_records_and_uses_team_snapshot(self):
        teams = make_teams(3)
        t = Tournament.create('Cup', teams, [0], seed=42)
        fx = t.fixtures[0]
        w = World(fx['seed'], map_index=fx['arena'], teams=[t.team(fx['left']), t.team(fx['right'])])
        self.assertEqual([f.character_id for f in w.fighters[:5]], t.team(fx['left'])['members'])
        while not w.round_over: w.step()
        t.record(0, w)
        r = t.fixtures[0]['result']
        self.assertEqual(sum(r['survivors']), sum(f.alive for f in w.fighters))
        if w.winner is not None: self.assertEqual(r['winner'], (fx['left'], fx['right'])[w.winner])

    def test_team_colours_resolve_clashes(self):
        self.assertEqual(T.match_colors([None, None]), ['Cyan', 'Coral'])
        # v1.3.0: the right team wears its away colour (automatic: the colour farthest from its own) ...
        self.assertEqual(T.match_colors([{'color': 'Lime'}, {'color': 'Lime'}]), ['Lime', 'Violet'])
        self.assertEqual(T.match_colors([{'color': 'Coral'}, {'color': 'Rose'}]), ['Coral', 'Forest'])
        self.assertEqual(T.match_colors([{'color': 'Coral'}, {'color': 'Rose', 'away': 'Navy'}]), ['Coral', 'Navy'])
        # ... and only when that clashes too, the first clear palette colour (Coral first).
        self.assertEqual(T.match_colors([{'color': 'Cyan'}, {'color': 'Teal', 'away': 'Mint'}]), ['Cyan', 'Coral'])
        self.assertEqual(T.match_colors([{'color': 'Sky'}, {'color': 'Gold'}]), ['Sky', 'Gold'])
        T.set_match_colors([{'color': 'Sky'}, {'color': 'Gold'}])
        self.assertEqual(T.TEAMS, [T.color_of('Sky'), T.color_of('Gold')])
        self.assertEqual(T.TEAM_NAMES, ['SKY', 'GOLD'])
        T.set_match_colors([None, None])

    def test_team_colour_saved_without_new_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            roster = load_roster()
            store = TeamStore(Path(folder)/'p.json', roster)
            members = [c.character_id for c in roster[:5]]
            team = store.save('Orbit', members, color='Lime')
            again = store.save('Orbit', members, team['id'], color='Ice')
            self.assertEqual((again['color'], again['revision']), ('Ice', 1))
            self.assertEqual(TeamStore(Path(folder)/'p.json', roster).get(team['id'])['color'], 'Ice')
            with self.assertRaises(ValueError): store.save('Orbit', members, team['id'], color='Plaid')


class TournamentScreenTests(unittest.TestCase):
    def test_setup_simulate_league_and_final_through_the_menu(self):
        """Pick three saved teams, start, simulate the league and the final; the champion is saved."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            roster = load_roster()
            store = TeamStore(folder/'team_presets.json', roster)
            for team in make_teams(3): store.save(team['name'], team['members'], color=team['color'])
            from menu import MainMenu
            layout = MainMenu(folder/'history.sqlite3', team_path=store.path)
            screen = layout.tournament
            click = lambda rect: pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)
            batches = iter([
                [click(layout.buttons['tournament'])],
                [click(screen.team_rows[0]), click(screen.team_rows[1]), click(screen.team_rows[2])],
                [click(screen.arena_chips[1])],            # Twin Moons off
                [click(screen.start_button)],
                [click(screen.simulate_rest)],
            ]+[[]]*2000)
            store_type = TeamStore
            real_init = TournamentScreen.__init__
            def sandboxed(self, path, team_store): real_init(self, folder/'tournament.json', team_store)
            with patch.object(TournamentScreen, '__init__', sandboxed),                  patch('team_builder.TeamStore', side_effect=lambda path, r: store_type(store.path, r)), \
                 patch('sys.argv', ['main.py', '--smoke', '--menu', '--no-telemetry', '--smoke-seconds', '6']), \
                 patch('pygame.event.get', side_effect=lambda: next(batches, [])), patch('pygame.image.save'), \
                 patch('menu.TournamentScreen.tick', autospec=True,
                       side_effect=lambda self, settings, budget=.025: real_tick(self, settings, 10)):
                state = runpy.run_path(str(Path(__file__).with_name('main.py')))
            t = state['menu'].tournament.t
            self.assertIsNotNone(t)
            self.assertNotIn(1, t.data['arenas'])
            self.assertTrue(t.league_done())
            self.assertEqual(len([fx for fx in t.fixtures if fx['stage'] == 'league']), 3)
            saved = Tournament.load(folder/'tournament.json')
            self.assertEqual(len(saved.fixtures), len(t.fixtures))
            self.assertEqual(state['world'].time, 0)   # the arena match never ran


from tournament_ui import TournamentScreen
real_tick = TournamentScreen.tick

if __name__ == '__main__': unittest.main()
