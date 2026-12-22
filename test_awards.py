"""v0.67: rounds won in the player lines, season awards, the ceremony and the Hall of Fame. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import tempfile
import types
import unittest
from pathlib import Path
import pygame as pg
import career as C
import awards as AW
import league_stats as LS
from characters import load_roster
from test_career_profile import fline

pg.init()

ROSTER = load_roster(extra_path=False)


def line(cid, **kw):
    return fline(cid) | dict(rounds=1, survived=1, deaths=0, seconds=60.0, classes={'Tank': 1}) | kw


def play_day(c, star=None):
    """Every match this matchday: left wins; `star` (a player id) racks up kills when they play."""
    for i in c.day_fixtures():
        fx = c.fixtures[i]
        stats = [[line(x, damage=100.0, kills=9 if x == star else 1, rwon=1-s, rcount=1)
                  for x in c.club(fx[side])['members']] for s, side in enumerate(('left', 'right'))]
        c.record(i, dict(winner=0, survivors=[1, 0], kills=[1, 1], damage=[1.0, 1.0], time=60.0, map_name='x',
                         played=[[], []], stats=stats))


def finish_season(c, star=None):
    while True:
        play_day(c, star)
        if c.season_over(): break
        c.next_matchday()


class RoundsWonTests(unittest.TestCase):
    def test_player_stats_count_rounds_won(self):
        f = lambda cid, alive=True: dict(id=cid, alive=alive, cls='Tank', kills=0, damage=0.0)
        rounds = [(60.0, [[f('a')], [f('b', False)]], 0), (50.0, [[f('a', False)], [f('b')]], 1),
                  (40.0, [[f('a')], [f('b')]], None)]
        (a,), (b,) = C.player_stats(rounds)
        self.assertEqual((a['rwon'], a['rcount'], a['rounds']), (1, 3, 3))
        self.assertEqual((b['rwon'], b['rcount']), (1, 3))
        (a,), _ = C.player_stats([(60.0, [[f('a')], [f('b')]])])        # no winner given: nothing counted
        self.assertEqual((a['rwon'], a['rcount']), (0, 0))

    def test_round_win_column_and_older_lines(self):
        t = LS.add_line(LS.empty_line(), line('A', rwon=2, rcount=3), 'won')
        self.assertEqual(LS.cell(LS.PLAYER_COLUMNS, 'rwpct', t)[1], '67')
        old = {k: v for k, v in LS.empty_line().items() if k not in ('rwon', 'rcount')}     # a v0.66 save
        LS.add_line(old, line('A', rwon=1, rcount=1))
        self.assertEqual((old['rwon'], old['rcount']), (1, 1))
        self.assertEqual(LS.cell(LS.PLAYER_COLUMNS, 'rwpct', LS.empty_line())[1], '--')    # no known rounds yet


class AwardTests(unittest.TestCase):
    def test_winner_floor_ties_and_zero(self):
        lines = {'A': dict(LS.empty_line(), matches=10, seconds=600, kills=5),
                 'B': dict(LS.empty_line(), matches=2, seconds=60, kills=5),
                 'C': dict(LS.empty_line(), matches=10, seconds=600, kills=0)}
        self.assertEqual(AW.winner(lines, lambda t: t['kills']), ('A', 5))          # tie: more matches
        self.assertEqual(AW.matches_floor(lines), 5)
        self.assertIsNone(AW.winner(lines, lambda t: t['healing']))                # nobody healed: no award

    def test_a_season_closes_with_awards_and_a_ceremony(self):
        c = C.Career.create(ROSTER, [], 8, seed=4)
        c.pick(c.clubs[0]['id'])
        star = c.club(c.clubs[3]['id'])['members'][0]
        finish_season(c, star)
        c.close_season()
        got = {a['key']: a for a in c.data['awards']['1']}
        self.assertEqual(got['killer']['player'], star)
        self.assertEqual(got['killer']['club'], c.clubs[3]['id'])
        self.assertLessEqual({'player', 'killer', 'newcomer'}, set(got))
        self.assertNotIn('healer', got)                                       # nobody healed in these lines
        self.assertEqual(got['newcomer']['key'], 'newcomer')                  # season 1: everyone is new
        self.assertEqual(c.data['ceremony'], 1)
        cards = AW.ceremony_cards(c, 1)
        self.assertEqual(cards[0]['key'], 'champion')
        self.assertEqual(cards[0]['club'], c.data['history'][-1]['champion'])
        self.assertIn((1, 'Top Killer'), AW.honours(c, star))                # kills count for the other two too
        # Season 2: last season's players are no longer newcomers.
        mine = c.control
        while len(c.squad(mine)) < C.SQUAD_MIN:                               # contracts ran out: re-sign cheaply
            c.sign(mine, c.cheapest_affordable(mine).character_id, 1)
        c.start_season()
        finish_season(c)
        c.close_season()
        new = next((a for a in c.data['awards']['2'] if a['key'] == 'newcomer'), None)
        if new: self.assertNotIn(new['player'], c.data['stats']['1'])
        recs = {label: (who, text) for label, who, _, text, _ in AW.records(c)}
        self.assertEqual(recs['Most kills'][0], star)
        self.assertEqual(recs['Most titles'][1], '1  (+1 shared)' if len({h['champion'] for h in c.data['history']}) == 2 else '2')
        self.assertEqual([r['season'] for r in AW.fame_rows(c)], [2, 1])
        # Saved and loaded: the awards and an unseen ceremony stay.
        folder = Path(tempfile.mkdtemp())
        c.path = C.new_path(folder)
        c.save()
        back = C.Career.load(c.path, ROSTER)
        self.assertEqual(back.data['awards'], c.data['awards'])
        self.assertEqual(back.data['ceremony'], 2)

    def test_two_leagues_have_two_champions(self):
        c = C.Career.create(load_roster(), [], 16, seed=2, tiers=2)
        c.pick(c.clubs[0]['id'])
        finish_season(c)
        c.close_season()
        self.assertEqual([league for league, *_ in AW.champions(c, 1)], list(C.TIER_NAMES[:2]))


class ScreenTests(unittest.TestCase):
    def test_ceremony_then_hall_of_fame(self):
        import career_ui
        from paint import Painter
        folder = Path(tempfile.mkdtemp())
        c = C.Career.create(ROSTER, [], 8, seed=4)
        c.pick(c.clubs[0]['id'])
        finish_season(c, c.club(c.clubs[0]['id'])['members'][0])
        c.path = C.new_path(folder)
        c.save()
        scr = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=ROSTER, teams=[], assignments=[None, None]))
        scr.open(c.path)
        click = lambda rect: scr.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
        surf = pg.Surface((1440, 860))
        click(scr.next_button)                                               # close the season
        if scr.confirm: click(scr.confirm_ok)                                # v0.69: the ending-contracts box
        self.assertEqual(scr.page, 'awards')
        n = len(scr.ceremony)
        self.assertEqual(n, 2+len(scr.c.data['awards']['1']))              # champions, v0.68: cup winners, awards
        for _ in range(n):
            scr.draw(Painter(surf))
            click(scr.award_next)
        self.assertEqual((scr.page, scr.c.data['ceremony']), ('news', None))   # v1.5: the season news next
        scr.draw(Painter(surf))
        click(scr.news_done)
        self.assertEqual(scr.page, 'hub')
        self.assertIsNone(C.Career.load(c.path, ROSTER).data['ceremony'])     # seen: not shown again
        click(scr.fame_button)
        self.assertEqual(scr.page, 'fame')
        scr.draw(Painter(surf))
        rect, cid = scr.fame_cells[0]
        click(rect)
        self.assertEqual((scr.page, scr.profile_id), ('profile', cid))
        scr.draw(Painter(surf))
        scr.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)
        self.assertEqual(scr.page, 'fame')

    def test_an_unseen_ceremony_shows_when_the_career_opens(self):
        import career_ui
        folder = Path(tempfile.mkdtemp())
        c = C.Career.create(ROSTER, [], 8, seed=5)
        c.pick(c.clubs[0]['id'])
        finish_season(c)
        c.close_season()
        c.path = C.new_path(folder)
        c.save()
        scr = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=ROSTER, teams=[], assignments=[None, None]))
        scr.open(c.path)
        self.assertEqual(scr.page, 'awards')
        scr.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)        # Escape skips it
        self.assertEqual((scr.page, scr.c.data['ceremony']), ('news', None))   # v1.5: the season news next
        scr.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)
        self.assertEqual(scr.page, 'hub')


if __name__ == '__main__':
    unittest.main()
