"""v1.2: the spotlight under the career league table (spotlight.py, career_ui). Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import random
import unittest
import pygame as pg
from characters import load_roster
import career as C
import spotlight as SPOT

ROSTER = load_roster()


def line(cid, rng, cls='Assault'):
    deaths = int(rng.random() < .5)
    return dict(id=cid, kills=rng.randint(0, 3), deaths=deaths, damage=rng.uniform(50, 400), taken=50,
                healing=rng.uniform(0, 300) if cls == 'Healer' else 0, blocked=rng.uniform(0, 200) if cls == 'Tank' else 0,
                shots=10, hits=5, saves=rng.randint(0, 2) if cls == 'Healer' else 0, seconds=rng.uniform(60, 120),
                rounds=3, survived=rng.randint(0, 3), classes={cls: 1})


def result(c, fx, rng):
    sides = [c.club(fx['left']), c.club(fx['right'])]
    return dict(winner=0, survivors=[1, 0], kills=[1, 1], damage=[1.0, 0.0], time=60.0, map_name='x',
                played=[s['members'] for s in sides],
                stats=[[line(x, rng, cls) for x, cls in zip(s['members'], s['classes'])] for s in sides])


def play_day(c, rng):
    for i in c.day_fixtures():
        if c.fixtures[i]['result'] is None: c.record(i, result(c, c.fixtures[i], rng))


def career(seed=3):
    c = C.Career.create(ROSTER, [], tiers=2, seed=seed, injuries=False)
    c.pick(c.clubs[0]['id'])
    return c


def league_a(c):
    return {x['id'] for x in c.clubs if c.tier_of(x['id']) == 0}


class SpotlightTests(unittest.TestCase):
    def test_nothing_before_the_first_match(self):
        c = career()
        self.assertIsNone(SPOT.build(c, league_a(c), 'League A'))

    def test_a_new_angle_every_matchday_and_no_rookies_in_season_one(self):
        c, rng = career(), random.Random(1)
        seen = []
        for _ in range(7):
            play_day(c, rng)
            c.next_matchday()
            spot = SPOT.build(c, league_a(c), 'League A')
            seen.append(spot['theme'])
            self.assertLessEqual(len(spot['rows']), SPOT.SHOWN)
            values = [r['value'] for r in spot['rows']]
            self.assertEqual(values, sorted(values, reverse=True))
            self.assertTrue(all(c.tier_of(r['club']) == 0 for r in spot['rows']))    # the league on show only
            self.assertIn('Season 1 so far, League A', spot['note'])
        self.assertNotIn('rookies', seen)
        self.assertEqual(seen[:5], ['damage', 'healing', 'kd', 'blocking', 'survival'][1:]+['damage'])
        self.assertEqual(len(set(seen)), 5)
        self.assertEqual(seen[0], seen[5])                                          # and it repeats

    def test_rates_need_half_the_matches(self):
        c, rng = career(), random.Random(2)
        for _ in range(4):
            play_day(c, rng)
            c.next_matchday()
        lines = c.data['stats']['1']
        star = c.club(c.clubs[0]['id'])['bench'][0]                                 # never played
        lines[star] = dict(lines[next(iter(lines))], matches=1, damage=10**6, seconds=60, club=c.clubs[0]['id'])
        c.data['matchday'] = SPOT.cycle(c, 1).index('damage')
        spot = SPOT.build(c, league_a(c), 'League A')
        self.assertEqual(spot['theme'], 'damage')
        self.assertNotIn(star, [r['id'] for r in spot['rows']])
        self.assertTrue(all(r['extra'].endswith('%') for r in spot['rows']))      # vs own class

    def test_rookies_from_season_two_across_both_leagues_and_last_season_in_the_preseason(self):
        c, rng = career(), random.Random(3)
        while True:
            play_day(c, rng)
            if c.matchday >= c.matchdays-1: break
            c.next_matchday()
        c.close_season()
        spot = SPOT.build(c, league_a(c), 'League A')                           # pre-season: last season, final
        self.assertIn('Season 1 final', spot['note'])
        while len(c.squad(c.control)) < C.SQUAD_MIN and c.cheapest_affordable(c.control):
            c.sign(c.control, c.cheapest_affordable(c.control).character_id, 1)
        c.start_season()
        self.assertEqual(SPOT.season_shown(c), (1, True))                        # nothing played yet in season 2
        self.assertIn('rookies', SPOT.cycle(c, 2))
        for _ in range(2):
            play_day(c, rng)
            c.next_matchday()
        now, before = c.data['stats']['2'], c.data['stats']['1']
        rookie = max((k for k in now if c.tier_of(now[k]['club']) == 1), key=lambda k: C.contribution(now[k]))
        before.pop(rookie, None)                                                   # a League B player new this season
        c.data['matchday'] = SPOT.cycle(c, 2).index('rookies')
        spot = SPOT.build(c, league_a(c), 'League A')
        self.assertEqual(spot['theme'], 'rookies')
        self.assertIn('both leagues', spot['note'])
        self.assertIn(rookie, [r['id'] for r in spot['rows']])                     # rookies from League B show too
        self.assertTrue(all(r['id'] not in before for r in spot['rows']))
        self.assertTrue(all(' of ' in r['extra'] for r in spot['rows']))

    def test_hub_draws_it_and_a_row_opens_the_profile(self):
        import tempfile
        import types
        import career_ui
        from paint import Painter
        pg.init()
        screen = pg.display.set_mode((1440, 860))
        c, rng = career(), random.Random(4)
        for _ in range(2):
            play_day(c, rng)
            c.next_matchday()
        with tempfile.TemporaryDirectory() as folder:
            cs = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=ROSTER, teams=[], assignments=[None, None]))
            self.addCleanup(cs.runner.stop)
            cs.runner.add = lambda *a, **k: None
            cs.c, cs.page = c, 'hub'
            cs.draw(Painter.for_window(screen))
            self.assertEqual(len(cs.spot_rows), SPOT.SHOWN)
            cid, rect = cs.spot_rows[0]
            self.assertGreater(rect.top, 196+8*career_ui.ROW)                       # under the table
            self.assertLess(rect.bottom+4*34, 760)                                   # inside the panel
            cs.handle_hub(rect.center)
            self.assertEqual((cs.page, cs.profile_id), ('profile', cid))


if __name__ == '__main__':
    unittest.main()
