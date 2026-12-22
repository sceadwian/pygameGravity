"""Career C2c (v0.54): two leagues of 8 with promotion and relegation, and season money that does not depend on
the league's length. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from collections import Counter
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster
import career as C
from teams import TeamStore
from awards import champions
from retirement import RENEW_MIN, RENEW_SHARE


def renewal_paid(c, club_id):
    """v1.7: what a computer club paid at the last close to renew its one player (0 if nobody)."""
    season = c.data['history'][-1]['season']
    fees = [k['fee'] for k in c.contracts.values() if k['club'] == club_id and k.get('renewed') == season]
    return sum(max(RENEW_MIN, C.round_k(f*RENEW_SHARE)) for f in fees)


def AW_champions(c):
    return champions(c, 1)

ROSTER = load_roster()
BY_ID = {c.character_id: c for c in ROSTER}


def result(winner):
    return dict(winner=winner, survivors=[2, 1], kills=[1, 1], damage=[900.0, 800.0], time=60.0, map_name='x')


def play_season(c, pick=lambda fx: 0):
    while True:
        for i in c.day_fixtures():
            if c.fixtures[i]['result'] is None: c.record(i, result(pick(c.fixtures[i])))
        if c.matchday >= c.matchdays-1: return
        c.next_matchday()


class TierTests(unittest.TestCase):
    def test_two_leagues_of_eight(self):
        c = C.Career.create(ROSTER, [], seed=3, tiers=2)
        self.assertEqual((len(c.clubs), c.tiers, c.season_days), (16, 2, 14))
        self.assertEqual(Counter(club['tier'] for club in c.clubs), {0: 8, 1: 8})
        a = [c.club_strength(x['id'], BY_ID) for x in c.clubs if x['tier'] == 0]
        b = [c.club_strength(x['id'], BY_ID) for x in c.clubs if x['tier'] == 1]
        self.assertGreaterEqual(min(a), max(b))                        # the strongest 8 start in League A
        self.assertEqual(c.league_days, 14)
        for day in sorted({fx['matchday'] for fx in c.fixtures if not c.is_cup(fx)}):     # v0.68: league days
            fixtures = [c.fixtures[i] for i in c.day_fixtures(day)]
            self.assertEqual(Counter(fx['tier'] for fx in fixtures), {0: 4, 1: 4})   # both leagues play every matchday
            for fx in fixtures:
                self.assertEqual(c.tier_of(fx['left']), fx['tier'])
                self.assertEqual(c.tier_of(fx['right']), fx['tier'])
        self.assertEqual(len(c.table(0)), 8)
        self.assertEqual(len(c.table(1)), 8)
        c.pick(next(x['id'] for x in c.clubs if x['tier'] == 1))       # you may manage a League B club
        self.assertEqual({row['club'] for row in c.table()}, {x['id'] for x in c.clubs if x['tier'] == 1})
        with self.assertRaises(ValueError): C.Career.create(ROSTER, [], seed=3, tiers=5)        # v1.4: up to four

    def test_promotion_relegation_and_same_prizes(self):
        c = C.Career.create(ROSTER, [], seed=4, tiers=2)
        c.pick(c.clubs[0]['id'])
        play_season(c, lambda fx: 0 if fx['left'] < fx['right'] else 1)      # a fixed pecking order by id
        a, b = c.table(0), c.table(1)
        cash = {x['id']: x['cash'] for x in c.clubs}
        c.close_season()
        last = c.data['history'][-1]
        self.assertEqual(last['promoted'], [row['club'] for row in b[:2]])
        self.assertEqual(last['relegated'], [row['club'] for row in a[-2:]])
        for cid in last['promoted']: self.assertEqual(c.tier_of(cid), 0)
        for cid in last['relegated']: self.assertEqual(c.tier_of(cid), 1)
        self.assertEqual(Counter(x['tier'] for x in c.clubs), {0: 8, 1: 8})
        self.assertEqual(last['champion'], a[0]['club'])
        self.assertEqual([len(t) for t in last['tables']], [8, 8])
        # v1.4 (the user): prizes are 80% of the old scale in League A, 70% in League B.
        self.assertEqual(c.club(a[0]['club'])['cash']-cash[a[0]['club']],
                         C.league_prize(1, 8, 0)-renewal_paid(c, a[0]['club']))
        self.assertEqual(c.club(b[0]['club'])['cash']-cash[b[0]['club']],
                         C.league_prize(1, 8, 1)-renewal_paid(c, b[0]['club']))
        self.assertEqual((C.league_prize(1, 8, 0), C.league_prize(1, 8, 1)), (320_000, 280_000))
        while len(c.squad(c.control)) < C.SQUAD_MIN: c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
        c.start_season()
        for fx in c.fixtures: self.assertEqual(c.tier_of(fx['left']), fx['tier'])

    def test_season_money_does_not_depend_on_length(self):
        two = C.Career.create(ROSTER, [], seed=5, tiers=2)             # 14 matchdays
        one = C.Career.create(ROSTER, [], 16, seed=5)                   # 30 matchdays
        self.assertEqual((two.season_days, one.season_days), (14, 30))
        def season_income(c):
            club = c.clubs[0]['id']
            total = 0
            for fx in c.fixtures:
                if club in (fx['left'], fx['right']):
                    fx['result'] = result(None)
                    total += sum(c.match_income(fx, 0 if fx['left'] == club else 1).values())
            return total
        a, b = season_income(two), season_income(one)
        self.assertLess(abs(a-b)/b, .01)                                 # all draws: the same money a season
        ch = ROSTER[0]
        self.assertEqual(C.season_fee(ch), round(30*2000*1.06**(C.price_value(ch)-50)/1000)*1000)

    def test_four_leagues_promotion_prizes_cup_and_newcomers(self):
        # v1.4 (the user): four leagues of 8 (32 clubs), 2 up / 2 down between each pair, prizes 80/70/60/50%,
        # every club in the cup (a bracket of 32), and free agents arriving season by season.
        c = C.Career.create(ROSTER, [], seed=6, tiers=4)
        self.assertEqual((len(c.clubs), c.tiers, c.season_days), (32, 4, 14))
        self.assertEqual(Counter(club['tier'] for club in c.clubs), {0: 8, 1: 8, 2: 8, 3: 8})
        power = {t: [c.club_strength(x['id'], BY_ID) for x in c.clubs if x['tier'] == t] for t in range(4)}
        for t in range(3): self.assertGreaterEqual(min(power[t]), max(power[t+1]))     # strongest 8 in A, then B ...
        self.assertEqual(len(c.data['free_agents']), C.FA_START)
        self.assertEqual(len(c.data['free_agents'])+len(c.data['waiting'])+sum(len(c.squad(x['id'])) for x in c.clubs),
                         len(ROSTER))
        self.assertEqual((c.cup['size'], c.cup['rounds']), (32, 5))
        for day in sorted({fx['matchday'] for fx in c.fixtures if not c.is_cup(fx)}):
            self.assertEqual(Counter(c.fixtures[i]['tier'] for i in c.day_fixtures(day)), {0: 4, 1: 4, 2: 4, 3: 4})
        c.pick(c.clubs[0]['id'])
        play_season(c, lambda fx: 0 if fx['left'] < fx['right'] else 1)
        tables = [c.table(t) for t in range(4)]
        cash = {x['id']: x['cash'] for x in c.clubs}
        cup_money = {}                          # the cup was paid during the season; prizes only now
        waiting = list(c.data['waiting'])
        c.close_season()
        last = c.data['history'][-1]
        self.assertEqual([m['tier'] for m in last['moves']], [0, 1, 2])
        for t, m in enumerate(last['moves']):
            self.assertEqual(m['up'], [row['club'] for row in tables[t+1][:2]])
            self.assertEqual(m['down'], [row['club'] for row in tables[t][-2:]])
            for cid in m['up']: self.assertEqual(c.tier_of(cid), t)
            for cid in m['down']: self.assertEqual(c.tier_of(cid), t+1)
        self.assertEqual(Counter(x['tier'] for x in c.clubs), {0: 8, 1: 8, 2: 8, 3: 8})
        for t, share in enumerate((.8, .7, .6, .5)):
            self.assertEqual(last['tables'][t][0]['prize'], round(400_000*share/1000)*1000)
            self.assertEqual(last['tables'][t][-1]['prize'], round(40_000*share/1000)*1000)
            champ = tables[t][0]['club']
            self.assertEqual(c.club(champ)['cash']-cash[champ], last['tables'][t][0]['prize']-renewal_paid(c, champ))
        new = c.data['newcomers']
        self.assertEqual((new['season'], len(new['players'])), (1, C.FA_TRICKLE))    # nobody retires in season 1
        self.assertTrue(set(new['players']) <= set(waiting) and set(new['players']) <= set(c.data['free_agents']))
        self.assertFalse(set(new['players']) & set(c.data['waiting']))
        self.assertEqual(len(c.data['waiting']), len(waiting)-C.FA_TRICKLE)
        self.assertEqual(len(AW_champions(c)), 4)

    def test_arrivals_cover_retirements_and_run_dry(self):
        c = C.Career.create(ROSTER, [], seed=8, tiers=1, clubs=8)
        n = len(c.data['waiting'])
        self.assertEqual(len(c.arrivals(1, 3)), C.FA_TRICKLE+3)           # one more for each retirement
        c.data['waiting'] = c.data['waiting'][:5]
        self.assertEqual(len(c.arrivals(2, 0)), 5)                         # the waiting list runs dry
        self.assertEqual((c.data['waiting'], n > C.FA_TRICKLE+3), ([], True))
        empty = C.Career.create(ROSTER, [], seed=8, tiers=4, start='empty')
        self.assertEqual(len(empty.data['free_agents']), 32*(C.STARTERS+C.BENCH)+C.FA_START)

    def test_setup_and_hub_screens(self):
        from menu import MainMenu
        from paint import Painter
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
            click(cs.tier_buttons[2])                                    # v1.4: four leagues by default
            click(cs.create_button)
            c = cs.c
            self.assertEqual((c.tiers, len(c.clubs)), (2, 16))
            order = cs.pick_order()
            self.assertEqual([x['tier'] for x in order], [0]*8+[1]*8)
            draw()
            click(cs.club_cards()[8])                                      # the first League B club
            click(cs.manage_button)
            self.assertEqual(c.tier_of(c.control), 1)
            draw()
            self.assertEqual({r['club'] for r in cs.table_rows_shown()}, {x['id'] for x in c.clubs if x['tier'] == 1})
            click(cs.tier_view_buttons()[0])
            self.assertEqual({r['club'] for r in cs.table_rows_shown()}, {x['id'] for x in c.clubs if x['tier'] == 0})
            draw()
            play_season(c)
            draw()
            click(cs.next_button)                                        # close the season
            if cs.confirm: click(cs.confirm_ok)                          # v0.69: the ending-contracts box
            self.assertEqual(c.phase, 'preseason')
            draw()
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
