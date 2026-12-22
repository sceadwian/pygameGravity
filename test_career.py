"""Career mode C1 (v0.50): league making, fixtures, table, seasons, saving, the background worker and the
screens. Everything runs in temporary folders; the real team_presets.json is never written."""
import copy
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest import mock
import pygame as pg
from characters import load_roster
import career as C
from career_runner import Runner
from teams import TeamStore

ROSTER = load_roster()
IDS = [c.character_id for c in ROSTER]


def presets(n=3):
    return [dict(id=f'p{i}', name=f'Preset {i}', color='Lime', trim='White', pattern='dots',
                 members=IDS[i*5:i*5+5], classes=['Tank', 'Healer', 'Assault', 'Sniper', 'Assault']) for i in range(n)]


def fake(winner, a=3, b=1):
    return dict(winner=winner, survivors=[a, b], kills=[4, 2], damage=[900.0, 700.0], time=60.0, map_name='x')


class CareerTests(unittest.TestCase):
    def test_round_robin_meets_everyone(self):
        ids = list('ABCDEFGH')
        single = C.round_robin(ids)
        self.assertEqual(len(single), 7)
        for day in single: self.assertEqual(sorted(x for pair in day for x in pair), ids)   # everyone plays once a day
        pairs = Counter(frozenset(p) for day in single for p in day)
        self.assertEqual(set(pairs.values()), {1})
        self.assertEqual(len(pairs), len(list(combinations(ids, 2))))
        double = C.round_robin(ids, True)
        self.assertEqual(len(double), 14)
        ordered = Counter(p for day in double for p in day)
        self.assertEqual(set(ordered.values()), {1})                  # each pair once on each side
        homes = Counter(a for day in single for a, _ in day)
        self.assertLessEqual(max(homes.values())-min(homes.values()), 1)

    def test_league_is_dealt_without_sharing_players(self):
        self.assertEqual(C.bench_size(16, 123), 2)                      # the master roster alone: 16 x 8 is too many
        self.assertEqual((C.bench_size(8, 123), C.bench_size(16, 160)), (C.BENCH, C.BENCH))   # v1.2: a bench of 5
        for clubs, bench in ((16, C.bench_size(16, len(ROSTER))), (12, C.BENCH), (8, C.BENCH)):
            c = C.Career.create(ROSTER, presets(), clubs, seed=4)
            self.assertEqual(len(c.clubs), clubs)
            self.assertEqual(c.data['settings']['bench'], bench)
            used = [p for club in c.clubs for p in club['members']+club['bench']]
            self.assertEqual(len(used), len(set(used)))
            self.assertEqual(sorted(used+c.data['free_agents']+c.data['waiting']), sorted(IDS))     # v1.4: some wait
            for club in c.clubs:
                self.assertEqual((len(club['members']), len(club['bench']), len(club['bench_classes'])), (5, bench, bench))
            self.assertEqual(c.clubs[0]['members'], IDS[:5])               # saved teams keep their starters ...
            self.assertEqual(c.clubs[0]['classes'], presets()[0]['classes'])   # ... and classes
            self.assertEqual(len({club['name'] for club in c.clubs}), clubs)
            self.assertEqual(c.league_days, 2*(clubs-1))                    # v0.68: plus the cup's own days
        self.assertEqual(C.Career.create(ROSTER, presets(), 12, seed=4).data['clubs'],
                         C.Career.create(ROSTER, presets(), 12, seed=4).data['clubs'])    # same seed, same league
        with self.assertRaises(ValueError): C.Career.create(ROSTER, presets(), 9)

    def test_new_clubs_are_even(self):
        c = C.Career.create(ROSTER, [], 12, seed=9)
        by_id = {x.character_id: x for x in ROSTER}
        st = [c.club_strength(club['id'], by_id) for club in c.clubs]
        self.assertLess(max(st)-min(st), 2.5)

    def test_overlapping_preset_is_left_out_and_kits_are_valid(self):
        p = presets(2)
        p[1]['members'] = IDS[3:8]                     # shares two players with the first
        c = C.Career.create(ROSTER, p, 8, seed=1)
        self.assertEqual([club['source'] for club in c.clubs].count('preset'), 1)
        import theme as T
        for name, color, trim, pattern in C.CLUB_KITS:
            self.assertIn(color, T.PALETTE_NAMES)
            self.assertIn(pattern, T.PATTERNS)
            self.assertFalse(T.trim_clash(color, trim), name)
        self.assertEqual(len({k[1:] for k in C.CLUB_KITS}), len(C.CLUB_KITS))      # every kit differs

    def test_v130_clubs_and_renames(self):
        import theme as T
        self.assertEqual([k[0] for k in C.CLUB_KITS], [
            'Big Bay FC', 'Blue Woods', 'Botzinger Valley', 'AC Dry Falls', 'Fuh Qu', 'Furth Forest Ferns',
            'Eitch Qu Island', 'StX Angels', 'White Forest FC', 'Attica', 'La Pichard', 'Minato', 'Heidelberg',
            'Kalevipoeg', 'Minecraft IF', 'Kent Kno Hau'])
        p = presets(2)
        p[0]['name'], p[1]['name'] = 'Poop', 'Konforme'
        p[0]['away'] = 'Navy'
        c = C.Career.create(ROSTER, p, 8, seed=1)
        self.assertEqual([club['name'] for club in c.clubs][:3], ['PoopieMan67', 'Konforme', 'Big Bay FC'])
        self.assertEqual(c.preset(c.clubs[0]['id'])['away'], 'Navy')        # a saved team's away colour travels
        self.assertIsNone(c.preset(c.clubs[2]['id'])['away'])
        self.assertEqual(T.away_of(c.preset(c.clubs[2]['id'])), T.default_away('Sky', 'White'))
        kits = {(T.away_of(dict(color=k[1], trim=k[2]))) for k in C.CLUB_KITS}
        self.assertTrue(all(not T.clash(k[1], T.away_of(dict(color=k[1], trim=k[2]))) for k in C.CLUB_KITS), kits)

    def test_results_table_and_seasons(self):
        c = C.Career.create(ROSTER, presets(), 8, double=False, seed=3)
        c.pick(c.clubs[0]['id'])
        with self.assertRaises(ValueError): c.next_matchday()
        days = c.matchdays
        for day in range(days):
            for k, i in enumerate(c.day_fixtures()):
                self.assertTrue(c.record(i, fake(k % 2 if k < 3 else None)))
                self.assertFalse(c.record(i, fake(1)))                # never overwritten
            for i in c.day_fixtures():                                # v0.68: a drawn cup tie's sudden-death round
                if c.fixtures[i]['result'] is None: c.record(i, fake(0))
            if day < days-1:
                if c.day_fixtures(day+1):                             # v0.68: a cup day's ties come when it starts
                    later = c.day_fixtures(day+1)[0]
                    with self.assertRaises(ValueError): c.record(later, fake(0))   # only the current matchday
                c.next_matchday()
        self.assertTrue(c.season_over())
        table = c.table()
        self.assertEqual(sum(r['played'] for r in table), 2*sum(not c.is_cup(fx) for fx in c.fixtures))
        self.assertEqual(sum(r['points'] for r in table), sum(3 if fx['result']['winner'] is not None else 2 for fx in c.fixtures
                                                                     if not c.is_cup(fx)))
        self.assertEqual([r['points'] for r in table], sorted((r['points'] for r in table), reverse=True))
        old_seeds = [fx['seed'] for fx in c.fixtures]
        c.close_season()
        self.assertEqual((c.phase, c.fixtures), ('preseason', []))
        self.assertFalse(c.season_over())
        while len(c.squad(c.control)) < C.SQUAD_MIN: c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
        c.start_season()
        self.assertEqual((c.data['season'], c.matchday, len(c.data['history'])), (2, 0, 1))
        self.assertEqual(c.data['history'][0]['champion'], table[0]['club'])
        self.assertTrue(all(fx['result'] is None for fx in c.fixtures))
        self.assertNotEqual(old_seeds, [fx['seed'] for fx in c.fixtures])

    def test_three_round_points_count_as_the_difference(self):
        c = C.Career.create(ROSTER, [], 8, double=False, fmt='three', seed=3)
        i = c.day_fixtures()[0]
        c.record(i, dict(fake(0), points=[7, 2]))
        row = next(r for r in c.table() if r['club'] == c.fixtures[i]['left'])
        self.assertEqual((row['points'], row['sdiff']), (3, 5))

    def test_squad_swap_and_class(self):
        c = C.Career.create(ROSTER, presets(), 8, seed=2)
        c.pick('p0')
        club = c.club('p0')
        first, sub = club['members'][0], club['bench'][0]
        c.swap(0, 5)
        self.assertEqual((club['members'][0], club['bench'][0]), (sub, first))
        c.set_class(0, 'Shock')
        c.set_class(6, 'Melee')
        self.assertEqual((club['classes'][0], club['bench_classes'][1]), ('Shock', 'Melee'))
        with self.assertRaises(ValueError): c.set_class(0, 'Wizard')
        team = c.preset('p0')
        self.assertEqual((team['members'], team['bench']), (club['members'], club['bench']))
        team['members'][0] = 'x'
        self.assertNotEqual(club['members'][0], 'x')                    # a copy

    def test_save_load_and_list(self):
        with tempfile.TemporaryDirectory() as folder:
            c = C.Career.create(ROSTER, presets(), 10, seed=8, name='Test league')
            c.pick('p1')
            path = C.new_path(folder)
            c.save(path)
            again = C.Career.load(path)
            self.assertEqual(again.data, json.loads(json.dumps(c.data)))
            listed = C.saves(folder)
            self.assertEqual([(x[1], x[2], x[3]) for x in listed], [('Test league', 1, 'Preset 1')])
            Path(folder, 'career_broken.json').write_text('{', encoding='utf-8')
            self.assertEqual(len(C.saves(folder)), 1)                    # unreadable saves are skipped

    def test_worker_matches_an_in_process_match(self):
        from career_worker import play
        c = C.Career.create(ROSTER, presets(), 8, seed=11)
        i = c.day_fixtures()[0]
        fx = c.fixtures[i]
        job = dict(format='single', mode='elimination', seed=2, arena=0, teams=[c.preset(fx['left']), c.preset(fx['right'])])
        expected = play(copy.deepcopy(job))
        runner = Runner(workers=1)
        self.addCleanup(runner.stop)
        runner.add('k', job)
        got, end = [], time.time()+180
        while not got and time.time() < end and not runner.failed:
            got = runner.poll()
            time.sleep(.1)
        self.assertEqual(got, [('k', expected)])

    def test_runner_retries_then_reports_failure(self):
        runner = Runner(workers=2, command=[os.sys.executable, '-c', 'import sys; sys.exit("KeyError: 3")'])
        self.addCleanup(runner.stop)
        runner.add('bad', {})
        end = time.time()+60
        while not runner.failed and time.time() < end:
            self.assertEqual(runner.poll(), [])
            time.sleep(.05)
        self.assertEqual(runner.failed, ['bad'])
        self.assertIn('KeyError', runner.errors['bad'])                  # v1.14.1: the reason is kept
        runner.add('bad', {})                                            # asking again clears the failure
        self.assertEqual((runner.failed, runner.busy('bad')), ([], True))

    def test_a_stuck_worker_is_stopped(self):
        runner = Runner(1, command=[sys.executable, '-c', 'import time; time.sleep(60)'], limit=.3)
        self.addCleanup(runner.stop)
        runner.add('slow', {})
        end = time.time()+20
        while not runner.failed and time.time() < end:
            self.assertEqual(runner.poll(), [])
            time.sleep(.05)
        self.assertEqual(runner.failed, ['slow'])
        self.assertIn('no result after', runner.errors['slow'])

    def test_failed_matches_wait_until_you_ask_again(self):
        from career_ui import CareerScreen
        with tempfile.TemporaryDirectory() as folder:
            roster = load_roster()
            cs = CareerScreen(folder, types.SimpleNamespace(roster=roster, teams=[], assignments=[None, None]))
            self.addCleanup(cs.runner.stop)
            c = cs.c = C.Career.create(roster, [], 8, seed=4)
            c.pick(c.clubs[0]['id'])
            cs.runner._start = lambda key, job, tries: cs.runner.running.__setitem__(key, (mock.Mock(**{'poll.return_value': None}), job, tries, None, time.monotonic()))
            cs.page = 'hub'
            built, job = [], cs.job
            cs.job = lambda i: built.append(i) or job(i)
            for _ in range(3): cs.tick()
            others = [i for i in c.day_fixtures() if i != c.own_fixture()]
            self.assertEqual(built, others)                              # each job is built once, not every frame
            key = cs.key(others[0])
            cs.runner.running.pop(key, None)
            cs.runner.waiting = [w for w in cs.runner.waiting if w[0] != key]
            cs.runner.failed, cs.runner.errors = [key], {key: 'KeyError: x'}
            for _ in range(3): cs.tick()
            self.assertEqual((cs.failed_today(), len(built)), ([others[0]], len(others)))      # not tried again by itself
            self.assertIn('KeyError: x', cs.message)
            cs.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=cs.next_button.center), cs.next_button.center)
            self.assertEqual((cs.failed_today(), cs.runner.busy(key)), ([], True))

    def test_screens_and_menu(self):
        from menu import MainMenu
        from simulation import World
        pg.init()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            store = TeamStore(folder/'team_presets.json', ROSTER)
            for k, p in enumerate(presets(2)): store.save(p['name'], p['members'])
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'team_presets.json')
            event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=menu.buttons['career'].center)
            self.assertEqual(menu.handle(event, menu.buttons['career'].center), ('career', None))
            cs = menu.career
            self.addCleanup(cs.runner.stop)
            menu.page = 'career'
            click = lambda rect: menu.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
            self.assertEqual(cs.tiers, 4)                                 # v1.4: four leagues by default (v0.54: two)
            click(cs.count_buttons[8])
            self.assertEqual(cs.clubs, 12)                                # counts only apply to one league
            click(cs.tier_buttons[1])
            click(cs.count_buttons[8])
            click(cs.create_button)
            self.assertEqual((cs.page, len(cs.c.clubs)), ('pick', 8))
            self.assertTrue((folder/'careers').is_dir())
            click(cs.club_cards()[1])
            click(cs.manage_button)
            self.assertEqual((cs.page, cs.c.control), ('hub', cs.c.clubs[1]['id']))
            own = cs.c.own_fixture()
            self.assertEqual(click(cs.watch), ('career_watch', own))
            # The watched match finishes: its result is stored once.
            fx = cs.c.fixtures[own]
            world = World(2, map_index=0, teams=cs.teams_for(own))
            while not world.round_over: world.step()
            self.assertTrue(cs.recorded(own, world))
            self.assertFalse(cs.recorded(own, world))
            self.assertIsNotNone(C.Career.load(cs.c.path).fixtures[own]['result'])
            cs.runner.stop()
            click(cs.squad_button)
            self.assertEqual(cs.page, 'squad')
            club = cs.c.club(cs.c.control)
            first = club['members'][0]
            click(cs.squad_rows[0])
            click(cs.squad_rows[5])
            self.assertEqual(club['bench'][0], first)
            self.assertEqual(click(cs.back), None)
            self.assertEqual(cs.page, 'hub')
            self.assertEqual(click(cs.back), ('career_back', None))
            self.assertFalse((folder/'tournament.json').exists())
            self.assertEqual(json.loads((folder/'team_presets.json').read_text(encoding='utf-8'))['teams'][0]['name'],
                             'Preset 0')                                  # presets only read


if __name__ == '__main__':
    unittest.main()
