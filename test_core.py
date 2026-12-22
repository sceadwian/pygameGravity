"""v0.35 (Stage 5c): Core mode, a zone in the middle of the arena, and the Elimination/Core picker.
Elimination must play exactly as before. Every file written here lives in a temporary folder."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
from pygame import Vector2 as V
import simulation
from simulation import World
from characters import load_roster
from teams import TeamStore
from match_series import Series, SINGLE, THREE
from round_break import RoundBreak
from tournament import Tournament
from tournament_ui import TournamentScreen
import core_mode
from core_mode import CORE, ELIMINATION, OPENS_AT, TO_WIN
import team_call
import tactics

HERE = Path(__file__).resolve().parent
TWIN_MOONS = 1   # open centre between the two moons


def at_start(world, time):
    """Fighters are still at their spawn walls (outside the Core); move the clock only."""
    world.time = time
    return world


class RuleTests(unittest.TestCase):
    def test_elimination_is_the_default_and_unknown_modes_fall_back(self):
        self.assertEqual(World(42).mode, ELIMINATION)
        self.assertEqual(World(42, mode='king of the hill').mode, ELIMINATION)
        w = at_start(World(42), 50)
        self.assertFalse(core_mode.is_open(w))
        self.assertIsNone(core_mode.update(w, 1))
        self.assertEqual(w.core_control, [0, 0])

    def test_closed_until_thirty_seconds(self):
        w = World(42, map_index=TWIN_MOONS, mode=CORE)
        w.fighters[0].pos = core_mode.centre(w)
        at_start(w, OPENS_AT-.01)
        self.assertIsNone(core_mode.update(w, 1))
        self.assertEqual(w.core_control, [0, 0])
        at_start(w, OPENS_AT)
        core_mode.update(w, 1)
        self.assertEqual((w.core_control, w.core_holder), ([1, 0], 0))

    def test_only_sole_presence_scores_and_contested_scores_nothing(self):
        w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 40)
        cyan, coral = w.fighters[0], w.fighters[5]
        cyan.pos = core_mode.centre(w)
        core_mode.update(w, 2)
        coral.pos = core_mode.centre(w)+V(40, 0)
        core_mode.update(w, 3)
        self.assertEqual((w.core_control, w.core_holder, w.core_counts), ([2, 0], 'contested', [1, 1]))
        cyan.alive = False                              # the fallen do not hold ground
        core_mode.update(w, 1)
        self.assertEqual((w.core_control, w.core_holder), ([2, 1], 1))
        self.assertEqual([h['holder'] for h in w.core_history], [0, 'contested', 1])
        self.assertAlmostEqual(coral.core_time, 4)

    def test_twenty_five_seconds_of_control_take_the_core(self):
        w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 40)
        w.fighters[0].pos, w.fighters[0].vel, w.fighters[0].state = core_mode.centre(w), V(), 'anchored'
        w.fighters[0].wait = 9
        w.core_control = [TO_WIN-.001, 0]
        w.step()
        self.assertTrue(w.round_over)
        self.assertEqual((w.winner, w.result), (0, 'CYAN TAKES THE CORE'))

    def test_time_limit_goes_to_more_control_or_is_a_draw(self):
        for control, winner, result in (([5, 3], 0, 'CYAN WINS ON CORE TIME'), ([2, 9], 1, 'CORAL WINS ON CORE TIME'),
                                        ([4, 4], None, 'DRAW / CORE LEVEL')):
            w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 120-simulation.STEP/2)
            w.core_control = control[:]
            w.step()
            self.assertEqual((w.round_over, w.winner, w.result), (True, winner, result))
        w = at_start(World(42, map_index=TWIN_MOONS), 120-simulation.STEP/2)
        w.step()
        self.assertEqual(w.result, 'DRAW / TIME LIMIT')                    # Elimination as before

    def test_elimination_still_wins_a_core_round(self):
        w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 50)
        w.core_control = [0, 20]
        for f in w.fighters[5:]: f.alive = False
        w.step()
        self.assertEqual((w.winner, w.result), (0, 'CYAN WINS'))


class BehaviourTests(unittest.TestCase):
    def test_spots_inside_the_open_core_score_higher(self):
        w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 20)
        f = w.fighters[0]
        inside, outside = core_mode.centre(w), V(200, 350)
        self.assertIsNone(tactics.destination_score(w, f, inside, 300))   # closed: as in Elimination
        at_start(w, 60)
        a, b = tactics.destination_score(w, f, inside, 300), tactics.destination_score(w, f, outside, 300)
        self.assertGreater(a, b+100)

    def test_urgency_grows_with_time_and_when_behind(self):
        w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 20)
        self.assertEqual(core_mode.urgency(w, 0), 0)
        at_start(w, OPENS_AT)
        early = core_mode.urgency(w, 0)
        at_start(w, OPENS_AT+60)
        late = core_mode.urgency(w, 0)
        w.core_control = [0, 10]
        behind = core_mode.urgency(w, 0)
        self.assertLess(early, late)
        self.assertLess(late, behind)
        self.assertTrue(core_mode.behind(w, 0))
        self.assertFalse(core_mode.behind(w, 1))

    def test_an_auto_team_call_pushes_when_behind_on_the_core(self):
        w = at_start(World(42, map_index=TWIN_MOONS, mode=CORE), 45)
        w.call_mode = [team_call.AUTO, team_call.AUTO]
        w.call_since = [-10, -10]
        w.core_control = [0, 6]
        w.ticks = team_call.EVERY
        team_call.update(w)
        self.assertEqual(w.calls, ['Push', 'Hold'])
        self.assertEqual(w.call_reason[0], 'behind on the Core')

    def test_a_core_round_plays_out_the_same_twice_and_fighters_go_in(self):
        def play():
            w = World(43, map_index=TWIN_MOONS, mode=CORE)
            while not w.round_over: w.step()
            return w
        a, b = play(), play()
        self.assertEqual((a.result, round(a.time, 6), a.core_control), (b.result, round(b.time, 6), b.core_control))
        self.assertGreater(sum(f.core_time for f in a.fighters), 5)
        self.assertGreater(sum(a.core_control), 0)


class PlumbingTests(unittest.TestCase):
    def test_series_carries_the_mode_and_core_seconds(self):
        s = Series(THREE, 42, TWIN_MOONS, [None, None], CORE)
        self.assertEqual(s.info()['mode'], CORE)
        self.assertEqual(Series(SINGLE, 42, 0, [None, None]).mode, ELIMINATION)
        seed, teams, draft = s.world_args()
        w = World(seed, map_index=s.map_index, teams=teams, draft_seed=draft, mode=s.mode)
        at_start(w, 120-simulation.STEP/2)
        w.core_control = [3, 1]
        w.step()
        s.record(w)
        self.assertEqual((s.rounds[0]['core'], s.points()[0] > 0), ([3, 1], True))
        self.assertEqual(s.totals(0)['core'], 3)

    def test_mode_is_remembered_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            store = TeamStore(path, load_roster())
            self.assertEqual(store.match_mode, ELIMINATION)
            store.set_match_mode(CORE)
            self.assertEqual(TeamStore(path, load_roster()).match_mode, CORE)
            with self.assertRaises(ValueError): store.set_match_mode('capture')
            store.set_match_mode(ELIMINATION)
            self.assertNotIn('match_mode', json.loads(path.read_text(encoding='utf-8')))   # reads like before
            data = json.loads(path.read_text(encoding='utf-8'))
            data['match_mode'] = 'capture'
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertIn('Invalid match mode', TeamStore(path, load_roster()).error)

    def test_tournaments_carry_the_mode(self):
        roster = load_roster()
        ids = [c.character_id for c in roster]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            store = TeamStore(folder/'presets.json', roster)
            teams = [store.save(n, ids[i*5:i*5+5]) for i, n in enumerate(('A', 'B', 'C'))]
            old = Tournament.create('T', teams, [0], 7)
            del old.data['mode']
            self.assertEqual(old.mode, ELIMINATION)
            with self.assertRaises(ValueError): Tournament.create('T', teams, [0], 7, mode='flags')
            screen = TournamentScreen(folder/'tournament.json', store)
            screen.match_mode = CORE
            screen.picked = [t['id'] for t in teams]
            self.assertTrue(screen.start(5))
            self.assertEqual(Tournament.load(folder/'tournament.json').mode, CORE)
            world = screen.make_world(0, None)
            self.assertEqual((world.mode, world.series['mode']), (CORE, CORE))

    def test_menu_mode_button(self):
        from menu import MainMenu
        pg.init()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'presets.json')
            event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=menu.mode_button.center)
            self.assertEqual(menu.handle(event, menu.mode_button.center), ('mode', CORE))

    def test_round_break_draws_a_core_round(self):
        from paint import Painter
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        s = Series(THREE, 42, TWIN_MOONS, [None, None], CORE)
        seed, teams, draft = s.world_args()
        w = at_start(World(seed, map_index=TWIN_MOONS, teams=teams, draft_seed=draft, mode=CORE), 40)
        w.fighters[0].pos = core_mode.centre(w)
        w.core_control = [TO_WIN-.001, 0]
        w.step()
        s.record(w)
        rb = RoundBreak({})
        rb.layout(pg.Rect(24, 100, 1076, 710))
        canvas = Painter.for_window(screen)
        canvas.mouse = (2000, 2000)
        rb.draw(canvas, s, [None, None])

    def test_core_match_in_the_app(self):
        """The app starts a Core match from the remembered mode and draws the open zone and summary."""
        roster = load_roster()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'team_presets.json'
            TeamStore(path, roster).set_match_mode(CORE)
            real_store = TeamStore
            real_init = World.__init__
            def init(self, *args, **kw):
                real_init(self, *args, **kw)
                self.time = 40                      # zone already open
                self.fighters[0].pos = core_mode.centre(self)
            with patch.object(simulation.World, '__init__', init), \
                    patch('team_builder.TeamStore', side_effect=lambda p, ros: real_store(path, ros)), \
                    patch('sys.argv', ['main.py', '--smoke', '--no-telemetry', '--smoke-seconds', '0.5', '--map', '2']), \
                    patch('pygame.image.save'):
                state = runpy.run_path(str(HERE/'main.py'))
            self.assertEqual((state['series'].mode, state['world'].mode), (CORE, CORE))
            self.assertGreater(state['world'].core_control[0], 0)


if __name__ == '__main__': unittest.main()
