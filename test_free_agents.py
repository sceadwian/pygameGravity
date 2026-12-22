"""v1.7.0: the market cap when a season starts and the computer clubs' one renewal a season. Temporary data only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import json
import random
import unittest
import pygame as pg
import career as C
import retirement as RT
import season_news as NEWS
from characters import load_roster
from test_career_tiers import play_season
from test_retirement import fake_seasons
from test_season_news import four_leagues, screen

pg.init()

ROSTER = load_roster()


def play(c, seed=1):
    rng = random.Random(seed)
    play_season(c, lambda fx: rng.randrange(2))


def refill(c):
    while len(c.squad(c.control)) < C.SQUAD_MIN:
        c.sign(c.control, min(c.data['free_agents'], key=lambda x: (C.season_fee(c.people[x]), x)), 1, forced=True)


def everyone(c):
    """Every id in the career, wherever it is: contracts, market, waiting, retired."""
    return sorted(list(c.contracts)+c.data['free_agents']+c.data['waiting']+list(c.retired))


class RenewalTests(unittest.TestCase):
    def test_each_computer_club_keeps_only_its_best_expiring_player(self):
        c = four_leagues(seed=3)
        play(c)
        for club in c.clubs: club['cash'] = 5_000_000
        season = c.data['season']
        ending = {club['id']: c.expiring(club['id']) for club in c.clubs}
        squads = {club['id']: c.squad(club['id']) for club in c.clubs}
        fees = {x: k['fee'] for x, k in c.contracts.items()}
        self.assertTrue(any(len(v) > 1 for v in ending.values()))
        c.close_season()
        renewed = dict((club, x) for x, club in c.data['history'][-1]['renewed'])
        for cid, ends in ending.items():
            stayed = [x for x in ends if x in c.squad(cid)]
            if cid == c.control:                                         # yours are your own choice
                self.assertEqual(stayed, [])
                continue
            self.assertEqual(len(stayed), 1 if ends else 0)               # one stays, the rest go
            if not ends: continue
            best = max(C.strength(c.people[x]) for x in ends)
            self.assertEqual(C.strength(c.people[stayed[0]]), best)       # and it is the better one
            self.assertEqual(renewed[cid], stayed[0])
            for x in ends: self.assertEqual(x in c.data['free_agents'], x != stayed[0])
            k = c.contracts[stayed[0]]
            fee = max(fees[stayed[0]], C.season_fee(c.people[stayed[0]], 1))     # your own terms
            self.assertEqual((k['until'], k['fee'], k['renewed']), (season+1, fee, season))
            entry = c.data['contract_log'][stayed[0]][-1]
            self.assertTrue(entry['renewal'])
            self.assertEqual((entry['club'], entry['start'], entry['until']), (cid, season+1, season+1))
            self.assertEqual([x for x in c.squad(cid) if x not in squads[cid]], [])
        self.assertNotIn(c.control, renewed)
        self.assertFalse([e for e in c.data['ledger'] if e['kind'] == 'renewal'])     # not in your books

    def test_a_club_pays_and_one_that_cannot_takes_the_next_best_or_nobody(self):
        c = four_leagues(seed=3)
        season = c.data['season']
        rank = lambda cid: sorted(c.expiring(cid), key=lambda x: (-C.strength(c.people[x]), x))
        club = next(x for x in c.clubs if x['id'] != c.control and len(rank(x['id'])) > 1 and
                    sum(c.renew_terms(rank(x['id'])[0])) > min(sum(c.renew_terms(y)) for y in rank(x['id'])))
        cid = club['id']                                                  # its best costs more than another one
        others = [x for x in c.clubs if x['id'] not in (cid, c.control)]
        for x in others: x['cash'] = -10**9
        ends = rank(cid)
        due = sum(k['fee'] for k in c.contracts.values() if k['club'] == cid and k['until'] > season)
        cost = {x: sum(c.renew_terms(x)) for x in ends}
        cheap = next(x for x in ends[1:] if cost[x] < cost[ends[0]])
        club['cash'] = due+cost[cheap]+RT.RENEW_KEEP                       # enough for that one only
        before, first = club['cash'], next(x for x in ends if cost[x] <= cost[cheap])
        now = c.renew_terms(first)[1]
        self.assertEqual(c.club_renewals(), [first])
        self.assertEqual(club['cash'], before-now)
        self.assertGreaterEqual(club['cash']-due-c.contracts[first]['fee'], RT.RENEW_KEEP)
        d = four_leagues(seed=3)
        for x in d.clubs: x['cash'] = 0
        self.assertEqual(d.club_renewals(), [])                            # no money, nobody stays

    def test_a_player_in_the_final_season_is_not_renewed(self):
        c = four_leagues(seed=3)
        for x in c.clubs: x['cash'] = 10**8
        club = next(x['id'] for x in c.clubs if x['id'] != c.control and len(c.expiring(x['id'])) > 1)
        order = sorted(c.expiring(club), key=lambda x: (-C.strength(c.people[x]), x))
        fake_seasons(c, order[0], range(-(c.length_of(order[0])-1), 0))
        self.assertTrue(c.final_season(order[0]))
        done = c.club_renewals()
        self.assertNotIn(order[0], done)
        self.assertIn(order[1], done)


class CapTests(unittest.TestCase):
    def test_longest_without_a_club_leave_first_then_the_weakest(self):
        c = four_leagues(seed=4)
        c.data['free_agents'] = sorted(c.data['free_agents']+c.data['waiting'][:20])
        c.data['waiting'] = c.data['waiting'][20:]
        agents = list(c.data['free_agents'])
        power = lambda x: (C.strength(c.people[x]), x)
        old = sorted(agents, key=power)[-6:]                               # the strongest six have waited longest
        c.data['idle'] = {x: 2 for x in old}
        left = c.trim_market()
        self.assertEqual((len(c.data['free_agents']), len(left)), (C.FA_CAP, 20))
        rest = sorted((x for x in agents if x not in old), key=power)[:14]
        self.assertEqual(sorted(left), sorted(old+rest))
        self.assertTrue(set(left) <= set(c.data['waiting']))                # they may come back
        self.assertEqual(c.data['waiting'], sorted(c.data['waiting']))
        self.assertEqual(c.data['idle'], {x: 1 for x in c.data['free_agents']})
        self.assertEqual(c.trim_market(), [])                               # at the cap: nobody leaves
        self.assertEqual(set(c.data['idle'].values()), {2})
        x = c.data['free_agents'][0]
        c.club(c.clubs[0]['id'])['cash'] = 10**8
        c.sign(c.clubs[0]['id'], x, 1, forced=True)
        self.assertNotIn(x, c.data['idle'])                                 # a club resets the count

    def test_seasons_keep_the_market_steady_and_lose_nobody(self):
        c = four_leagues(seed=7)
        for season in range(1, 5):
            play(c, season)
            c.close_season()
            h = c.data['history'][-1]
            self.assertEqual(h.get('leavers'), None if season == 1 else left)      # season 1 starts with the draft
            self.assertEqual(everyone(c), sorted(x.character_id for x in ROSTER))
            self.assertGreater(len(c.data['free_agents']), C.FA_CAP)        # you pick from all of them first
            refill(c)
            waiting = set(c.data['waiting'])
            done = c.start_season()
            left = done['left']
            self.assertEqual(len(c.data['free_agents']), C.FA_CAP)
            self.assertTrue(left)
            self.assertEqual(set(c.data['waiting'])-waiting, set(left))
            self.assertEqual(everyone(c), sorted(x.character_id for x in ROSTER))
            self.assertEqual(c.data['leavers'], dict(season=season+1, players=left))
            self.assertTrue(all(C.SQUAD_MIN <= len(c.squad(x['id'])) <= C.SQUAD_MAX for x in c.clubs))

    def test_an_older_save_is_cut_back_at_its_next_season_start(self):
        c = four_leagues(seed=5)
        play(c)
        c.close_season()
        c.data['free_agents'] = sorted(c.data['free_agents']+c.data['waiting'][:150])     # as before v1.7
        c.data['waiting'] = c.data['waiting'][150:]
        for key in ('idle', 'leavers'): c.data.pop(key, None)
        del c.data['history'][-1]['renewed']
        c.data = json.loads(json.dumps(c.data))                             # as read from a file
        n = NEWS.news(c, 1)
        self.assertEqual((n['renewed'], n['left']), (None, None))
        refill(c)
        c.start_season()
        self.assertEqual(len(c.data['free_agents']), C.FA_CAP)
        self.assertEqual(everyone(c), sorted(x.character_id for x in ROSTER))


class ScreenTests(unittest.TestCase):
    def test_news_panels_hub_and_profiles(self):
        c = four_leagues(seed=6)
        play(c)
        scr, click, painter = screen(c)
        c = scr.c                                                            # as read back from the file
        scr.close_now()
        scr.end_ceremony()
        n = NEWS.news(c, 1)
        self.assertEqual((n['retired'], n['left']), ([], None))
        powers = [g['strength'] for g in n['renewed'] if g['club'] != c.control]
        self.assertEqual(powers, sorted(powers, reverse=True))
        scr.draw(painter)
        self.assertIn(n['renewed'][0]['player'], [cid for _, cid in scr.news_cells])     # nobody retired: renewals show
        click(scr.renewed_tab)
        scr.draw(painter)
        self.assertNotIn(n['renewed'][0]['player'], [cid for _, cid in scr.news_cells])
        click(scr.left_tab)                                                  # not recorded: season 1 began with the draft
        scr.draw(painter)
        self.assertTrue(scr.news_left)
        click(scr.news_done)
        self.assertEqual(scr.page, 'hub')
        refill(c)
        scr.draw(painter)
        click(scr.next_button)
        self.assertIn(f'{len(c.data["leavers"]["players"])} free agents left the market.', scr.message)
        scr.draw(painter)
        gone = c.data['leavers']['players'][0]
        scr.open_profile(gone)
        scr.draw(painter)
        self.assertEqual(c.can_sign(c.control, c.people[gone]), 'Not a free agent.')
        play(c, 2)
        scr.close_now()
        scr.end_ceremony()
        n = NEWS.news(c, 2)
        self.assertEqual(len(n['left']), len(c.data['history'][-1]['leavers']))
        click(scr.left_tab)
        scr.draw(painter)
        self.assertIn(n['left'][0], [cid for _, cid in scr.news_cells])
        scr.open_news(2, 'hub')                                              # a fresh visit starts on the new arrivals
        self.assertFalse(scr.news_left)


if __name__ == '__main__':
    unittest.main()
