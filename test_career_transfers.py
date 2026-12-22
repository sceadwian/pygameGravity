"""Career C3 (v0.56): transfers between clubs, the transfer list, offers, release, form by class, and a 6-season
headless check that computer clubs make no senseless deals. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from collections import Counter
import json
from pathlib import Path
import random
import tempfile
import unittest
import pygame as pg
from characters import load_roster
import career as C
from teams import TeamStore

ROSTER = load_roster()
BY = {c.character_id: c for c in ROSTER}


def lines(c, club_id, rng):
    """Made-up stats lines for a club's starters: damage by class, healing for Healers, blocking for Tanks."""
    out = []
    club = c.club(club_id)
    for cid, cls in zip(club['members'], club['classes']):
        s = C.strength(BY[cid])
        out.append(dict(id=cid, kills=rng.randint(0, 2), deaths=rng.randint(0, 1), taken=100, shots=20, hits=8,
                        damage={'Healer': .25, 'Tank': .5}.get(cls, 1)*s*rng.uniform(4, 12),
                        healing=s*rng.uniform(4, 10) if cls == 'Healer' else 0,
                        blocked=s*rng.uniform(3, 8) if cls == 'Tank' else 0,
                        saves=rng.randint(0, 1) if cls == 'Healer' else 0, seconds=rng.uniform(40, 90),
                        rounds=1, survived=1, classes={cls: 1}))
    return out


def result(c, fx, rng):
    a = sum(C.strength(BY[x]) for x in c.club(fx['left'])['members'])
    b = sum(C.strength(BY[x]) for x in c.club(fx['right'])['members'])
    w = 0 if rng.random() < .5+(a-b)/60 else 1
    return dict(winner=w, survivors=[2, 1] if w == 0 else [1, 2], kills=[1, 1], damage=[900.0, 800.0], time=60.0,
                map_name='x', played=[c.club(fx['left'])['members'], c.club(fx['right'])['members']],
                stats=[lines(c, fx['left'], rng), lines(c, fx['right'], rng)])


def play_day(c, rng):
    for i in c.day_fixtures():
        if c.fixtures[i]['result'] is None: c.record(i, result(c, c.fixtures[i], rng))


def career(seed=5, tiers=1):
    c = C.Career.create(ROSTER, [], 8, seed=seed, tiers=tiers)
    c.pick(c.clubs[0]['id'])
    return c


def other(c, k=1):
    return c.clubs[k]['id']


class PriceTests(unittest.TestCase):
    def test_standard_fee_and_asking_prices(self):
        c = career()
        theirs = c.squad(other(c))
        for cid in theirs:
            k = c.contracts[cid]
            owed = (k['until']-k['paid'])*k['fee']+k['fee']          # matchday 0: the whole season still to come
            self.assertEqual(c.standard_fee(cid), max(k['fee'], C.round_k(owed)))
            star = c.top_two(cid)
            self.assertEqual(c.asking_price(cid), C.round_k(c.standard_fee(cid)*(1.5 if star else 1)))
            self.assertGreaterEqual(c.asking_price(cid), c.standard_fee(cid))     # unlisted: never below 100%
        self.assertEqual(sum(c.top_two(x) for x in theirs), 2)
        c._cpu_list(theirs[0], other(c), .9, 'money')
        self.assertEqual(c.asking_price(theirs[0]), C.round_k(c.standard_fee(theirs[0])*.9))
        play_day(c, random.Random(1))
        c.next_matchday()
        k = c.contracts[theirs[1]]
        later = (k['until']-k['paid'])*k['fee']+k['fee']*(c.season_days-1)/c.season_days
        self.assertEqual(c.standard_fee(theirs[1]), max(k['fee'], C.round_k(later)))

    def test_buy_release_and_rules(self):
        c = career()
        mine = c.squad(c.control)
        self.assertEqual(c.can_buy(c.squad(other(c))[0]), f'Your squad is full ({C.SQUAD_MAX}): sell or release someone first.')
        cost = c.release_cost(mine[-1])
        cash = c.club(c.control)['cash']
        self.assertEqual(c.release(mine[-1]), cost)
        self.assertEqual(c.club(c.control)['cash'], cash-cost)
        self.assertIn(mine[-1], c.data['free_agents'])
        self.assertNotIn(mine[-1], c.contracts)
        k0 = c.contracts[mine[0]]
        self.assertEqual(c.release_cost(mine[0]), (k0['until']-k0['paid'])*k0['fee'])
        seller = other(c)
        target = c.squad(seller)[-1]
        c.club(c.control)['cash'] = 3*10**6
        price = c.asking_price(target)
        fee, now = c.signing_cost(BY[target], 2)
        cash, theirs = c.club(c.control)['cash'], c.club(seller)['cash']
        self.assertEqual(c.buy(target, 2), price+now)
        self.assertEqual(c.club(c.control)['cash'], cash-price-now)
        self.assertEqual(c.club(seller)['cash'], theirs+price)
        self.assertEqual(c.club_of(target), c.control)
        self.assertEqual((c.contracts[target]['fee'], c.contracts[target]['seasons']), (fee, 2))
        self.assertTrue(c.has_moved(target))
        self.assertEqual(c.transfers[-1]['kind'], 'direct')
        self.assertEqual(c.can_list(target, 100), 'Joined this season: list them next season.')
        self.assertEqual(len(c.squad(seller)), C.SQUAD_MAX-1)
        # Nobody may leave a club under SQUAD_MIN.
        poor = other(c, 2)
        club = c.club(poor)
        while len(c.squad(poor)) > C.SQUAD_MIN: c._release(poor, club['bench'][-1])
        c.release(c.squad(c.control)[-1])
        self.assertIn(f'fewer than {C.SQUAD_MIN}', c.can_buy(c.squad(poor)[0]))
        # Your own release never takes you under SQUAD_MIN during the season.
        while len(c.squad(c.control)) > C.SQUAD_MIN: c.release(c.squad(c.control)[-1])
        self.assertEqual(c.can_release(c.squad(c.control)[0]), f'Your squad would have fewer than {C.SQUAD_MIN} players.')


class OfferTests(unittest.TestCase):
    def test_offers_come_together_and_accepting(self):
        for seed in range(1, 40):           # v0.66.2: the first league whose clubs bid (rosters grow; a fixed seed broke)
            c = career(seed)
            rng = random.Random(2)
            cid = max(c.squad(c.control), key=lambda x: C.strength(BY[x]))
            ask = c.list_player(cid, 80)
            self.assertEqual(ask, C.round_k(c.standard_fee(cid)*.8))
            self.assertEqual(c.offers.get(cid), None)                     # during the season: at the next matchday
            play_day(c, rng)
            done = c.next_matchday()
            offers = c.offers.get(cid, [])
            if offers: break
        class Fixed:                        # v0.66.2: a bid draws its contract length; try each length
            def __init__(self, n): self.n = n
            def choice(self, seq): return self.n
        able = {n: {club['id'] for club in c.clubs if c.bid(club['id'], cid, c.listed[cid]['ask'], Fixed(n))}
                for n in C.CONTRACT_SEASONS}
        buyers = {o['buyer'] for o in offers}
        self.assertLessEqual(set.intersection(*able.values()), buyers)      # every club able at any length bids
        self.assertLessEqual(buyers, set.union(*able.values()))             # and only clubs able at some length
        self.assertTrue(offers)
        self.assertEqual(done['offers'], len(offers))
        for o in offers:
            self.assertLessEqual(o['price'], ask)
            self.assertGreaterEqual(o['price'], C.LOWBALL*ask-1000)
            self.assertLessEqual(o['price'], c.worth(o['buyer'], cid))
        best = offers[0]
        cash = c.club(c.control)['cash']
        self.assertEqual(c.accept_offer(cid, best['buyer']), best['price'])
        self.assertEqual(c.club(c.control)['cash'], cash+best['price'])
        self.assertEqual(c.club_of(cid), best['buyer'])
        self.assertNotIn(cid, c.listed)
        self.assertNotIn(cid, c.offers)
        self.assertIn(cid, c.club(best['buyer'])['members'])               # a computer club starts its signing
        self.assertLessEqual(len(c.squad(best['buyer'])), C.SQUAD_MAX)
        self.assertEqual(c.can_accept(cid, best['buyer']), 'That offer has lapsed.')

    def test_preseason_listing_answers_at_once_and_lists_clear(self):
        c = career(7)
        rng = random.Random(3)
        while True:
            play_day(c, rng)
            if c.matchday >= c.matchdays-1: break
            c.next_matchday()
        c.close_season()
        self.assertTrue(all(l['reason'] == 'money' for l in c.listed.values()))
        cid = max(c.squad(c.control), key=lambda x: C.strength(BY[x]))
        c.list_player(cid, 100)
        self.assertIn(cid, c.offers)                                        # answered at once in the pre-season
        c.unlist(cid)
        self.assertNotIn(cid, c.listed)
        self.assertNotIn(cid, c.offers)

    def test_computer_clubs_list_for_money_and_form(self):
        c = career(8)
        rich = other(c)
        c.club(rich)['cash'] = C.CPU_RESERVE-1
        listed = c.cpu_listings()
        pick = max(c.squad(rich), key=lambda x: (c.contracts[x]['fee'], x))
        self.assertIn(pick, listed)
        self.assertEqual((c.listed[pick]['reason'], c.listed[pick]['ask']), ('money', C.round_k(c.standard_fee(pick)*.9)))
        self.assertEqual(c.cpu_listings(), [])            # 10 - 1 listed = 9 left: never fewer than 9 after selling
        self.assertNotIn(c.control, {l['club'] for l in c.listed.values()})
        # Form: after 4+ matches a club in the bottom 3 lists its starter in the worst form.
        rng = random.Random(4)
        c.club(rich)['cash'] = 10**6
        c.data['listed'] = {}
        for _ in range(4):
            play_day(c, rng)
            c.next_matchday()
        form = c.form()
        for cid, l in c.listed.items():
            if l['reason'] != 'form': continue
            club = c.club(l['club'])
            starters = [x for x in club['members'] if x in form and not c.has_moved(x)]
            self.assertEqual(form[cid]['pct'], min(form[x]['pct'] for x in starters+[cid]))
        self.assertTrue(any(l['reason'] == 'form' for l in c.listed.values()) or
                        any(t['kind'] == 'listed' for t in c.transfers))
        # No new listings in the second half of the season.
        while 2*c.matchday < c.season_days:
            play_day(c, rng)
            c.next_matchday()
        before = dict(c.listed)
        self.assertEqual(c.cpu_listings(), [])
        self.assertEqual(set(c.listed) - set(before), set())


class FormTests(unittest.TestCase):
    def test_form_compares_within_a_class(self):
        c = career()
        line = lambda cid, cls, dmg, heal=0., blk=0.: dict(id=cid, kills=0, deaths=0, damage=dmg, taken=0, healing=heal,
                                                            blocked=blk, shots=0, hits=0, saves=0, seconds=60.0,
                                                            rounds=1, survived=1, classes={cls: 1})
        ids = [r.character_id for r in ROSTER[:9]]
        for _ in range(3):
            c.add_stats(line(ids[0], 'Healer', 50, heal=400), c.control, 'won')     # a good healer, little damage
            c.add_stats(line(ids[1], 'Healer', 80, heal=100), c.control, 'won')
            c.add_stats(line(ids[2], 'Healer', 60, heal=200), c.control, 'won')
            for k, cid in enumerate(ids[3:8]):
                c.add_stats(line(cid, 'Assault', 300+50*k), c.control, 'won')
            c.add_stats(line(ids[8], 'Tank', 100, blk=500), c.control, 'won')
        c.add_stats(line(ROSTER[20].character_id, 'Assault', 999), c.control, 'won')   # 1 match: not ranked
        form = c.form()
        self.assertEqual(form[ids[0]]['pct'], 100)                  # best healer, though the least damage overall
        self.assertEqual(form[ids[1]]['pct'], 0)
        self.assertEqual((form[ids[0]]['cls'], form[ids[0]]['n']), ('Healer', 3))
        self.assertEqual(form[ids[3]]['pct'], 0)
        self.assertEqual(form[ids[7]]['pct'], 100)
        self.assertEqual(form[ids[8]]['pct'], 50)                   # alone in the class
        self.assertNotIn(ROSTER[20].character_id, form)
        self.assertAlmostEqual(C.contribution(dict(damage=100, healing=50, blocked=30, kills=2, saves=1, seconds=120)),
                               (100+50+30+100+100)/2)


class SensibleDealsTests(unittest.TestCase):
    def test_six_seasons_of_computer_deals_make_sense(self):
        deals, squads = [], []
        for seed in (1, 2, 3):
            rng = random.Random(seed)
            c = career(seed, tiers=2)
            orig = c._transfer

            def spy(cid, buyer, price, seasons, kind, c=c, orig=orig):
                club = c.club(buyer)
                before = sorted(C.strength(c.people[x]) for x in club['members'])     # as grown (C4)
                e = dict(season=c.data['season'], cid=cid, buyer=buyer, seller=c.club_of(cid), price=price,
                         standard=c.standard_fee(cid), size=len(c.squad(buyer)), moved=c.has_moved(cid),
                         worth=c.worth(buyer, cid), ask=c.listed.get(cid, {}).get('ask'), cpu=buyer != c.control,
                         gain=C.strength(c.people[cid])-before[0], five=sum(before)/len(before))
                out = orig(cid, buyer, price, seasons, kind)
                after = [C.strength(c.people[x]) for x in c.club(buyer)['members']]
                e.update(five_after=sum(after)/len(after), cash=c.club(buyer)['cash'], committed=c.committed(buyer),
                         size_after=len(c.squad(buyer)), seller_after=len(c.squad(e['seller'])))
                deals.append(e)
                return out
            c._transfer = spy
            for _ in range(6):
                while True:
                    play_day(c, rng)
                    squads.extend(len(c.squad(x['id'])) for x in c.clubs)
                    if c.matchday >= c.matchdays-1: break
                    c.next_matchday()
                c.close_season()
                while len(c.squad(c.control)) < C.SQUAD_MIN and c.cheapest_affordable(c.control):
                    c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
                c.start_season()
            moves = Counter((t['season'], t['player']) for t in c.transfers if t['kind'] != 'release')
            self.assertEqual(max(moves.values()), 1)                     # a player moves at most once a season
        cpu = [e for e in deals if e['cpu']]
        self.assertGreater(len(cpu), 30)                                  # the market is alive
        for e in cpu:
            self.assertFalse(e['moved'])
            self.assertLessEqual(e['price'], e['worth'])                  # never above what the player is worth to them
            self.assertGreater(e['gain'], 0)                              # a better player than their weakest starter
            if e['size'] >= C.SQUAD_MAX: self.assertGreaterEqual(e['gain'], C.FULL_GAIN)
            self.assertGreater(e['five_after'], e['five'])                # and the starting five got stronger
            self.assertGreaterEqual(e['cash']-e['committed'], C.CPU_RESERVE)
            self.assertLessEqual(e['size_after'], C.SQUAD_MAX)
            self.assertGreaterEqual(e['seller_after'], C.SQUAD_MIN)
            if e['ask']: self.assertGreaterEqual(e['price'], C.CPU_ACCEPT*e['ask'])
            self.assertLessEqual(e['price'], 1.5*e['standard']+1000)
        self.assertGreaterEqual(min(squads), C.SQUAD_MIN)
        self.assertLessEqual(max(squads), C.SQUAD_MAX)


class SaveAndScreenTests(unittest.TestCase):
    def test_old_save_loads(self):
        with tempfile.TemporaryDirectory() as folder:
            c = career()
            path = Path(folder, 'career_x.json')
            c.save(path)
            data = json.loads(path.read_text(encoding='utf-8'))
            for key in ('listed', 'offers', 'transfers', 'moved'): del data[key]
            path.write_text(json.dumps(data), encoding='utf-8')
            again = C.Career.load(path, ROSTER)
            self.assertEqual((again.listed, again.offers, again.transfers, again.moved), ({}, {}, [], {}))

    def test_pages_by_clicks_with_confirmation(self):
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
            click(cs.tier_buttons[1])
            click(cs.count_buttons[8])
            click(cs.create_button)
            click(cs.club_cards()[0])
            click(cs.manage_button)
            c = cs.c
            click(cs.market_button)
            # Your players: release asks first; Cancel changes nothing, Confirm releases.
            click(cs.tab_buttons['mine'])
            last = c.squad(c.control)[-1]
            click(cs.market_rows[len(c.squad(c.control))-1])
            self.assertEqual(cs.mine_pick, last)
            draw()
            cash = c.club(c.control)['cash']
            click(cs.release_button)
            self.assertEqual(cs.confirm['kind'], 'release')
            draw()
            click(cs.squad_button)                                       # clicks elsewhere do nothing while asking
            self.assertEqual(cs.page, 'market')
            click(cs.confirm_cancel)
            self.assertIsNone(cs.confirm)
            self.assertEqual((c.club_of(last), c.club(c.control)['cash']), (c.control, cash))
            click(cs.release_button)
            click(cs.confirm_ok)
            self.assertIsNone(c.club_of(last))
            # List a player: offers come at the next matchday; take them off again.
            first = c.squad(c.control)[0]
            click(cs.market_rows[0])
            click(cs.pct_buttons[100])
            self.assertEqual(c.listed[first]['pct'], 100)
            draw()
            click(cs.unlist_button)
            self.assertNotIn(first, c.listed)
            # Transfer list: buy a listed player through the confirmation (2 seasons).
            seller = c.clubs[1]['id']
            target = c.squad(seller)[0]
            c._cpu_list(target, seller, 1.0, 'form')
            c.club(c.control)['cash'] = 3*10**6
            click(cs.tab_buttons['list'])
            click(cs.market_rows[0])
            self.assertEqual(cs.list_pick, target)
            draw()
            click(cs.sign_button)
            self.assertEqual(cs.confirm, dict(kind='buy', player=target, seasons=1))
            click(cs.confirm_lengths[2])
            draw()
            click(cs.confirm_ok)
            self.assertEqual((c.club_of(target), c.contracts[target]['seasons']), (c.control, 2))
            self.assertIn('Bought', cs.message)
            # A profile of another club's player: Make an offer opens the same confirmation (squad full: refused).
            cs.open_profile(c.squad(seller)[0])
            draw()
            click(cs.action_button)
            self.assertEqual(cs.confirm['kind'], 'buy')
            draw()
            click(cs.confirm_ok)                                          # disabled: the squad is full
            self.assertEqual(cs.confirm['kind'], 'buy')
            menu.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)
            self.assertIsNone(cs.confirm)
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
