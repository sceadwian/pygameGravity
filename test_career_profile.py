"""Career C2b (v0.53): per-player match stats, season and career totals, the contract log, and the profile and
club pages (opened by clicking names). Temporary folders only; the real presets file is never written."""
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster
import career as C
from career_ui import stat_cells, per_minute
from teams import TeamStore

ROSTER = load_roster()


def fline(cid, cls='Tank', alive=True, died=0.0, **kw):
    base = dict(id=cid, cls=cls, kills=1, damage=100.0, taken=50.0, healing=0.0, blocked=30.0, shots=10, hits=4,
                saves=0, alive=alive, died_at=died)
    base.update(kw)
    return base


class ProfileTests(unittest.TestCase):
    def test_player_stats_add_up_rounds(self):
        rounds = [(60.0, [[fline('A'), fline('B', alive=False, died=20.0)], [fline('X', cls='Healer', healing=80.0, saves=1)]]),
                  (40.0, [[fline('A', cls='Shock', alive=False, died=30.0)], [fline('X', cls='Healer')]])]
        left, right = C.player_stats(rounds)
        a = next(p for p in left if p['id'] == 'A')
        self.assertEqual((a['rounds'], a['survived'], a['deaths'], a['kills']), (2, 1, 1, 2))
        self.assertEqual(a['seconds'], 90.0)                          # 60 alive + died at 30
        self.assertEqual(a['classes'], {'Tank': 1, 'Shock': 1})
        b = next(p for p in left if p['id'] == 'B')
        self.assertEqual((b['seconds'], b['deaths']), (20.0, 1))
        self.assertEqual((right[0]['healing'], right[0]['saves']), (80.0, 1))

    def test_real_results_carry_stats(self):
        from simulation import World
        from career_worker import play
        c = C.Career.create(ROSTER, [], 8, seed=4)
        fx = c.fixtures[0]
        teams = [c.preset(fx['left']), c.preset(fx['right'])]
        world = World(2, map_index=0, teams=teams)
        while not world.round_over: world.step()
        r = C.result_of(world)
        for side in (0, 1):
            self.assertEqual(sorted(p['id'] for p in r['stats'][side]), sorted(r['played'][side]))
            for p in r['stats'][side]:
                self.assertEqual(p['rounds'], 1)
                self.assertLessEqual(p['seconds'], world.time+.051)            # stored to 0.1 s
        f = next(x for x in world.fighters if x.character_id == r['stats'][0][0]['id'])
        self.assertEqual(r['stats'][0][0]['kills'], f.kills)
        three = play(dict(format='three', mode='elimination', seed=3, arena=0, teams=teams))
        self.assertTrue(all(p['rounds'] == 3 for side in three['stats'] for p in side))
        self.assertEqual(sum(p['survived'] for p in three['stats'][0]), three['survivors'][0])

    def test_season_and_career_totals_and_contract_log(self):
        c = C.Career.create(ROSTER, [], 8, double=False, seed=5)
        mine = c.clubs[0]['id']
        c.pick(mine)
        cid = c.club(mine)['members'][0]
        self.assertEqual(c.data['contract_log'][cid][0]['start'], 1)
        def season():
            while True:
                for i in c.day_fixtures():
                    fx = c.fixtures[i]
                    stats = [[fline(x) | dict(rounds=1, survived=1, deaths=0, seconds=60.0, classes={'Tank': 1})
                              for x in c.club(fx[s])['members']] for s in ('left', 'right')]
                    c.record(i, dict(winner=0, survivors=[1, 0], kills=[1, 1], damage=[1.0, 1.0], time=60.0,
                                     map_name='x', played=[[], []], stats=stats))
                if c.matchday >= c.matchdays-1: return
                c.next_matchday()
        season()
        t1 = dict(c.player_seasons(cid)[0][1])
        self.assertEqual(t1['matches'], c.league_days)                  # v0.68: cup matches are kept apart
        self.assertEqual(t1['won']+t1['drawn']+t1['lost'], t1['matches'])
        self.assertEqual(t1['club'], mine)
        c.close_season()
        for x in list(c.data['free_agents']):
            if len(c.squad(mine)) >= C.SQUAD_MIN: break
            if c.can_sign(mine, c.people[x], 2) is None: c.sign(mine, x, 2)
        c.start_season()
        if cid in c.squad(mine):
            season()
            total = c.career_totals(cid)
            self.assertEqual([n for n, _ in c.player_seasons(cid)], [2, 1])
            self.assertEqual(total['matches'], 2*c.league_days)
            self.assertEqual(total['kills'], sum(t['kills'] for _, t in c.player_seasons(cid)))
        signed = [x for x, log in c.data['contract_log'].items() if log[-1]['start'] == 2 and not log[-1].get('renewal')]
        self.assertTrue(signed)                          # v1.7: a renewal is logged as the one season it adds
        for x in signed: self.assertEqual(c.data['contract_log'][x][-1]['seasons'] if not c.data['contract_log'][x][-1]['fill_in'] else 1,
                                          c.contracts[x]['seasons'])
        self.assertIsNone(c.career_totals('nobody'))

    def test_cells(self):
        t = dict(matches=4, won=3, kills=6, deaths=0, damage=300.0, healing=0.0, hits=5, shots=20, survived=2,
                 rounds=4, blocked=60.0, saves=1, seconds=120.0)
        cells = stat_cells(t)
        self.assertEqual(cells[:5], ('4', '75', '6', '0', '6.00'))
        self.assertEqual(cells[5], '150.0')                           # damage per minute
        self.assertEqual(cells[7:9], ('25', '50'))
        self.assertEqual(per_minute(5, 0), '--')

    def test_old_c2_save_loads(self):
        with tempfile.TemporaryDirectory() as folder:
            c = C.Career.create(ROSTER, [], 8, seed=6)
            path = Path(folder, 'career_x.json')
            c.save(path)
            data = json.loads(path.read_text(encoding='utf-8'))
            del data['stats'], data['contract_log']
            path.write_text(json.dumps(data), encoding='utf-8')
            again = C.Career.load(path, ROSTER)
            self.assertEqual((again.data['stats'], again.data['contract_log']), ({}, {}))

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
            click(cs.count_buttons[8])
            click(cs.create_button)
            click(cs.club_cards()[0])
            click(cs.manage_button)
            c = cs.c
            club = c.club(c.control)
            # Squad: a name opens the profile; Back returns to the squad; the rest of the row still swaps.
            click(cs.squad_button)
            row = cs.squad_rows[0]
            click(cs.name_rect(row))
            self.assertEqual((cs.page, cs.profile_id), ('profile', club['members'][0]))
            draw()
            click(cs.back)
            self.assertEqual(cs.page, 'squad')
            first = club['members'][0]
            click(pg.Rect(row.x+10, row.y+10, 40, 20))
            click(pg.Rect(cs.squad_rows[5].x+10, cs.squad_rows[5].y+10, 40, 20))
            self.assertEqual(club['bench'][0], first)
            click(cs.back)
            # Hub table: a club opens its page; a player there opens the profile; Back, Back.
            other = cs.table_rows_shown()[3]['club']
            click(cs.table_rows[3])
            self.assertEqual((cs.page, cs.club_view), ('club', other))
            draw()
            click(cs.squad_rows[1])
            self.assertEqual((cs.page, cs.profile_id), ('profile', c.squad(other)[1]))
            draw()
            menu.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE), None)
            self.assertEqual(cs.page, 'club')
            click(cs.back)
            self.assertEqual(cs.page, 'hub')
            # Market: Profile of the chosen free agent, Back to the market.
            click(cs.market_button)
            click(cs.market_rows[0])
            pick = cs.market_pick
            click(cs.profile_button)
            self.assertEqual((cs.page, cs.profile_id), ('profile', pick))
            draw()
            click(cs.back)
            self.assertEqual((cs.page, cs.market_pick), ('market', pick))
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
