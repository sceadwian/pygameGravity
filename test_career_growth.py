"""Career C4 (v0.57): growth from playing time and learning, the caps, decline for players who do not play, and
that prices, strength and matches use the grown players. Temporary folders only."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import json
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster, WEIGHTS
import career as C
from teams import TeamStore, draft_teams

ROSTER = load_roster()
BY = {c.character_id: c for c in ROSTER}


def career(seed=5):
    c = C.Career.create(ROSTER, [], 8, seed=seed)
    c.pick(c.clubs[0]['id'])
    return c


def played(c, cid, cls, matches):
    """Season totals as if the player played `matches` matches as `cls`."""
    for _ in range(matches):
        c.add_stats(dict(id=cid, kills=1, deaths=0, damage=100, taken=0, healing=50, blocked=0, shots=10, hits=5,
                         saves=0, seconds=60.0, rounds=1, survived=1, classes={cls: 1}), c.control, 'won')


class GrowthTests(unittest.TestCase):
    def test_a_full_season_grows_the_class_attributes(self):
        c = career()
        cid = next(x for x in c.squad(c.control) if all(BY[x].attributes[a] <= 85 for a in WEIGHTS['healer_fit']))
        played(c, cid, 'Healer', c.season_days)
        before_fee, before_fit = C.season_fee(c.people[cid]), c.people[cid].ratings['healer_fit']
        before_value = C.price_value(c.people[cid])
        changes = c.develop(1)
        points = round(C.GROWTH_BASE+C.GROWTH_LEARNING*BY[cid].attributes['learning']/99)
        self.assertEqual(sum(changes[cid].values()), points)
        self.assertTrue(set(changes[cid]) <= set(WEIGHTS['healer_fit']))
        self.assertEqual(changes[cid].get('empathy', 0), max(changes[cid].values()))     # the biggest weight
        self.assertEqual(c.growth(cid), changes[cid])
        for a, v in changes[cid].items():
            self.assertEqual(c.people[cid].attributes[a], BY[cid].attributes[a]+v)
        self.assertGreater(c.people[cid].ratings['healer_fit'], before_fit)
        if 'intelligence' in changes[cid]:                                 # a price attribute: the value rises
            self.assertGreater(C.price_value(c.people[cid]), before_value)  # (the fee is rounded to 1,000, so it
            self.assertGreaterEqual(C.season_fee(c.people[cid]), before_fee)  # may stay put for a small gain)
        self.assertEqual(c.data['last_growth']['changes'][cid], changes[cid])
        self.assertEqual(c.base[cid], BY[cid])                       # the roster character is untouched

    def test_half_a_season_grows_half_and_learning_speeds_it_up(self):
        c = career()
        mine = c.squad(c.control)
        slow = min(mine, key=lambda x: BY[x].attributes['learning'])
        fast = max(mine, key=lambda x: BY[x].attributes['learning'])
        half = next(x for x in mine if x not in (slow, fast))
        played(c, slow, 'Assault', c.season_days)
        played(c, fast, 'Assault', c.season_days)
        played(c, half, 'Assault', c.season_days//2)
        changes = c.develop(1)
        total = lambda x: sum(changes.get(x, {}).values())
        self.assertGreaterEqual(total(fast), total(slow))
        expect = round((C.GROWTH_BASE+C.GROWTH_LEARNING*BY[half].attributes['learning']/99)*(c.season_days//2)/c.season_days)
        self.assertEqual(total(half), expect)

    def test_caps(self):
        c = career()
        cid = c.squad(c.control)[0]
        weights = WEIGHTS['tank_fit']
        full = {a: min(C.GROWTH_CAP, 99-BY[cid].attributes[a]) for a in weights}   # every tank attribute full
        c.data['growth'][cid] = dict(full)
        c.refresh_people()
        self.assertEqual(c._grow(cid, weights, 5), {})                               # no room: the points are lost
        c.data['growth'][cid]['resilience'] = full['resilience']-1
        self.assertEqual(c._grow(cid, weights, 5), {'resilience': 1})                # one point of room left
        for a, v in c.growth(cid).items():
            self.assertLessEqual(v, C.GROWTH_CAP)
            self.assertLessEqual(BY[cid].attributes[a]+v, 99)
        top = next(ch for ch in ROSTER if ch.attributes['empathy'] >= 97)
        c.data['growth'].pop(top.character_id, None)
        delta = c._grow(top.character_id, WEIGHTS['healer_fit'], 6)
        self.assertLessEqual(BY[top.character_id].attributes['empathy']+delta.get('empathy', 0), 99)
        self.assertEqual(sum(delta.values()), 6)                                     # spilled to the next attributes

    def test_players_who_do_not_play_lose_growth(self):
        c = career()
        idle, little, free = c.squad(c.control)[5], c.squad(c.control)[6], c.data['free_agents'][0]
        for cid in (idle, little, free):
            c.data['growth'][cid] = {'aim': 0, 'composure': 3, 'focus': 1}
            c.data['growth'][cid].pop('aim')
        played(c, little, 'Assault', 1)                                              # under a quarter of the season
        c.refresh_people()
        changes = c.develop(1)
        self.assertEqual(changes[idle], {'composure': -2})                          # the largest gain first
        self.assertEqual(changes[little], {'composure': -1})
        self.assertEqual(changes[free], {'composure': -2})                          # free agents too
        self.assertEqual(c.growth(idle), {'composure': 1, 'focus': 1})
        c.develop(1)
        c.develop(1)
        self.assertEqual(c.growth(idle), {})                                         # never below the roster value
        self.assertNotIn(idle, c.data['growth'])
        self.assertEqual(c.people[idle], BY[idle])
        never = c.squad(c.control)[7]
        self.assertNotIn(never, c.develop(1))                                       # nothing to lose: no change

    def test_matches_and_camps_use_growth(self):
        c = career()
        cid = c.club(c.control)['members'][0]
        c.data['growth'][cid] = {'perception': 4}
        c.refresh_people()
        team = c.preset(c.control)
        self.assertEqual(team['boosts'], {cid: {'perception': 4}})
        players, _ = draft_teams(ROSTER, 1, [team, c.preset(c.clubs[1]['id'])])
        self.assertEqual(players[0].attributes['perception'], c.people[cid].attributes['perception'])
        self.assertEqual(players[0].ratings, c.people[cid].ratings)
        c.book_camp(cid, 'perception')
        self.assertEqual(c.preset(c.control, 0)['boosts'][cid], {'perception': 4+C.CAMP_BOOST})
        self.assertEqual(c.effective(cid, 0).attributes['perception'],
                         min(99, BY[cid].attributes['perception']+4+C.CAMP_BOOST))
        self.assertEqual(C.strength(c.people[cid]) >= C.strength(BY[cid]), True)

    def test_close_season_grows_and_saves(self):
        c = career(6)
        days = 0
        while True:
            for i in c.day_fixtures():
                fx = c.fixtures[i]
                if fx['result'] is None:
                    line = lambda x: dict(id=x, kills=0, deaths=0, damage=50, taken=0, healing=0, blocked=0, shots=1,
                                          hits=1, saves=0, seconds=60.0, rounds=1, survived=1, classes={'Assault': 1})
                    c.record(i, dict(winner=0, survivors=[1, 0], kills=[1, 0], damage=[1.0, 0.0], time=60.0, map_name='x',
                                     stats=[[line(x) for x in c.club(fx['left'])['members']],
                                            [line(x) for x in c.club(fx['right'])['members']]]))
            if c.matchday >= c.matchdays-1: break
            c.next_matchday()
        starter = c.club(c.control)['members'][0]
        c.close_season()
        self.assertTrue(c.growth(starter))
        self.assertEqual(c.data['last_growth']['season'], 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'career_x.json')
            c.save(path)
            again = C.Career.load(path, ROSTER)
            self.assertEqual(again.people[starter], c.people[starter])
            data = json.loads(path.read_text(encoding='utf-8'))
            del data['growth']
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(C.Career.load(path, ROSTER).data['growth'], {})

    def test_screens_show_growth(self):
        from menu import MainMenu
        from paint import Painter
        import career_ui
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
            c = cs.c
            c.pick(c.clubs[0]['id'])
            cid = c.squad(c.control)[0]
            played(c, cid, 'Sniper', c.season_days)
            c.develop(1)
            text = career_ui.growth_text(c, c.squad(c.control))
            self.assertIn(c.people[cid].name, text)
            self.assertTrue(text.startswith('Growth from season 1:'))
            cs.page = 'profile'
            cs.profile_id, cs.profile_from = cid, 'squad'
            cs.draw(Painter.for_window(screen))
            cs.page = 'squad'
            cs.draw(Painter.for_window(screen))
            self.assertFalse((folder/'tournament.json').exists())


if __name__ == '__main__':
    unittest.main()
