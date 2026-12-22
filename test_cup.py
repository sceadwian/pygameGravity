"""v0.68: the I Am'nt Cup: the draw and byes, cup days between league matchdays, sudden death, places 1-4 and
their prizes, cup stats and the Cup MVP, the cup page. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import random
import tempfile
import types
import unittest
from pathlib import Path
import pygame as pg
import career as C
import cup as CUP
import awards as AW
from characters import load_roster
from test_career_profile import fline

pg.init()
MASTER = load_roster(extra_path=False)
ALL = load_roster()


def line(cid, **kw):
    return fline(cid) | dict(rounds=1, survived=1, deaths=0, seconds=60.0, classes={'Tank': 1}) | kw


def result(c, fx, winner, damage=(1.0, 1.0)):
    stats = [[line(x) for x in c.club(fx[s])['members']] for s in ('left', 'right')]
    return dict(winner=winner, survivors=[1, 1], kills=[1, 1], damage=list(damage), time=60.0, map_name='x',
                played=[[], []], stats=stats)


def play_day(c, pick=lambda c, fx: 0):
    """Every match of the day (sudden-death rounds too, as they appear); pick(c, fx) gives the winner side."""
    while not c.day_done():
        for i in c.day_fixtures():
            fx = c.fixtures[i]
            if fx['result'] is None: c.record(i, result(c, fx, pick(c, fx)))


def finish(c, pick=lambda c, fx: 0):
    while True:
        play_day(c, pick)
        if c.season_over(): return
        c.next_matchday()


def career(clubs=8, tiers=1, seed=3):
    c = C.Career.create(MASTER if clubs == 8 and tiers == 1 else ALL, [], clubs, seed=seed, tiers=tiers)
    c.pick(c.clubs[0]['id'])
    return c


class DrawTests(unittest.TestCase):
    def test_draw_gives_every_club_one_place_and_never_two_byes_in_a_tie(self):
        for n in (8, 10, 12, 14, 16):
            size = CUP.bracket_size(n)
            for seed in range(20):
                slots = CUP.draw([f'c{k}' for k in range(n)], size, random.Random(seed))
                self.assertEqual(sorted(x for x in slots if x), sorted(f'c{k}' for k in range(n)))
                self.assertEqual(slots.count(None), size-n)
                for j in range(size//2): self.assertTrue(slots[2*j] or slots[2*j+1])

    def test_cup_days_spread_and_end_before_the_last_league_day(self):
        for days, rounds in ((7, 3), (14, 3), (7, 4), (9, 4), (26, 4)):
            after = CUP.cup_days(days, rounds)
            self.assertEqual(len(after), rounds)
            self.assertEqual(after, sorted(set(after)))
            self.assertGreaterEqual(after[0], 1)
            self.assertLessEqual(after[-1], days-1)


class SeasonTests(unittest.TestCase):
    def test_cup_days_sit_between_league_days_and_tables_ignore_the_cup(self):
        c = career()
        cup = c.cup
        league = [fx for fx in c.fixtures if not c.is_cup(fx)]
        self.assertFalse(any(fx['matchday'] in cup['days'] for fx in league))         # cup days are the cup's own
        self.assertEqual(c.matchdays, 14+3)                                          # 8 clubs, double: 14 + 3 cup days
        finish(c)
        self.assertTrue(all(row['played'] == 14 for row in c.table(0)))              # cup matches not in the table
        self.assertEqual(len(c.cup['places']), 4)
        self.assertEqual(len(set(c.cup['places'])), 4)

    def test_places_one_to_four_and_the_prize_money(self):
        c = career()
        cash = {club['id']: club['cash'] for club in c.clubs}
        before = {cid: 0 for cid in cash}
        finish(c)
        cup = c.cup
        paid = {cid: 0 for cid in cash}
        wins = {cid: 0 for cid in cash}
        for fx in c.fixtures:
            if not c.is_cup(fx): continue
            for side, cid in enumerate((fx['left'], fx['right'])): paid[cid] += sum(fx['income'][side].values())
            k = fx['cup']
            if k['slot'] != 'third' and fx['result']['winner'] is not None:
                wins[(fx['left'], fx['right'])[fx['result']['winner']]] += 1
        ledger = [e for e in c.data['ledger'] if e['kind'] == 'cup']
        mine = c.control
        expect = wins[mine]*CUP.CUP_ROUND_WIN+(CUP.CUP_PRIZES[cup['places'].index(mine)] if mine in cup['places'] else 0)
        self.assertEqual(sum(e['amount'] for e in ledger), expect)
        self.assertEqual(wins[cup['places'][0]], 3)                                  # 8 clubs: three ties to win it
        self.assertEqual(CUP.CUP_PRIZES, (250_000, 150_000, 100_000, 60_000))

    def test_a_drawn_tie_gets_one_sudden_death_round_then_damage_decides(self):
        c = career()
        while c.cup_round_of_day() is None:
            play_day(c)
            c.next_matchday()
        first = [i for i in c.day_fixtures() if c.is_cup(c.fixtures[i])][0]
        fx = c.fixtures[first]
        c.record(first, result(c, fx, None))
        sd = [i for i in c.day_fixtures() if c.fixtures[i]['cup'].get('decider')] if c.is_cup(fx) else []
        self.assertEqual(len(sd), 1)
        self.assertFalse(c.day_done())
        d = c.fixtures[sd[0]]
        self.assertEqual((d['left'], d['right'], d['arena'], d['cup']['slot']), (fx['left'], fx['right'], fx['arena'], fx['cup']['slot']))
        import career_ui
        scr = career_ui.CareerScreen(Path(tempfile.mkdtemp()), types.SimpleNamespace(roster=MASTER, teams=[], assignments=[None, None]))
        scr.c = c
        self.assertEqual(scr.job(sd[0])['format'], 'single')                        # sudden death: one round
        c.record(sd[0], result(c, d, None, damage=(10.0, 50.0)))                   # drawn again: more damage wins
        self.assertEqual(c.cup['slots'][1][fx['cup']['slot']], d['right'])
        self.assertEqual(len([i for i in c.day_fixtures() if c.fixtures[i]['cup'].get('decider')]), 1)   # only one

    def test_own_fixture_is_the_sudden_death_round_while_it_is_unplayed(self):
        c = career()
        while c.cup_round_of_day() is None:
            play_day(c)
            c.next_matchday()
        own = c.own_fixture()
        if own is None: self.skipTest('your club had a bye')
        c.record(own, result(c, c.fixtures[own], None))
        again = c.own_fixture()
        self.assertNotEqual(again, own)
        self.assertTrue(c.fixtures[again]['cup']['decider'])

    def test_byes_with_ten_clubs_and_both_leagues_in_one_draw(self):
        c = career(10)
        self.assertEqual((c.cup['size'], c.cup['slots'][0].count(None)), (16, 6))
        finish(c, lambda c, fx: random.Random(fx['seed']).choice([0, 1]))
        self.assertEqual(len(set(c.cup['places'])), 4)
        c2 = career(16, tiers=2, seed=5)
        self.assertEqual(sorted(x for x in c2.cup['slots'][0]), sorted(club['id'] for club in c2.clubs))
        self.assertEqual({c2.tier_of(x) for x in c2.cup['slots'][0]}, {0, 1})

    def test_cup_stats_apart_cup_mvp_ceremony_and_records(self):
        c = career()
        finish(c)
        season = str(c.data['season'])
        cup_ids = {l['id'] for fx in c.fixtures if c.is_cup(fx) for side in fx['result']['stats'] for l in side}
        self.assertEqual(set(c.data['cup_stats'][season]), cup_ids)
        league_matches = sum(t['matches'] for t in c.data['stats'][season].values())
        self.assertEqual(league_matches, sum(len(side) for fx in c.fixtures if not c.is_cup(fx) for side in fx['result']['stats']))
        places = c.cup['places']
        c.close_season()
        self.assertEqual(c.data['history'][-1]['cup'], places)
        keys = [a['key'] for a in c.data['awards'][season]]
        self.assertIn('cup_mvp', keys)
        mvp = next(a for a in c.data['awards'][season] if a['key'] == 'cup_mvp')
        self.assertIn(mvp['player'], cup_ids)
        cards = AW.ceremony_cards(c, int(season))
        self.assertEqual([k['key'] for k in cards[:2]], ['champion', 'cup'])
        self.assertEqual(cards[1]['club'], places[0])
        recs = {label: who for label, who, *_ in AW.records(c)}
        self.assertEqual(recs['Most cups'], places[0])
        self.assertEqual(AW.fame_rows(c)[0]['cup'], places)
        self.assertIsNone(c.cup)                                                     # next season: drawn at the start
        c.data['phase'] = 'preseason'
        mine = c.control
        while len(c.squad(mine)) < C.SQUAD_MIN: c.sign(mine, c.cheapest_affordable(mine).character_id, 1)
        c.start_season()
        self.assertEqual(c.cup['season'], c.data['season'])

    def test_a_season_without_a_cup_still_plays(self):
        c = career()
        c.data['cup'] = None                                                         # a v0.67 save mid-season
        c.data['fixtures'] = [fx for fx in c.fixtures if not c.is_cup(fx)]
        finish(c)
        c.close_season()
        self.assertNotIn('cup_mvp', [a['key'] for a in c.data['awards']['1']])
        self.assertEqual([k['key'] for k in AW.ceremony_cards(c, 1)][0], 'champion')


class ScreenTests(unittest.TestCase):
    def test_cup_page_hub_and_save(self):
        import career_ui
        from paint import Painter
        folder = Path(tempfile.mkdtemp())
        c = career()
        c.path = C.new_path(folder)
        c.save()
        scr = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=MASTER, teams=[], assignments=[None, None]))
        scr.open(c.path)
        c = scr.c
        click = lambda rect: scr.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
        surf = pg.Surface((1440, 860))
        click(scr.cup_button)
        self.assertEqual(scr.page, 'cup')
        scr.draw(Painter(surf))                                                      # the draw, before any tie
        click(scr.back)
        while c.cup_round_of_day() is None:
            play_day(c)
            c.next_matchday()
        scr.draw(Painter(surf))                                                      # the hub on a cup day
        play_day(c)
        click(scr.cup_button)
        scr.draw(Painter(surf))
        click(scr.action_button)
        self.assertTrue(scr.cup_stats_on)
        scr.draw(Painter(surf))
        self.assertTrue(scr.cup_view.players)
        click(scr.action_button)
        finish(c)
        scr.draw(Painter(surf))                                                      # places 1-4 shown
        c.save()
        back = C.Career.load(c.path, MASTER)
        self.assertEqual(back.cup['places'], c.cup['places'])


if __name__ == '__main__':
    unittest.main()
