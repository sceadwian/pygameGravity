"""v1.5.0: the season news page (season_news.py and the career screen's news page). Temporary data only."""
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
import season_news as NEWS
from characters import load_roster
from test_career_tiers import play_season
from test_retirement import fake_seasons

pg.init()

ROSTER = load_roster()


def four_leagues(seed=3):
    c = C.Career.create(ROSTER, [], tiers=4, seed=seed, injuries=False)
    c.pick(next(x['id'] for x in c.clubs if x['tier'] == 1))
    return c


def screen(c):
    import career_ui
    from paint import Painter
    folder = Path(tempfile.mkdtemp())
    c.path = C.new_path(folder)
    c.save()
    scr = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=ROSTER, teams=[], assignments=[None, None]))
    scr.runner.add = lambda *a, **k: None
    scr.open(c.path)
    click = lambda rect: scr.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
    return scr, click, Painter(pg.Surface((1440, 860)))


class NewsTests(unittest.TestCase):
    def test_four_leagues_moves_cup_newcomers_and_your_line(self):
        c = four_leagues()
        rng = random.Random(2)
        self.assertIsNone(NEWS.news(c, 1))                                  # not closed yet
        play_season(c, lambda fx: rng.randrange(2))
        c.close_season()
        n = NEWS.news(c, 1)
        h = c.data['history'][-1]
        self.assertEqual([lg['name'] for lg in n['leagues']], list(C.TIER_NAMES))
        self.assertTrue(all(len(lg['rows']) == 8 for lg in n['leagues']))
        for t, lg in enumerate(n['leagues']):
            ups = [r['club'] for r in lg['rows'] if r['move'] == 'up']
            downs = [r['club'] for r in lg['rows'] if r['move'] == 'down']
            self.assertEqual(ups, [r['club'] for r in lg['rows'][:2]] if t else [])     # top 2 of B-D go up
            self.assertEqual(downs, [r['club'] for r in lg['rows'][-2:]] if t < 3 else [])
            self.assertEqual(lg['rows'][0]['prize'], C.league_prize(1, 8, t))
        self.assertEqual(n['cup'], h['cup'])
        self.assertEqual(len(n['cup']), 4)
        self.assertEqual(sorted(n['newcomers']), c.data['newcomers']['players'])
        self.assertEqual(len(n['newcomers']), C.FA_TRICKLE)
        powers = [C.strength(c.people[x]) for x in n['newcomers']]
        self.assertEqual(powers, sorted(powers, reverse=True))                   # strongest first
        self.assertEqual(n['retired'], [])
        self.assertTrue(n['yours'].startswith(c.name_of(c.control)+' finished '))
        self.assertIn('League B', n['yours'])
        self.assertNotIn('cup_mvp', [a['key'] for a in n['awards']])
        self.assertEqual(NEWS.seasons(c), [1])

    def test_retired_players_yours_first(self):
        c = four_leagues(seed=5)
        rng = random.Random(4)
        mine = c.squad(c.control)[0]
        other_club = next(x for x in c.clubs if x['id'] != c.control)
        other = other_club['members'][0]
        play_season(c, lambda fx: rng.randrange(2))
        for cid in (mine, other):                                                # a full career, this season included
            fake_seasons(c, cid, range(-(c.length_of(cid)-1), 1))
        c.close_season()
        n = NEWS.news(c, 1)
        ids = [g['player'] for g in n['retired']]
        self.assertIn(mine, ids)
        self.assertIn(other, ids)
        self.assertEqual(ids[0], mine)                                            # your club first
        self.assertEqual(c.data['history'][-1]['retired'], sorted(c.data['retirements']['players']))
        self.assertEqual(len(c.data['history'][-1]['newcomers']), C.FA_TRICKLE+len(ids))

    def test_older_saves_without_the_new_keys(self):
        c = four_leagues()
        rng = random.Random(6)
        play_season(c, lambda fx: rng.randrange(2))
        c.close_season()
        h = c.data['history'][-1]
        del h['retired'], h['newcomers']                                         # as saved before v1.5
        self.assertEqual(NEWS.news(c, 1)['newcomers'], sorted(c.data['newcomers']['players'],
                                                              key=lambda x: (-C.strength(c.people[x]), c.people[x].name)))
        c.data['newcomers'] = dict(season=2, players=[])                         # a later season's arrivals
        n = NEWS.news(c, 1)
        self.assertIsNone(n['newcomers'])                                         # unknown, shown as such
        self.assertEqual(n['retired'], [])

    def test_one_league(self):
        c = C.Career.create(ROSTER, [], 12, seed=2, injuries=False)
        c.pick(c.clubs[0]['id'])
        rng = random.Random(1)
        play_season(c, lambda fx: rng.randrange(2))
        c.close_season()
        n = NEWS.news(c, 1)
        self.assertEqual([lg['name'] for lg in n['leagues']], [C.LEAGUE_NAME])
        self.assertEqual(len(n['leagues'][0]['rows']), 12)
        self.assertFalse(any(r['move'] for r in n['leagues'][0]['rows']))
        self.assertNotIn('League', n['yours'].split(' finished ')[1])

    def test_ordinal(self):
        self.assertEqual([NEWS.ordinal(k) for k in (1, 2, 3, 4, 11, 12, 13, 21, 22)],
                         ['1st', '2nd', '3rd', '4th', '11th', '12th', '13th', '21st', '22nd'])


class NewsPageTests(unittest.TestCase):
    def test_after_the_ceremony_then_to_the_pre_season(self):
        c = four_leagues()
        rng = random.Random(3)
        play_season(c, lambda fx: rng.randrange(2))
        scr, click, painter = screen(c)
        click(scr.next_button)                                                   # close the season
        if scr.confirm: click(scr.confirm_ok)
        self.assertEqual(scr.page, 'awards')
        click(scr.award_skip)
        self.assertEqual((scr.page, scr.news_season, scr.news_from), ('news', 1, 'hub'))
        scr.draw(painter)
        rect, cid = scr.news_cells[0]
        click(rect)
        self.assertEqual((scr.page, scr.profile_id), ('profile', cid))
        scr.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)
        self.assertEqual(scr.page, 'news')
        click(scr.news_done)
        self.assertEqual(scr.page, 'hub')

    def test_from_the_hall_of_fame_with_season_arrows(self):
        c = four_leagues(seed=8)
        rng = random.Random(5)
        for season in (1, 2):
            if season > 1:
                while len(c.squad(c.control)) < C.SQUAD_MIN:
                    c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
                c.start_season()
            play_season(c, lambda fx: rng.randrange(2))
            c.close_season()
        c.data['ceremony'] = None
        scr, click, painter = screen(c)
        self.assertEqual(scr.page, 'hub')
        click(scr.fame_button)
        scr.draw(painter)
        click(scr.news_button)
        self.assertEqual((scr.page, scr.news_season, scr.news_from), ('news', 2, 'fame'))
        scr.draw(painter)
        click(scr.season_prev)
        self.assertEqual(scr.news_season, 1)
        click(scr.season_prev)                                                   # no season 0
        self.assertEqual(scr.news_season, 1)
        scr.draw(painter)
        click(scr.season_next)
        self.assertEqual(scr.news_season, 2)
        click(scr.back)
        self.assertEqual(scr.page, 'fame')

    def test_one_league_page_draws(self):
        c = C.Career.create(ROSTER, [], 16, seed=9, injuries=False)
        c.pick(c.clubs[-1]['id'])
        rng = random.Random(7)
        play_season(c, lambda fx: rng.randrange(2))
        c.close_season()
        scr, click, painter = screen(c)
        click(scr.award_skip)
        self.assertEqual(scr.page, 'news')
        scr.draw(painter)


if __name__ == '__main__':
    unittest.main()
