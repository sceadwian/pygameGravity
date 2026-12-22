"""Career C2d (v0.55): training camps and scouts. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import json
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster, boosted, ATTRIBUTES
import career as C
from teams import TeamStore, draft_teams

ROSTER = load_roster()
BY_ID = {c.character_id: c for c in ROSTER}


def result(winner, played=None):
    out = dict(winner=winner, survivors=[2, 1], kills=[1, 1], damage=[900.0, 800.0], time=60.0, map_name='x')
    if played is not None: out['played'] = played
    return out


def play_day(c):
    for i in c.day_fixtures():
        if c.fixtures[i]['result'] is None: c.record(i, result(0))


def play_season(c):
    while True:
        play_day(c)
        if c.matchday >= c.matchdays-1: return
        c.next_matchday()


def career(seed=5):
    c = C.Career.create(ROSTER, [], 8, seed=seed)
    c.pick(c.clubs[0]['id'])
    return c


class BoostTests(unittest.TestCase):
    def test_boosted_character(self):
        ch = next(x for x in ROSTER if x.attributes['composure'] < 90)
        self.assertIs(boosted(ch, {}), ch)
        b = boosted(ch, {'composure': 5})
        self.assertEqual(b.attributes['composure'], ch.attributes['composure']+5)
        self.assertEqual(b.source_attributes['composure'], ch.attributes['composure']+5)
        for rating, share in (('aim', .20), ('grip', .20), ('steadiness', .5), ('shock_fit', .30)):
            self.assertAlmostEqual(b.ratings[rating]-ch.ratings[rating], 5*share)
        self.assertEqual(b.ratings['durability'], ch.ratings['durability'])
        self.assertEqual(ch.attributes['composure'], b.attributes['composure']-5)       # the original is untouched
        top = next(x for x in ROSTER if x.attributes['strength'] >= 96)
        self.assertEqual(boosted(top, {'strength': 5}).attributes['strength'], 99)
        charm = boosted(ch, {'charisma': 5})                            # used by no rating: ratings unchanged
        self.assertEqual(charm.ratings, ch.ratings)
        self.assertEqual(charm.attributes['charisma'], min(99, ch.attributes['charisma']+5))

    def test_matches_use_the_boost(self):
        c = career()
        team = c.preset(c.control)
        cid = team['members'][0]
        team['boosts'] = {cid: {'perception': 5}}
        other = c.preset(c.clubs[1]['id'])
        players, _ = draft_teams(ROSTER, 1, [team, other])
        self.assertEqual(players[0].attributes['perception'], BY_ID[cid].attributes['perception']+5 if
                         BY_ID[cid].attributes['perception'] <= 94 else 99)
        self.assertEqual(players[1], BY_ID[team['members'][1]])
        from simulation import World, Settings
        plain = World(3, Settings(), 0, [c.preset(c.control), other])
        camp = World(3, Settings(), 0, [team, other])
        self.assertGreater(camp.fighters[0].ratings['aim'], plain.fighters[0].ratings['aim'])
        self.assertEqual(camp.fighters[1].ratings, plain.fighters[1].ratings)


class CampTests(unittest.TestCase):
    def test_book_camp(self):
        c = career()
        self.assertEqual((c.season_days, c.camp_days()), (14, 7))
        cid = c.squad(c.control)[0]
        attr = 'composure' if BY_ID[cid].attributes['composure'] < 99 else 'perception'
        cash = c.club(c.control)['cash']
        price = c.camp_price(cid)
        self.assertEqual(price, max(C.CAMP_MIN, int(round(c.contracts[cid]['fee']*C.CAMP_SHARE/1000))*1000))
        self.assertEqual(c.book_camp(cid, attr), price)
        self.assertEqual(c.club(c.control)['cash'], cash-price)
        self.assertEqual(c.data['ledger'][-1]['kind'], 'camp')
        k = c.camps[cid]
        self.assertEqual((k['start'], k['end'], k['season']), (0, 7, 1))
        self.assertEqual(c.boost(cid, 0), {attr: C.CAMP_BOOST})
        self.assertEqual(c.boost(cid, 6), {attr: C.CAMP_BOOST})
        self.assertEqual(c.boost(cid, 7), {})
        self.assertEqual(c.preset(c.control, 3)['boosts'], {cid: {attr: C.CAMP_BOOST}})
        self.assertNotIn('boosts', c.preset(c.control, 7))
        self.assertNotIn('boosts', c.preset(c.clubs[1]['id'], 3))
        self.assertEqual(c.can_camp(cid, 'perception'), 'Already in a camp.')
        self.assertEqual(c.can_camp(c.squad(c.control)[1], 'faith'), 'That attribute does nothing in matches.')
        self.assertEqual(c.can_camp(c.squad(c.clubs[1]['id'])[0], 'composure'), 'Not in your squad.')
        self.assertEqual(c.can_camp(c.squad(c.control)[1], 'nonsense'), 'Unknown attribute.')
        self.assertNotIn('faith', C.CAMP_ATTRIBUTES)
        self.assertIn('charisma', C.CAMP_ATTRIBUTES)
        self.assertEqual(len(C.CAMP_ATTRIBUTES), len(ATTRIBUTES)-5)
        second = c.squad(c.control)[1]
        c.club(c.control)['cash'] = c.camp_price(second)-1000
        self.assertEqual(c.can_camp(second, 'speed'), 'Not enough money.')
        c.club(c.control)['cash'] = -1
        self.assertEqual(c.can_camp(second, 'speed'), 'The club is in debt.')
        c.club(c.control)['cash'] = 10**6
        # After your match on a matchday is played, a camp starts on the next one; late camps are cut short.
        play_day(c)
        self.assertEqual(c.camp_window(), (1, 8))
        for _ in range(10): c.next_matchday(); play_day(c)
        self.assertEqual(c.matchday, 10)
        self.assertIsNone(c.camp(cid))                                  # ended after matchday 7
        self.assertEqual(c.camp_window(), (11, min(11+c.camp_days(), c.matchdays)))   # cut at the season's end
        c.book_camp(cid, 'speed' if BY_ID[cid].attributes['speed'] < 99 else 'agility')      # the camp ended: a new one
        while c.matchday < c.matchdays-1: c.next_matchday(); play_day(c)
        self.assertTrue(c.season_over())
        self.assertEqual(c.can_camp(second, 'speed'), 'No matchdays left this season; book in the pre-season.')

    def test_preseason_camp_and_season_end(self):
        c = career(7)
        cid = c.squad(c.control)[0]
        c.book_camp(cid, 'agility' if BY_ID[cid].attributes['agility'] < 99 else 'speed')
        play_season(c)
        c.close_season()
        self.assertEqual(c.data['camps'], {})                          # camps last only their season
        mine = [x for x in c.squad(c.control)]
        cid = mine[0]
        c.club(c.control)['cash'] = 10**6
        attr = 'focus' if BY_ID[cid].attributes['focus'] < 99 else 'memory'
        c.book_camp(cid, attr)
        self.assertEqual((c.camps[cid]['start'], c.camps[cid]['end'], c.camps[cid]['season']), (0, 7, 2))
        self.assertEqual(c.boost(cid), {})                              # nothing to play in the pre-season
        self.assertIsNotNone(c.camp(cid))
        while len(c.squad(c.control)) < C.SQUAD_MIN:
            c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
        c.start_season()
        self.assertEqual(c.boost(cid, 0), {attr: C.CAMP_BOOST})

    def test_charisma_camp_counts_for_income(self):
        c = career(9)
        mine = c.squad(c.control)
        cid = max(mine, key=lambda x: BY_ID[x].attributes['charisma'])
        c.book_camp(cid, 'charisma')
        own = c.own_fixture()
        fx = c.fixtures[own]
        side = 0 if fx['left'] == c.control else 1
        played = [[], []]
        played[side] = [cid]
        c.record(own, result(side, played))
        top = min(99, BY_ID[cid].attributes['charisma']+C.CAMP_BOOST)
        expected = int(round(C.CHARISMA_RATE*max(0, top-C.CHARISMA_FLOOR)*c.income_scale/100))*100
        self.assertEqual(fx['income'][side]['charisma'], expected)
        self.assertEqual(C.price_value(c.people[cid]), C.price_value(BY_ID[cid]))      # prices are unchanged


class ScoutTests(unittest.TestCase):
    def test_hidden_until_scouted(self):
        c = C.Career.create(ROSTER, [], 8, seed=5)
        other = c.clubs[1]['id']
        theirs = c.squad(other)[0]
        self.assertTrue(c.visible(theirs))                              # no club picked yet: everything shows
        c.pick(c.clubs[0]['id'])
        self.assertFalse(c.visible(theirs))
        self.assertFalse(c.is_scouted(other))
        self.assertTrue(c.visible(c.squad(c.control)[0]))
        self.assertTrue(c.visible(c.data['free_agents'][0]))
        cash = c.club(c.control)['cash']
        self.assertEqual(c.scout(other), C.SCOUT_FEE)
        self.assertEqual(c.club(c.control)['cash'], cash-C.SCOUT_FEE)
        self.assertEqual(c.data['ledger'][-1]['kind'], 'scout')
        self.assertTrue(c.visible(theirs))
        self.assertEqual(c.can_scout(other), 'Already scouted this season.')
        self.assertEqual(c.can_scout(c.control), 'Already scouted this season.')
        third = c.clubs[2]['id']
        c.club(c.control)['cash'] = C.SCOUT_FEE-1
        self.assertEqual(c.can_scout(third), 'Not enough money.')
        c.club(c.control)['cash'] = 10**6
        play_season(c)
        self.assertEqual(c.can_scout(third), 'The season is over; scout in the pre-season.')
        c.close_season()
        if c.club_of(theirs) == other: self.assertFalse(c.visible(theirs))     # the report lasted one season
        self.assertEqual(c.data['scouted'], {})
        c.scout(other)                                                  # a pre-season report covers the new season
        self.assertEqual(c.scouted[other], c.data['season'])
        self.assertTrue(c.is_scouted(other))

    def test_old_save_loads(self):
        with tempfile.TemporaryDirectory() as folder:
            c = career()
            path = Path(folder, 'career_x.json')
            c.save(path)
            data = json.loads(path.read_text(encoding='utf-8'))
            del data['camps'], data['scouted']
            path.write_text(json.dumps(data), encoding='utf-8')
            again = C.Career.load(path, ROSTER)
            self.assertEqual((again.data['camps'], again.data['scouted']), ({}, {}))
            self.assertNotIn('boosts', again.preset(again.control))

    def test_pages_by_clicks(self):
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
            # Squad -> Training camp: pick a player, an attribute, book.
            click(cs.squad_button)
            click(cs.action_button)
            self.assertEqual(cs.page, 'camp')
            draw()
            click(cs.camp_rows[0])
            cid = c.squad(c.control)[0]
            attr = next(a for a in C.CAMP_ATTRIBUTES if BY_ID[cid].attributes[a] < 99)
            click(cs.attr_buttons['faith'])                             # does nothing in matches: not selectable
            self.assertIsNone(cs.camp_attr)
            click(cs.attr_buttons[attr])
            self.assertEqual(cs.camp_attr, attr)
            draw()
            click(cs.book_button)
            self.assertEqual(c.camps[cid]['attribute'], attr)
            self.assertIn('goes to camp', cs.message)
            draw()
            click(cs.back)
            self.assertEqual(cs.page, 'squad')
            draw()
            click(cs.name_rect(cs.squad_rows[0]))
            draw()                                                      # own profile with the camp
            click(cs.back)
            click(cs.back)
            # A club's page: hidden, then scouted with the button.
            row = next(k for k, r in enumerate(cs.table_rows_shown()) if r['club'] != c.control)
            other = cs.table_rows_shown()[row]['club']
            click(cs.table_rows[row])
            self.assertEqual(cs.page, 'club')
            draw()
            click(cs.squad_rows[0])
            self.assertEqual(cs.page, 'profile')
            draw()
            click(cs.profile_scout)
            self.assertTrue(c.is_scouted(other))
            draw()
            click(cs.back)
            draw()
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
