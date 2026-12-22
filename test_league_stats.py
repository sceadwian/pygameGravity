"""v0.66: the stats pages (career and tournament) and deleting a saved career (moved to careers/deleted)."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import tempfile
import types
import unittest
from pathlib import Path
import pygame as pg
import career as C
import league_stats as LS
from characters import load_roster
from league_stats_ui import StatsView
from test_career_profile import fline

ROSTER = load_roster(extra_path=False)


def line(cid, **kw):
    return fline(cid) | dict(rounds=1, survived=1, deaths=0, seconds=60.0, classes={'Tank': 1}) | kw


def play_day(c, damage=100.0):
    for i in c.day_fixtures():
        fx = c.fixtures[i]
        stats = [[line(x, damage=damage) for x in c.club(fx[s])['members']] for s in ('left', 'right')]
        c.record(i, dict(winner=0, survivors=[1, 0], kills=[1, 1], damage=[1.0, 1.0], time=60.0, map_name='x',
                         played=[[], []], stats=stats))


def row(name, t, club='a'):
    return dict(id=name, name=name, club=club, club_name=club, color=(1, 1, 1), t=t, mine=False)


class TableTests(unittest.TestCase):
    def test_sorting_puts_missing_values_last_and_toggles(self):
        a = LS.add_line(LS.empty_line(), line('A', damage=300.0), 'won')
        b = LS.add_line(LS.empty_line(), line('B', damage=100.0, shots=0, hits=0), 'lost')
        z = LS.empty_line()
        rows = [row('B', b), row('Z', z), row('A', a)]
        self.assertEqual([r['name'] for r in LS.sort_rows(rows, LS.PLAYER_COLUMNS, 'damage')], ['A', 'B', 'Z'])
        self.assertEqual([r['name'] for r in LS.sort_rows(rows, LS.PLAYER_COLUMNS, 'damage', False)], ['Z', 'B', 'A'])
        self.assertEqual([r['name'] for r in LS.sort_rows(rows, LS.PLAYER_COLUMNS, 'hitpct')][-2:], ['B', 'Z'])   # no shots
        self.assertEqual(LS.cell(LS.PLAYER_COLUMNS, 'dmgmin', a), (300.0, '300.0'))
        self.assertEqual(LS.cell(LS.PLAYER_COLUMNS, 'winpct', z)[1], '--')

    def test_leaders_need_half_the_matches_for_rates(self):
        busy = LS.empty_line()
        for _ in range(4): LS.add_line(busy, line('A', damage=100.0), 'won')
        once = LS.add_line(LS.empty_line(), line('B', damage=900.0), 'won')
        boards, floor = LS.leaders([row('A', busy), row('B', once)])
        self.assertEqual(floor, 2)
        board = dict(boards)
        self.assertEqual([r['name'] for r, _ in board['Damage']], ['B', 'A'])        # totals: anyone
        self.assertEqual([r['name'] for r, _ in board['Damage a minute']], ['A'])    # rates: 2+ matches


class CareerStatsTests(unittest.TestCase):
    def setUp(self):
        self.c = C.Career.create(ROSTER, [], 8, double=False, seed=5)
        self.c.pick(self.c.clubs[0]['id'])

    def test_club_totals_stay_with_the_club_a_player_played_for(self):
        c = self.c
        play_day(c, 100.0)
        mover = c.club(c.clubs[1]['id'])['members'][0]
        c.data['stats'][str(c.data['season'])][mover]['club'] = c.clubs[2]['id']    # as if he moved on later
        kept = c.club_totals(c.data['season'])
        self.assertEqual(kept[c.clubs[1]['id']]['damage'], 500.0)                   # the club's own five lines
        del c.data['club_stats']                                                    # an older save: player sums
        fallback = c.club_totals(c.data['season'])
        self.assertEqual(fallback[c.clubs[1]['id']]['damage'], 400.0)

    def test_records_and_all_seasons(self):
        c = self.c
        while True:
            play_day(c)
            if c.matchday >= c.matchdays-1: break
            c.next_matchday()
        before = c.club_records(1)
        self.assertEqual(sum(r['played'] for r in before.values()), 2*sum(not c.is_cup(fx) for fx in c.fixtures))
        c.close_season()
        self.assertEqual(c.club_records(1), before)                                 # from the history now
        cid = c.club(c.control)['members'][0]
        self.assertEqual(c.season_lines('all')[cid]['matches'], c.data['stats']['1'][cid]['matches'])
        self.assertEqual(c.stat_seasons(), [1, 2])
        self.assertEqual(c.club_records('all')[c.control]['played'], before[c.control]['played'])


class StatsViewTests(unittest.TestCase):
    def test_tabs_sorting_filters_and_profile_clicks(self):
        v = StatsView(('squad', 'players', 'clubs', 'leaders'), profiles=True)
        t = LS.add_line(LS.empty_line(), line('A'), 'won')
        players = [dict(row('A', t), mine=True), row('B', dict(t), club='b')]
        clubs = [dict(id='a', name='Alpha', color=(1, 1, 1), t=LS.club_line([t]), mine=True),
                 dict(id='b', name='Beta', color=(1, 1, 1), t=LS.club_line([t]), mine=False)]
        v.set_data(players, clubs)
        self.assertEqual([r['name'] for r in v.rows()], ['A'])                     # your squad only
        self.assertEqual(v.handle(v.row_rect(0).center), ('profile', 'A'))
        v.handle(v.tab_buttons['players'].center)
        self.assertEqual(len(v.rows()), 2)
        v.handle(v.club_button.center)                                             # Club: Alpha
        self.assertEqual([r['name'] for r in v.rows()], ['A'])
        v.handle(v.header_rects()['kills'].center)
        self.assertEqual(v.sorts['players'], ('kills', True))
        v.handle(v.header_rects()['kills'].center)
        self.assertEqual(v.sorts['players'], ('kills', False))
        v.handle(v.tab_buttons['clubs'].center)
        self.assertEqual({r['name'] for r in v.rows()}, {'Alpha', 'Beta'})


class TournamentStatsTests(unittest.TestCase):
    def test_results_keep_player_lines_and_add_up(self):
        from tournament import Tournament
        from simulation import World
        teams = [dict(id=f't{i}', name=f'T{i}', color='Red', members=[c.character_id for c in ROSTER[i*6:i*6+5]],
                      classes=['Assault']*5) for i in range(3)]
        t = Tournament.create('Cup', teams, [0], seed=2)
        fx = t.fixtures[0]
        world = World(fx['seed'], map_index=0, teams=[t.team(fx['left']), t.team(fx['right'])])
        while not world.round_over: world.step()
        t.record(0, world)
        lines = t.fixtures[0]['result']['stats']
        self.assertEqual([len(s) for s in lines], [5, 5])
        totals = t.player_totals()
        self.assertEqual(len(totals), 10)
        p = lines[0][0]
        self.assertEqual((totals[p['id']]['team'], totals[p['id']]['kills'], totals[p['id']]['matches']),
                         (fx['left'], p['kills'], 1))
        teams_t = t.team_totals()
        self.assertEqual(teams_t[fx['left']]['played'], 1)
        self.assertAlmostEqual(teams_t[fx['left']]['damage'], sum(x['damage'] for x in lines[0]), places=1)
        self.assertEqual(teams_t[fx['left']]['won']+teams_t[fx['left']]['drawn']+teams_t[fx['left']]['lost'], 1)
        t.fixtures[0]['result'].pop('stats')
        self.assertEqual(t.missing_stats(), 1)


class DeleteSaveTests(unittest.TestCase):
    def test_delete_moves_the_save_into_deleted(self):
        folder = Path(tempfile.mkdtemp())
        c = C.Career.create(ROSTER, [], 8, seed=1)
        c.path = C.new_path(folder)
        c.save()
        self.assertEqual(len(C.saves(folder)), 1)
        moved = C.delete_save(c.path)
        self.assertEqual(moved.parent, folder/C.DELETED_FOLDER)
        self.assertTrue(moved.is_file())
        self.assertFalse(c.path.exists())
        self.assertEqual(C.saves(folder), [])                                      # no longer listed
        other = folder/'notes.json'
        other.write_text('{}')
        with self.assertRaises(ValueError): C.delete_save(other)                    # only career saves
        with self.assertRaises(ValueError): C.delete_save(moved)                    # not twice
        self.assertTrue(other.exists())

    def test_the_saves_page_asks_before_deleting(self):
        import career_ui
        folder = Path(tempfile.mkdtemp())
        c = C.Career.create(ROSTER, [], 8, seed=1)
        c.path = C.new_path(folder)
        c.save()
        scr = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=ROSTER, teams=[], assignments=[None, None]))
        click = lambda rect: scr.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center), rect.center)
        click(scr.delete_rects[0])
        self.assertEqual(scr.confirm['kind'], 'delete')
        click(scr.confirm_cancel)
        self.assertTrue(c.path.exists())                                           # Cancel keeps it
        click(scr.delete_rects[0])
        click(scr.confirm_ok)
        self.assertFalse(c.path.exists())
        self.assertEqual(scr.save_list, [])


if __name__ == '__main__':
    unittest.main()
