"""v0.69: career length, seasons played, retirement at the close, renewal, Retired legends. Temporary data only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import types
import unittest
import pygame as pg
import career as C
import awards as AW
import retirement as RT
from characters import load_roster
from test_awards import finish_season

pg.init()

ROSTER = load_roster(extra_path=False)


def career(seed=4):
    c = C.Career.create(ROSTER, [], 8, seed=seed)
    c.pick(c.clubs[0]['id'])
    return c


def fake_seasons(c, cid, seasons):
    """Pretend the player played a match in each of these seasons."""
    for s in seasons:
        c.data['stats'].setdefault(str(s), {})[cid] = dict({k: 0 for k in C.STAT_KEYS}, matches=1, won=1, drawn=0,
                                                           lost=0, classes={'Tank': 1}, club=c.control)


def screen():
    """A career screen on a temporary folder (saving goes nowhere real)."""
    import tempfile
    from pathlib import Path
    import career_ui
    from paint import Painter
    scr = career_ui.CareerScreen(Path(tempfile.mkdtemp()), types.SimpleNamespace(roster=ROSTER, teams=[],
                                                                                 assignments=[None, None]))
    scr.c = career()
    scr.save = lambda: None
    return scr, scr.c, Painter(pg.Surface((1440, 860)))


def refill(c):
    while len(c.squad(c.control)) < C.SQUAD_MIN:
        c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)


class LengthTests(unittest.TestCase):
    def test_length_from_longevity(self):
        ch = lambda v: types.SimpleNamespace(attributes={a: v for a in RT.LONGEVITY})
        self.assertEqual(RT.career_length(ch(10)), 9)
        self.assertEqual(RT.career_length(ch(99)), 12)
        self.assertEqual(RT.career_length(ch(RT.LONG_LOW)), 9)
        self.assertEqual(RT.career_length(ch(RT.LONG_HIGH)), 12)
        lengths = [RT.career_length(x) for x in load_roster()]
        self.assertEqual((min(lengths), max(lengths)), (9, 12))
        self.assertGreater(sum(n in (10, 11) for n in lengths), len(lengths)//2)     # most careers are 10-11


class RetireTests(unittest.TestCase):
    def test_everyone_starts_at_zero(self):
        c = career()
        cid = c.squad(c.control)[0]
        self.assertEqual(c.seasons_played(cid), 0)
        self.assertFalse(c.final_season(cid))
        self.assertTrue(c.life_text(cid).startswith('Season 1 of '))

    def test_only_played_seasons_count_and_retire_at_length(self):
        c = career()
        mine = c.squad(c.control)
        veteran, other = mine[0], mine[1]                                 # two starters
        n = c.length_of(veteran)
        fake_seasons(c, veteran, range(-(n-1), 0))                      # n-1 earlier seasons, then this one
        self.assertTrue(c.final_season(veteran))
        self.assertEqual(c.life_text(veteran), f'Final season ({n} of {n})')
        finish_season(c)
        self.assertGreater(c.data['stats']['1'][veteran]['matches'], 0)
        c.close_season()
        self.assertIn(veteran, c.retired)
        self.assertEqual(c.retired[veteran]['seasons'], n)
        self.assertEqual(c.retired[veteran]['club'], c.control)
        self.assertNotIn(veteran, c.squad(c.control))
        self.assertNotIn(veteran, c.contracts)
        self.assertNotIn(veteran, c.data['free_agents'])                # gone for good, not on the market
        self.assertNotIn(veteran, c.data['ended'])
        self.assertIn(veteran, c.data['retirements']['players'])
        self.assertTrue(c.life_text(veteran).startswith('Retired after season 1'))
        self.assertNotIn(other, c.retired)                              # one season played: far from the end
        self.assertEqual(c.seasons_played(other, 1), 1)

    def test_a_season_without_a_match_does_not_count(self):
        c = career()
        cid = c.squad(c.control)[0]
        fake_seasons(c, cid, (-5, -3))
        c.data['stats'].setdefault('-4', {})[cid] = dict(matches=0)    # on a squad but never played
        self.assertEqual(c.seasons_played(cid, 0), 2)
        c.data['cup_stats'] = {'-4': {cid: dict(matches=1)}}             # cup matches count too
        self.assertEqual(c.seasons_played(cid, 0), 3)


class RenewTests(unittest.TestCase):
    def test_renew_one_season_at_the_higher_rate(self):
        c = career()
        cid = next(x for x in c.squad(c.control) if c.contracts[x]['until'] == c.data['season'])
        self.assertIn(cid, c.expiring())
        k = c.contracts[cid]
        old_fee, until = k['fee'], k['until']
        fee, now = c.renew_terms(cid)
        self.assertEqual(fee, max(old_fee, C.season_fee(c.people[cid], 1)))
        self.assertEqual(now, max(RT.RENEW_MIN, C.round_k(fee*RT.RENEW_SHARE)))
        cash = c.club(c.control)['cash']
        self.assertEqual(c.renew(cid), now)
        self.assertEqual(c.club(c.control)['cash'], cash-now)
        self.assertEqual((k['until'], k['fee']), (until+1, fee))
        self.assertTrue(c.data['contract_log'][cid][-1]['renewal'])
        self.assertNotIn(cid, c.expiring())
        self.assertEqual(c.can_renew(cid), 'The contract does not end this season.')
        finish_season(c)
        c.close_season()
        self.assertIn(cid, c.squad(c.control))                          # stayed: no free agency
        self.assertNotIn(cid, c.data['ended'])
        refill(c)
        c.start_season()
        self.assertEqual(c.contracts[cid]['fee'], fee)

    def test_renew_refusals(self):
        c = career()
        cid = next(x for x in c.squad(c.control) if c.contracts[x]['until'] == c.data['season'])
        c.club(c.control)['cash'] = 0
        self.assertEqual(c.can_renew(cid), 'Not enough money.')
        c.club(c.control)['cash'] = -1
        self.assertEqual(c.can_renew(cid), 'The club is in debt.')
        c.club(c.control)['cash'] = 10**6
        fake_seasons(c, cid, range(-(c.length_of(cid)-1), 0))
        self.assertEqual(c.can_renew(cid), 'Retires at the end of this season.')
        other = c.squad(c.clubs[1]['id'])[0]
        self.assertEqual(c.can_renew(other), 'Not in your squad.')
        with self.assertRaises(ValueError): c.renew(other)


class LegendsTests(unittest.TestCase):
    def test_award_winners_who_retire_are_legends(self):
        c = career()
        star = c.squad(c.control)[0]
        fake_seasons(c, star, range(-(c.length_of(star)-1), 0))
        finish_season(c, star)
        c.close_season()
        self.assertIn(star, c.retired)
        names = [g['player'] for g in AW.legends(c)]
        self.assertIn(star, names)
        g = AW.legends(c)[names.index(star)]
        self.assertTrue(any('Top Killer' in a for a in g['awards']))
        self.assertEqual(g['season'], 1)


class ScreenTests(unittest.TestCase):
    def test_close_box_renew_and_screens(self):
        ui, c, canvas = screen()
        ui.page = 'hub'
        finish_season(c)
        ending = c.expiring()
        self.assertTrue(ending)
        ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=ui.next_button.center), ui.next_button.center)
        self.assertEqual(ui.confirm['kind'], 'close')
        self.assertEqual(c.phase, 'season')                              # not closed yet
        ui.draw(canvas)
        first = ending[0]
        renew = ui.renew_button(ui.renew_rows[0])
        if c.can_renew(first) is None:
            ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=renew.center), renew.center)
            self.assertEqual(c.contracts[first]['until'], c.data['season']+1)
        ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=ui.confirm_ok.center), ui.confirm_ok.center)
        self.assertEqual(c.phase, 'preseason')
        if c.contracts.get(first): self.assertIn(first, c.squad(c.control))
        ui.draw(canvas)                                                  # ceremony
        ui.ceremony = []
        for page in ('squad', 'market', 'fame'):
            ui.page = page
            ui.draw(canvas)
        ui.page, ui.profile_id = 'profile', c.squad(c.control)[0]
        ui.draw(canvas)

    def test_market_search_and_filters(self):
        ui, c, canvas = screen()
        ui.page, ui.market_tab = 'market', 'free'
        everyone = ui.market_list()
        ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=ui.search_box.center), ui.search_box.center)
        self.assertTrue(ui.search_focus)
        target = everyone[0]
        word = target.name.split()[0][:5]
        for letter in word: ui.handle(pg.event.Event(pg.TEXTINPUT, text=letter), None)
        self.assertEqual(ui.market_query, word)
        found = ui.market_list()
        self.assertIn(target, found)
        self.assertTrue(all(word.casefold() in (ch.name+' '+(ch.description or '')).casefold() for ch in found))
        ui.draw(canvas)
        ui.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_BACKSPACE, mod=0, unicode=''), None)
        self.assertEqual(ui.market_query, word[:-1])
        ui.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, mod=0, unicode=''), None)
        self.assertFalse(ui.search_focus)
        self.assertEqual(ui.page, 'market')                             # Esc left the box, not the page
        ui.market_query = ''
        import career_ui as CU
        ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=ui.mclass_button.center), ui.mclass_button.center)
        self.assertTrue(ui.market_class)
        self.assertTrue(all(CU.best_fit(ch) == ui.market_class for ch in ui.market_list()))
        ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=ui.race_button.center), ui.race_button.center)
        self.assertEqual(ui.market_race, 'human')
        self.assertTrue(all(CU.species_of(ch.character_id) == 'human' for ch in ui.market_list()))
        ui.draw(canvas)


if __name__ == '__main__':
    unittest.main()


class ScoutingTests(unittest.TestCase):
    def test_report_numbers_and_page(self):
        import scouting as SC
        ui, c, canvas = screen()
        self.assertEqual(SC.last_five(c, c.control), [])
        i, opp = SC.next_opponent(c)
        self.assertIsNotNone(i)
        self.assertIn(c.control, (c.fixtures[i]['left'], c.fixtures[i]['right']))
        self.assertEqual(SC.head_to_head(c, c.control, opp)[:3], (0, 0, 0))
        for _ in range(6):
            from test_awards import play_day
            play_day(c)
            c.next_matchday()
        form = SC.last_five(c, c.control)
        self.assertEqual(len(form), 5)
        self.assertTrue(all(g['outcome'] in 'WDL' for g in form))
        played = SC.results(c, c.control)
        self.assertEqual(len(played), sum(fx['result'] is not None and c.control in (fx['left'], fx['right'])
                                          for fx in c.fixtures))
        rows = SC.compare(c, c.control)
        self.assertEqual([r[0] for r in rows], [r[0] for r in SC.COMPARE])
        self.assertTrue(all(r[1] is not None for r in rows))
        top = SC.danger(c, c.control)
        self.assertIn(top[0], c.squad(c.control))
        self.assertEqual(sum(SC.makeup(c, c.control).values()), C.STARTERS)
        place, n, _ = SC.position(c, c.control)
        self.assertTrue(1 <= place <= n)
        ui.page = 'hub'
        ui.draw(canvas)
        click = lambda r: ui.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=r.center), r.center)
        click(ui.report_button)
        self.assertEqual(ui.page, 'report')
        ui.draw(canvas)
        rect, cid = ui.report_cells[0]
        click(rect)
        self.assertEqual((ui.page, ui.profile_id), ('profile', cid))
        ui.go_back()
        self.assertEqual(ui.page, 'report')
        ui.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, mod=0, unicode=''), None)
        self.assertEqual(ui.page, 'hub')

    def test_results_carry_over_seasons(self):
        import scouting as SC
        c = career()
        finish_season(c)
        before = SC.results(c, c.control)
        c.close_season()
        self.assertEqual(SC.results(c, c.control), before)              # kept after the fixtures are gone
        self.assertGreaterEqual(len(c.data['results']), len(before))
        refill(c)
        c.start_season()
        self.assertEqual(SC.results(c, c.control)[:len(before)], before)
