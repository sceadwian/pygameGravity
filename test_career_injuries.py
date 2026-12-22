"""Career C5 (v0.58): injuries: one injured player per club at a time (v1.2: up to two), resilience sets the chance, recovery the
length, stand-ins from the bench, the setting, growth and transfers. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from collections import Counter
import json
from pathlib import Path
import random
import statistics
import tempfile
import unittest
from unittest import mock
import pygame as pg
from characters import load_roster
from fighter_classes import fit
import career as C
from teams import TeamStore

ROSTER = load_roster()
BY = {c.character_id: c for c in ROSTER}


def career(seed=5, injuries=True, tiers=1):
    c = C.Career.create(ROSTER, [], 8, seed=seed, injuries=injuries, tiers=tiers)
    c.pick(c.clubs[0]['id'])
    return c


def line(cid, deaths=1, cls='Assault'):
    return dict(id=cid, kills=0, deaths=deaths, damage=50, taken=0, healing=0, blocked=0, shots=1, hits=1, saves=0,
                seconds=60.0, rounds=1, survived=1-deaths, classes={cls: 1})


def result(c, fx, deaths=1, rng=None):
    rng = rng or random.Random(1)
    sides = [c.club(fx['left'])['members'], c.club(fx['right'])['members']]
    return dict(winner=0, survivors=[1, 0], kills=[1, 1], damage=[1.0, 0.0], time=60.0, map_name='x',
                played=sides, stats=[[line(x, deaths if rng.random() < .6 else 0) for x in s] for s in sides])


def play_day(c, rng=None):
    for i in c.day_fixtures():
        if c.fixtures[i]['result'] is None: c.record(i, result(c, c.fixtures[i], rng=rng))


class InjuryTests(unittest.TestCase):
    def test_up_to_two_injured_players_at_a_time(self):
        c = career()
        most = 0
        with mock.patch.object(C, 'INJURIES_PER_SEASON', 10**6):            # every chance comes true
            play_day(c)
            hurt = {x['id']: c.club_injured(x['id']) for x in c.clubs}
            self.assertTrue(all(len(v) == 1 for v in hurt.values()))         # one a match at most
            for _ in range(3):
                c.next_matchday()
                play_day(c)
                for club in c.clubs:
                    n = len(c.club_injured(club['id']))
                    self.assertLessEqual(n, C.INJURY_CAP)
                    most = max(most, n)
        self.assertEqual(most, C.INJURY_CAP)                                # v1.2: two at once do happen
        first = hurt[c.control][0]
        k = c.injuries[first]
        self.assertEqual(k['back'], k['day']+1+k['length'])
        log = Counter(e['club'] for e in c.data['injury_log'])
        self.assertTrue(all(n <= 4 for n in log.values()))

    def test_resilience_sets_the_chance_and_recovery_the_length(self):
        c = career()
        tough = next(ch for ch in ROSTER if ch.attributes['resilience'] >= 90)
        soft = next(ch for ch in ROSTER if ch.attributes['resilience'] <= 30)
        self.assertLess(c.injury_resistance(tough.character_id), .6)
        self.assertGreater(c.injury_resistance(soft.character_id), 1.19)
        lengths = {True: [], False: []}
        quick = [ch.character_id for ch in ROSTER if ch.attributes['recovery'] >= 85]
        slow = [ch.character_id for ch in ROSTER if ch.attributes['recovery'] <= 20]
        self.assertTrue(quick and slow)
        with mock.patch.object(C, 'INJURIES_PER_SEASON', 10**6):
            for seed in range(40):
                for ids, key in ((quick, True), (slow, False)):
                    c.data['injuries'] = {}
                    fx = dict(left=c.control, right=c.clubs[1]['id'], matchday=0, seed=seed)
                    cid = c.injure_after(fx, 0, dict(stats=[[line(ids[seed % len(ids)])], []]))
                    lengths[key].append(c.injuries[cid]['length'])
        self.assertLessEqual(max(lengths[True]), 2)
        self.assertGreaterEqual(min(lengths[False]), 3)
        for n in lengths[True]+lengths[False]: self.assertIn(n, (1, 2, 3, 4))

    def test_stand_in_for_the_match_only(self):
        c = career()
        club = c.club(c.control)
        starter, cls = club['members'][2], club['classes'][2]
        c.injuries[starter] = dict(club=c.control, season=1, day=0, length=2, back=3)
        best = max(club['bench'], key=lambda b: (fit(c.people[b], cls), b))
        self.assertEqual(c.stand_in(c.control, starter), best)
        team = c.preset(c.control, 1)
        self.assertEqual(team['members'][2], best)
        self.assertEqual(team['classes'][2], cls)                      # the stand-in plays the injured player's class
        self.assertNotIn(starter, team['members']+team['bench'])
        self.assertEqual(len(team['bench']), len(team['bench_classes']))
        self.assertEqual(club['members'][2], starter)                  # the saved lineup is unchanged
        self.assertNotIn(best, c.preset(c.control, 3)['members'])       # back on matchday 4 (index 3)
        self.assertEqual(c.preset(c.control, 3)['members'][2], starter)
        for b in club['bench']: c.injuries[b] = dict(club=c.control, season=1, day=0, length=2, back=3)
        self.assertEqual(c.preset(c.control, 1)['members'][2], starter)    # nobody healthy: they play
        self.assertEqual(c.preset(c.control, 1)['bench'], [])

    def test_setting_off(self):
        c = career(injuries=False)
        self.assertFalse(c.data['settings']['injuries'])
        with mock.patch.object(C, 'INJURIES_PER_SEASON', 10**6):
            for _ in range(3):
                play_day(c)
                c.next_matchday()
        self.assertEqual((c.injuries, c.data['injury_log']), ({}, []))

    def test_growth_transfers_and_season_end(self):
        c = career()
        cid = c.club(c.control)['members'][0]
        c.injuries[cid] = dict(club=c.control, season=1, day=2, length=3, back=6)
        c.data['injury_log'].append(dict(season=1, player=cid, club=c.control, day=2, length=3))
        self.assertEqual(c.missed(cid), 3)
        for _ in range(c.season_days-3): c.add_stats(line(cid, 0), c.control, 'won')
        c.data['matchday'] = 3
        changes = c.develop(1)
        points = round(C.GROWTH_BASE+C.GROWTH_LEARNING*BY[cid].attributes['learning']/99)
        self.assertEqual(sum(changes[cid].values()), points)            # missed days do not count against growth
        other = c.clubs[1]['id']
        c.data['matchday'] = 3
        buyer_hurt = c.squad(other)[0]
        c.injuries[buyer_hurt] = dict(club=other, season=1, day=2, length=3, back=6)
        self.assertFalse(c.injury_clash(other, cid))                       # v1.2: one injured leaves room
        c.injuries[c.squad(other)[1]] = dict(club=other, season=1, day=2, length=3, back=6)
        self.assertTrue(c.injury_clash(other, cid))
        self.assertIsNone(c.bid(other, cid, 1000, random.Random(0)))
        healthy_worth = c.worth(c.clubs[2]['id'], cid)
        del c.injuries[cid]
        if healthy_worth:
            self.assertAlmostEqual(healthy_worth, c.worth(c.clubs[2]['id'], cid)*C.INJURED_VALUE)
        theirs = c.squad(other)[0]
        c.release(c.squad(c.control)[-1])
        for k in (0, 1): c.injuries[c.squad(c.control)[k]] = dict(club=c.control, season=1, day=2, length=3, back=6)
        self.assertEqual(c.can_buy(theirs), f'Injured, and you already have {C.INJURY_CAP} injured players.')
        c.data['matchday'] = 0
        rng = random.Random(2)
        while True:
            play_day(c, rng)
            if c.matchday >= c.matchdays-1: break
            c.next_matchday()
        c.close_season()
        self.assertEqual(c.injuries, {})                                # healed over the pre-season

    def test_about_four_a_season_and_sometimes_two_at_once(self):
        per, overlap, days, many = [], 0, 0, 0
        for seed in (1, 2):
            rng = random.Random(seed)
            c = career(seed, tiers=2)
            for season in (1, 2, 3):
                while True:
                    play_day(c, rng)
                    overlap += sum(len(c.club_injured(x['id'])) == 2 for x in c.clubs)
                    many += sum(len(c.club_injured(x['id'])) > C.INJURY_CAP for x in c.clubs)
                    days += len(c.clubs)
                    if c.matchday >= c.matchdays-1: break
                    c.next_matchday()
                counts = Counter(e['club'] for e in c.data['injury_log'] if e['season'] == season)
                per += [counts.get(x['id'], 0) for x in c.clubs]
                c.close_season()
                while len(c.squad(c.control)) < C.SQUAD_MIN and c.cheapest_affordable(c.control):
                    c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
                c.start_season()
        self.assertEqual(many, 0)
        self.assertTrue(.05 <= overlap/days <= .30, overlap/days)            # v1.2: two out on some matchdays
        self.assertTrue(3.0 <= statistics.mean(per) <= 5.5, statistics.mean(per))
        self.assertGreaterEqual(sum(2 <= n <= 7 for n in per)/len(per), .75)

    def test_old_save_and_screens(self):
        from menu import MainMenu
        from paint import Painter
        import career_ui
        with tempfile.TemporaryDirectory() as folder:
            c = career()
            path = Path(folder, 'career_x.json')
            c.save(path)
            data = json.loads(path.read_text(encoding='utf-8'))
            del data['injuries'], data['injury_log'], data['settings']['injuries']
            path.write_text(json.dumps(data), encoding='utf-8')
            again = C.Career.load(path, ROSTER)
            self.assertEqual((again.injuries, again.data['injury_log']), ({}, []))
            self.assertIsNone(again.injure_after(dict(left=again.control, right=again.clubs[1]['id'], matchday=0, seed=1),
                                                 0, dict(stats=[[], []])))
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            TeamStore(folder/'team_presets.json', ROSTER)
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'team_presets.json')
            cs = menu.career
            self.addCleanup(cs.runner.stop)
            cs.runner.add = lambda *a, **k: None
            menu.page = 'career'
            click = lambda rect: menu.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
            draw = lambda: cs.draw(Painter.for_window(screen))
            draw()
            click(cs.injury_buttons[False])
            self.assertFalse(cs.injuries)
            click(cs.injury_buttons[True])
            click(cs.create_button)
            self.assertTrue(cs.c.data['settings']['injuries'])
            click(cs.club_cards()[0])
            click(cs.manage_button)
            c = cs.c
            hurt = c.club(c.control)['members'][0]
            c.injuries[hurt] = dict(club=c.control, season=1, day=0, length=2, back=3)
            note = career_ui.injury_note(c, c.control, 0)
            self.assertIn(c.people[hurt].name, note)
            self.assertIn('plays instead', note)
            draw()                                                     # the hub with the note
            click(cs.squad_button)
            draw()
            cs.open_profile(hurt)
            draw()
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
