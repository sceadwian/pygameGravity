"""Career C6 (v0.59): pair familiarity: growth from matches together, fading apart, presets carry it, and the
match rules add nothing without it. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import json
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster
import career as C
import chemistry as CH
from teams import TeamStore, draft_teams
import tactics

ROSTER = load_roster()
BY = {c.character_id: c for c in ROSTER}


def career(seed=5):
    c = C.Career.create(ROSTER, [], 8, seed=seed)
    c.pick(c.clubs[0]['id'])
    return c


def line(cid):
    return dict(id=cid, kills=0, deaths=0, damage=50, taken=0, healing=0, blocked=0, shots=1, hits=1, saves=0,
                seconds=60.0, rounds=1, survived=1, classes={'Assault': 1})


def play_day(c):
    for i in c.day_fixtures():
        fx = c.fixtures[i]
        if fx['result'] is None:
            c.record(i, dict(winner=0, survivors=[1, 0], kills=[1, 0], damage=[1.0, 0.0], time=60.0, map_name='x',
                             stats=[[line(x) for x in c.club(fx['left'])['members']],
                                    [line(x) for x in c.club(fx['right'])['members']]]))


class FamiliarityTests(unittest.TestCase):
    def test_pairs_grow_by_playing_together(self):
        c = career()
        five, bench = c.club(c.control)['members'], c.club(c.control)['bench']
        play_day(c)
        a, b = five[0], five[1]
        self.assertEqual(c.familiar(a, b), C.FAM_STEP)
        self.assertEqual(c.familiar(b, a), C.FAM_STEP)
        self.assertEqual(c.familiar(a, bench[0]), 0)                       # the bench did not play
        other = c.club(c.clubs[1]['id'])['members'][0]
        self.assertEqual(c.familiar(a, other), 0)                          # never across clubs
        for _ in range(30): c.play_together(five)
        self.assertEqual(c.familiar(a, b), 1.0)                            # capped
        self.assertEqual(c.chemistry(c.control, a), 1.0)
        self.assertAlmostEqual(c.chemistry(c.control, bench[0]), 0.0)
        self.assertEqual([p for p, _ in c.best_partners(a)], sorted(five[1:])[:3])     # ties: by id
        c.play_together([a, five[4]])
        self.assertEqual(c.best_partners(a, 1), [(five[4], 1.0)])
        self.assertTrue(all(k == 1.0 for _, k in c.best_partners(a)))
        self.assertEqual(round(1/C.FAM_STEP), 20)                         # full after about 20 matches

    def test_pairs_apart_fade_at_season_end(self):
        c = career()
        a, b, d = c.club(c.control)['members'][:3]
        c.familiarity[CH.pair(a, b)] = .6
        c.familiarity[CH.pair(a, d)] = .2
        c.data['together'] = {CH.pair(a, b): 1}
        c.fade_familiarity(1)
        self.assertEqual(c.familiar(a, b), .6)                             # played together this season
        self.assertNotIn(CH.pair(a, d), c.familiarity)                     # .2 - .25: gone
        c.fade_familiarity(2)
        self.assertAlmostEqual(c.familiar(a, b), .35)

    def test_bond_attribute_is_fixed_per_pair(self):
        ids = [ch.character_id for ch in ROSTER[:30]]
        seen = set()
        for x in ids:
            for y in ids:
                if x < y:
                    self.assertEqual(CH.bond_attribute(x, y), CH.bond_attribute(y, x))
                    self.assertIn(CH.bond_attribute(x, y), CH.BOND_ATTRIBUTES)
                    seen.add(CH.bond_attribute(x, y))
        self.assertEqual(seen, set(CH.BOND_ATTRIBUTES))                   # all three occur

    def test_match_boost_from_the_most_familiar_starter(self):
        c = career()
        club = c.club(c.control)
        five, bench = club['members'], club['bench']
        a, b, d = five[0], five[1], five[2]
        c.familiarity[CH.pair(a, b)] = 1.0
        c.familiarity[CH.pair(a, d)] = .5
        c.familiarity[CH.pair(bench[0], d)] = .3
        outsider = c.club(c.clubs[1]['id'])['members'][0]
        c.familiarity[CH.pair(five[3], outsider)] = 1.0                    # not on the pitch: no boost
        team = c.preset(c.control)
        boosts = team.get('boosts', {})
        self.assertEqual(boosts[a], {CH.bond_attribute(a, b): CH.BOND_MAX})   # one attribute only, from the best partner
        self.assertEqual(boosts[b], {CH.bond_attribute(a, b): CH.BOND_MAX})
        self.assertEqual(boosts[d], {CH.bond_attribute(a, d): round(CH.BOND_MAX*.5)})
        self.assertEqual(boosts[bench[0]], {CH.bond_attribute(bench[0], d): round(CH.BOND_MAX*.3)})
        self.assertNotIn(five[3], boosts)
        self.assertNotIn('familiarity', team)                              # matches see boosts only
        c.data['growth'][a] = {CH.bond_attribute(a, b): 2}                 # stacks with growth
        c.refresh_people()
        self.assertEqual(c.preset(c.control)['boosts'][a][CH.bond_attribute(a, b)], 2+CH.BOND_MAX)
        players, _ = draft_teams(ROSTER, 1, [c.preset(c.control), c.preset(c.clubs[1]['id'])])
        attr = CH.bond_attribute(a, b)
        self.assertEqual(players[0].attributes[attr], min(99, BY[a].attributes[attr]+2+CH.BOND_MAX))
        self.assertEqual(c.bond_boost(five[4], five), {})                  # strangers: nothing

    def test_match_code_has_no_familiarity_rules(self):
        import rifle, simulation
        for module in (tactics, rifle, simulation):
            text = Path(module.__file__).read_text(encoding='utf-8')
            self.assertNotIn('familiar', text)
            self.assertNotIn('chemistry', text)

    def test_season_save_and_screens(self):
        from menu import MainMenu
        from paint import Painter
        c = career()
        while True:
            play_day(c)
            if c.matchday >= c.matchdays-1: break
            c.next_matchday()
        a, b = c.club(c.control)['members'][:2]
        together = sum(c.control in (fx['left'], fx['right']) for fx in c.fixtures)     # v0.68: cup ties count too
        self.assertAlmostEqual(c.familiar(a, b), min(1, C.FAM_STEP*together))
        c.close_season()
        self.assertAlmostEqual(c.familiar(a, b), min(1, C.FAM_STEP*together))   # together: no fade
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'career_x.json')
            c.save(path)
            again = C.Career.load(path, ROSTER)
            self.assertEqual(again.familiarity, c.familiarity)
            data = json.loads(path.read_text(encoding='utf-8'))
            del data['familiarity'], data['together']
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(C.Career.load(path, ROSTER).familiarity, {})
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            TeamStore(folder/'team_presets.json', ROSTER)
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'team_presets.json')
            cs = menu.career
            self.addCleanup(cs.runner.stop)
            cs.runner.add = lambda *a, **k: None
            cs.tiers, cs.clubs = 1, 8
            cs.create(seed=4)
            cs.c.pick(cs.c.clubs[0]['id'])
            cs.c.play_together(cs.c.club(cs.c.control)['members'])
            cs.page = 'squad'
            cs.draw(Painter.for_window(screen))
            cs.open_profile(cs.c.club(cs.c.control)['members'][0])
            cs.draw(Painter.for_window(screen))
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
