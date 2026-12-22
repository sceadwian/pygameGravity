"""Career C2 (v0.52): prices, contracts, match income and the charisma bonus, closing a season, the pre-season
(the player picks first), computer signings, league fill-ins, and the market screen. Temporary folders only."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster, master_only
import career as C
from test_career_tiers import renewal_paid
from teams import TeamStore

ROSTER = load_roster()
PEOPLE = {c.character_id: c for c in ROSTER}


def result(winner, played=None):
    return dict(winner=winner, survivors=[2, 1], kills=[1, 1], damage=[900.0, 800.0], time=60.0, map_name='x',
                played=played or [[], []])


def play_season(c, winner=0):
    while True:
        for i in c.day_fixtures():
            if c.fixtures[i]['result'] is None: c.record(i, result(winner))
        if c.matchday >= c.matchdays-1: return
        c.next_matchday()


class MoneyTests(unittest.TestCase):
    def test_price_comes_from_the_users_eight_attributes(self):
        self.assertEqual(len(C.PRICE_ATTRIBUTES), 8)
        ch = next(c for c in ROSTER if c.name == 'Number Six')
        value = sum(ch.attributes[a] for a in C.PRICE_ATTRIBUTES)/8
        self.assertAlmostEqual(C.price_value(ch), round(value, 1))
        self.assertEqual(C.season_fee(ch), round(30*2000*1.06**(C.price_value(ch)-50)/1000)*1000)
        fees = [C.season_fee(ch, n) for n in C.CONTRACT_SEASONS]
        self.assertEqual(fees, sorted(fees, reverse=True))                # longer deals: lower yearly fee
        self.assertAlmostEqual(fees[3]/fees[0], .7, places=2)
        self.assertEqual(max((x for x in ROSTER if not x.character_id.startswith('GAX') or int(x.character_id[3:]) <= 459), key=C.price_value).name, 'Number Six')
        self.assertEqual(max(ROSTER, key=C.price_value).name, 'Malgrath')        # v1.3.1: the book characters' top
        self.assertEqual(C.prorated(300_000, 30, 15), 150_000)
        self.assertEqual(C.prize(1, 16), 400_000)
        self.assertEqual(C.prize(16, 16), 40_000)

    def test_second_best_class(self):
        from career_ui import top_classes
        from fighter_classes import CLASSES, best_fit, fit
        for ch in ROSTER[:40]:
            order = top_classes(ch)
            self.assertEqual(sorted(order), sorted(CLASSES))
            self.assertEqual(order[0], best_fit(ch))
            self.assertGreaterEqual(fit(ch, order[0]), fit(ch, order[1]))
            self.assertTrue(all(fit(ch, order[1]) >= fit(ch, c) for c in order[2:]))

    def test_new_league_contracts_and_cash(self):
        c = C.Career.create(ROSTER, [], 12, seed=3)
        squads = [cid for club in c.clubs for cid in club['members']+club['bench']]
        self.assertEqual(sorted(c.contracts), sorted(squads))
        self.assertTrue(set(c.data['free_agents']).isdisjoint(c.contracts))
        self.assertEqual({k['until'] for k in c.contracts.values()}, set(C.CONTRACT_SEASONS))
        self.assertTrue(all(k['paid'] == 1 for k in c.contracts.values()))          # season 1 covered
        self.assertTrue(all(club['cash'] == C.START_CASH for club in c.clubs))
        k = c.contracts[squads[0]]
        self.assertEqual(k['fee'], C.season_fee(PEOPLE[squads[0]], k['seasons']))

    def test_match_income_and_charisma_bonus(self):
        c = C.Career.create(ROSTER, [], 8, seed=4)
        c.pick(c.clubs[0]['id'])
        i = next(i for i in c.day_fixtures() if c.control in (c.fixtures[i]['left'], c.fixtures[i]['right']))
        fx = c.fixtures[i]
        left, right = c.club(fx['left']), c.club(fx['right'])
        played = [left['members'], right['members']]
        top = max(PEOPLE[x].attributes['charisma'] for x in played[0])
        cash = left['cash'], right['cash']
        c.record(i, result(0, played))
        bonus = C.CHARISMA_RATE*max(0, top-C.CHARISMA_FLOOR)
        self.assertEqual(C.MATCH_REVENUE, .7)                            # v1.5.1 (the user): 30% less match revenue
        scale = .7*30/c.season_days                                      # an 8-club league: 14 matchdays
        self.assertEqual(left['cash']-cash[0], sum(int(round(v*scale/100))*100 for v in (C.LEAGUE_SHARE, C.TICKETS, C.WIN_BONUS, bonus)))
        self.assertEqual(fx['income'][0]['charisma'], int(round(bonus*scale/100))*100)
        self.assertNotIn('win', fx['income'][1])
        self.assertEqual(c.data['ledger'][-1]['kind'], 'match')
        self.assertEqual(C.charisma_bonus(['nobody'], PEOPLE), 0)
        j = next(j for j in c.day_fixtures() if j != i)
        c.record(j, result(None))
        self.assertEqual(c.fixtures[j]['income'][0]['draw'], int(round(C.DRAW_BONUS*scale/100))*100)

    def test_played_list_in_a_real_result(self):
        from simulation import World
        c = C.Career.create(ROSTER, [], 8, seed=4)
        fx = c.fixtures[0]
        world = World(2, map_index=0, teams=[c.preset(fx['left']), c.preset(fx['right'])])
        while not world.round_over: world.step()
        r = C.result_of(world)
        self.assertEqual([sorted(p) for p in r['played']],
                         [sorted(c.club(fx['left'])['members']), sorted(c.club(fx['right'])['members'])])

    def test_close_preseason_first_pick_and_start(self):
        c = C.Career.create(ROSTER, [], 8, seed=6)
        mine = c.clubs[0]['id']
        c.pick(mine)
        with self.assertRaises(ValueError): c.close_season()
        play_season(c)
        before = {club['id']: club['cash'] for club in c.clubs}
        ending = [cid for cid, k in c.contracts.items() if k['until'] == 1]
        my_ending = [cid for cid in ending if c.contracts[cid]['club'] == mine]
        ended = c.close_season()
        self.assertEqual(sorted(ended), sorted(my_ending))
        self.assertEqual((c.phase, c.data['season']), ('preseason', 2))
        renewed = dict(c.data['history'][0]['renewed'])                    # v1.7: one for each computer club
        self.assertTrue(renewed and set(renewed) <= set(ending)-set(my_ending))
        self.assertEqual(len(set(renewed.values())), len(renewed))
        for cid in ending:
            self.assertEqual(cid in c.data['free_agents'], cid not in renewed)
            self.assertEqual(cid in c.contracts, cid in renewed)
        for club in c.clubs:
            self.assertEqual(len(club['members']), min(5, len(club['members']+club['bench'])))   # starters first
        champion = c.data['history'][0]['champion']
        self.assertEqual(c.club(champion)['cash']-before[champion],
                         C.league_prize(1, 8)-renewal_paid(c, champion))     # v1.4: 80% of prize()
        # First pick: the best free agent is still there; nobody else signs before the start.
        sizes = {club['id']: len(c.squad(club['id'])) for club in c.clubs}
        best = max((PEOPLE[x] for x in c.data['free_agents']), key=C.strength)
        while len(c.squad(mine)) >= C.SQUAD_MAX: c._leave(c.club(mine), c.squad(mine)[-1])
        c.club(mine)['cash'] = 10_000_000
        cost = c.sign(mine, best.character_id, 3)
        k = c.contracts[best.character_id]
        self.assertEqual((k['club'], k['until'], k['paid'], k['fee']), (mine, 4, 2, C.season_fee(best, 3)))
        self.assertEqual(cost, k['fee'])                                   # pre-season: the full fee
        self.assertIn(best.character_id, c.squad(mine))
        self.assertEqual({cid: len(c.squad(cid)) for cid in sizes if cid != mine}, {cid: n for cid, n in sizes.items() if cid != mine})
        while len(c.squad(mine)) < C.SQUAD_MIN: c.sign(mine, c.cheapest_affordable(mine).character_id, 1)   # v1.2: 8
        unpaid = {club['id']: c.committed(club['id']) for club in c.clubs}
        cash = {club['id']: club['cash'] for club in c.clubs}
        done = c.start_season()
        self.assertEqual(c.phase, 'season')
        self.assertTrue(c.fixtures)
        self.assertTrue(all(k['paid'] == 2 for k in c.contracts.values()))
        self.assertEqual(c.club(mine)['cash'], cash[mine]-unpaid[mine])      # you pay your fees, nothing else
        for club in c.clubs:
            self.assertGreaterEqual(len(c.squad(club['id'])), C.SQUAD_MIN)
            self.assertLessEqual(len(c.squad(club['id'])), C.SQUAD_MAX)
        self.assertGreater(sum(done['signed'].values()), 0)
        with self.assertRaises(ValueError): c.start_season()

    def test_start_waits_for_you_unless_you_cannot_pay(self):
        c = C.Career.create(ROSTER, [], 8, seed=7)
        mine = c.clubs[0]['id']
        c.pick(mine)
        play_season(c)
        c.close_season()
        club = c.club(mine)
        while len(c.squad(mine)) > 4: c._leave(club, c.squad(mine)[-1])
        with self.assertRaises(ValueError): c.start_season()                # you can still afford someone
        club['cash'] = -50_000                                              # in debt: the league fills in
        self.assertIsNotNone(c.can_sign(mine, PEOPLE[c.data['free_agents'][0]]))
        c.start_season()
        self.assertEqual(len(c.squad(mine)), C.SQUAD_MIN)
        self.assertLess(club['cash'], -50_000)
        self.assertTrue(any('fill-in' in e['note'] for e in c.data['ledger']))

    def test_mid_season_signing_pays_the_rest_of_the_season(self):
        c = C.Career.create(master_only(ROSTER), [], 16, seed=8)           # master roster: benches of 2, room for one
        mine = c.clubs[0]['id']
        c.pick(mine)
        self.assertEqual(len(c.squad(mine)), 7)
        for _ in range(10):
            for i in c.day_fixtures(): c.record(i, result(1))
            c.next_matchday()
        ch = PEOPLE[c.data['free_agents'][0]]
        fee = C.season_fee(ch, 2)
        cash = c.club(mine)['cash']
        paid = c.sign(mine, ch.character_id, 2)
        self.assertEqual(paid, C.prorated(fee, c.season_days, 10))
        self.assertEqual(c.club(mine)['cash'], cash-paid)
        self.assertEqual(c.contracts[ch.character_id]['until'], 2)
        while len(c.squad(mine)) < C.SQUAD_MAX: c.sign(mine, c.data['free_agents'][0], 1)    # v1.2: room for 10
        other = PEOPLE[c.data['free_agents'][0]]
        self.assertEqual(c.can_sign(mine, other), f'The squad is full ({C.SQUAD_MAX}).')
        self.assertEqual(c.can_sign(mine, ch), 'Not a free agent.')
        with self.assertRaises(ValueError): c.sign(mine, other.character_id, 1)

    def test_save_load_and_old_files(self):
        with tempfile.TemporaryDirectory() as folder:
            c = C.Career.create(ROSTER, [], 8, seed=9)
            path = Path(folder, 'career_x.json')
            c.save(path)
            again = C.Career.load(path, ROSTER)
            self.assertEqual(again.contracts, json.loads(json.dumps(c.contracts)))
            self.assertEqual(again.people[ROSTER[0].character_id], ROSTER[0])
            data = json.loads(path.read_text(encoding='utf-8'))
            data['schema'] = 1
            path.write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(ValueError): C.Career.load(path)

    def test_market_screen(self):
        from menu import MainMenu
        pg.init()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            TeamStore(folder/'team_presets.json', ROSTER)
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'team_presets.json')
            cs = menu.career
            self.addCleanup(cs.runner.stop)
            cs.runner.add = lambda *a, **k: None                     # no background matches here
            menu.page = 'career'
            click = lambda rect: menu.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
            click(cs.count_buttons[8])
            click(cs.create_button)
            click(cs.club_cards()[0])
            click(cs.manage_button)
            c = cs.c
            mine = c.control
            play_season(c)
            click(cs.next_button)                                      # close the season
            if cs.confirm: click(cs.confirm_ok)                        # v0.69: the ending-contracts box
            self.assertEqual(c.phase, 'preseason')
            self.assertEqual(cs.page, 'awards')                        # v0.67: the ceremony comes first
            click(cs.award_skip)
            click(cs.news_done)                                        # v1.5: past the season news
            while len(c.squad(mine)) > C.SQUAD_MIN-1: c._leave(c.club(mine), c.squad(mine)[-1])
            while len(c.squad(mine)) < C.SQUAD_MIN-1: c.sign(mine, c.cheapest_affordable(mine).character_id, 1)
            click(cs.next_button)                                      # refused: sign one more first
            self.assertEqual(c.phase, 'preseason')
            self.assertIn('sign 1 more', cs.message)
            click(cs.market_button)
            self.assertEqual(cs.page, 'market')
            click(cs.sort_buttons['charisma'])
            first = cs.market_list()[0]
            self.assertEqual(first.attributes['charisma'], max(PEOPLE[x].attributes['charisma'] for x in c.data['free_agents']))
            cheap = min(cs.market_list(), key=lambda ch: C.season_fee(ch))
            cs.market_sort = 'name'
            index = cs.market_list().index(cheap)
            cs.market_page = index//14
            click(cs.market_rows[index % 14])
            self.assertEqual(cs.market_pick, cheap.character_id)
            click(cs.length_buttons[4])
            click(cs.sign_button)
            self.assertEqual(c.contracts[cheap.character_id]['until'], c.data['season']+3)
            self.assertIn('Signed', cs.message)
            canvas = __import__('paint').Painter.for_window(pg.display.set_mode((1440, 860)))
            cs.draw(canvas)                                            # the market draws
            menu.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)
            self.assertEqual(cs.page, 'hub')
            cs.draw(canvas)
            click(cs.next_button)                                      # start the season
            self.assertEqual(c.phase, 'season')
            self.assertEqual(C.Career.load(c.path, ROSTER).phase, 'season')
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
