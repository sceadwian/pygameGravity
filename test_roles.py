"""v0.28 team roles (Stage 3a): saved per player, Free plays exactly as before, and Hold / Advance /
Support change where fighters go. v0.29 (3b) adds Flank lanes and crossfire, and Escort partners."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import json
import random
import tempfile
import unittest
from pathlib import Path
import pygame as pg
import roles as R
from characters import load_roster
from simulation import World
from teams import TeamStore
from team_builder import TeamBuilder, role_chip, class_chip

CLASSES = ['Assault', 'Assault', 'Assault', 'Healer', 'Tank']
ROLES = ['Advance', 'Advance', 'Hold', 'Support', 'Hold']


def matchup(seed, roles_a=None):
    ids = [c.character_id for c in random.Random(seed).sample(load_roster(extra_path=False), 10)]
    a = dict(id='A', name='A', members=ids[:5], classes=CLASSES, revision=1)
    if roles_a is not None: a['roles'] = roles_a
    return [a, dict(id='B', name='B', members=ids[5:], classes=CLASSES, revision=1)]


class RoleStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.roster = load_roster()
        self.path = Path(self.temp.name)/'presets.json'
        self.store = TeamStore(self.path, self.roster)
        self.members = [c.character_id for c in self.roster[:5]]

    def tearDown(self):
        self.temp.cleanup()

    def test_roles_saved_without_new_revision(self):
        team = self.store.save('Line', self.members)
        self.assertNotIn('roles', team)
        self.assertEqual(R.preset_roles(team), ['Free']*5)
        again = self.store.save('Line', self.members, team['id'], roles=ROLES)
        self.assertEqual((again['roles'], again['revision']), (ROLES, 1))
        self.assertEqual(TeamStore(self.path, self.roster).get(team['id'])['roles'], ROLES)
        kept = self.store.save('Line', self.members, team['id'])          # left out: kept
        self.assertEqual(kept['roles'], ROLES)
        swapped = self.members[1:]+[self.roster[5].character_id]           # new members: not carried over
        self.assertNotIn('roles', self.store.save('Line', swapped, team['id']))

    def test_bad_roles_refused(self):
        with self.assertRaises(ValueError): self.store.save('A', self.members, roles=['Hold']*4)
        with self.assertRaises(ValueError): self.store.save('A', self.members, roles=['Sniper']*5)
        self.assertEqual(self.store.teams, [])
        self.path.write_text(json.dumps(dict(schema=1, teams=[dict(
            id='x', name='X', members=self.members, revision=1, roles=['Goalie']*5)])), encoding='utf-8')
        self.assertIn('role list', TeamStore(self.path, self.roster).error)

    def test_builder_role_chip_auto_roles_and_save(self):
        pg.init()
        builder = TeamBuilder(self.path, Path(self.temp.name)/'history.sqlite3')
        builder.name = 'Chips'
        for cid in self.members: builder.add_member(cid)
        self.assertEqual(builder.roles, ['Free']*5)
        click = lambda pos: builder.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos), pos)
        click(role_chip(0).center)
        self.assertEqual((builder.roles[0], len(builder.members)), ('Hold', 5))   # chip click keeps the player
        self.assertFalse(role_chip(0).colliderect(class_chip(0)))
        builder.classes = CLASSES[:]
        click(builder.buttons['auto_roles'].center)
        self.assertEqual(builder.roles, R.auto_roles(CLASSES))
        self.assertEqual(builder.partners[2], self.members[3])                  # the Escort guards the Healer
        click(builder.buttons['save'].center)
        saved = builder.store.get(builder.team_id)
        self.assertEqual((saved['roles'], saved['partners'][2]), (R.auto_roles(CLASSES), self.members[3]))
        right = lambda pos: builder.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=3, pos=pos), pos)
        right(role_chip(2).center)                                              # right-click: next partner
        self.assertEqual(builder.partners[2], self.members[4])
        with self.assertRaises(ValueError): builder.saved_draft()                # unsaved partner change
        builder.remove_member(4)                                                 # partner leaves: re-homed
        self.assertEqual(builder.partners[2], self.members[3])
        builder.cycle_role(2)
        self.assertEqual((builder.roles[2], builder.partners[2]), ('Support', None))
        self.assertEqual(len(builder.roles), 4)

    def test_escort_partners_saved_and_checked(self):
        roles = ['Escort', 'Advance', 'Hold', 'Support', 'Hold']
        team = self.store.save('Pairs', self.members, classes=CLASSES, roles=roles)
        self.assertEqual(team['partners'], [self.members[3], None, None, None, None])   # default: the Healer
        team = self.store.save('Pairs', self.members, team['id'], CLASSES, roles=roles,
                               partners=[self.members[1], None, None, None, None])
        self.assertEqual((team['partners'][0], team['revision']), (self.members[1], 1))
        self.assertEqual(self.store.save('Pairs', self.members, team['id'], CLASSES)['partners'][0], self.members[1])
        with self.assertRaises(ValueError):                                      # guarding itself
            self.store.save('Pairs', self.members, team['id'], CLASSES, roles=roles,
                            partners=[self.members[0], None, None, None, None])
        self.assertNotIn('partners', self.store.save('Pairs', self.members, team['id'], CLASSES, roles=['Hold']*5))
        self.path.write_text(json.dumps(dict(schema=1, teams=[dict(
            id='x', name='X', members=self.members, revision=1, roles=roles, partners=['nobody']+[None]*4)])),
            encoding='utf-8')
        self.assertIn('escort partners', TeamStore(self.path, self.roster).error)


class RoleRuleTests(unittest.TestCase):
    def test_auto_roles_and_warnings(self):
        self.assertEqual(R.auto_roles(CLASSES), ['Advance', 'Flank', 'Escort', 'Support', 'Hold'])
        self.assertEqual(R.auto_roles(['Assault']*5), ['Advance', 'Flank', 'Advance', 'Hold', 'Hold'])
        self.assertEqual(R.auto_roles(['Tank', 'Tank', 'Healer', 'Assault', 'Assault']),
                         ['Hold', 'Escort', 'Support', 'Advance', 'Flank'])
        self.assertEqual(R.warnings(['Free']*5, CLASSES), [])
        self.assertTrue(any('Everyone holds' in w for w in R.warnings(['Hold']*5, CLASSES)))
        self.assertTrue(any('No one holds' in w for w in R.warnings(['Advance']*5, CLASSES)))
        self.assertTrue(any('Healer on Advance' in w for w in R.warnings(['Hold', 'Hold', 'Hold', 'Advance', 'Hold'], CLASSES)))
        auto = R.auto_roles(CLASSES)
        self.assertEqual(R.warnings(auto, CLASSES, [None, None, 3, None, None]), [])
        self.assertTrue(any('guard each other' in w for w in
                            R.warnings(['Escort', 'Escort', 'Hold', 'Advance', 'Hold'], CLASSES, [1, 0, None, None, None])))
        self.assertTrue(any('Three or more Flankers' in w for w in R.warnings(['Flank']*3+['Hold']*2, CLASSES)))
        self.assertTrue(any('follows an Advancer' in w for w in
                            R.warnings(['Escort', 'Advance', 'Hold', 'Support', 'Hold'], CLASSES, [1, None, None, None, None])))


class RoleMatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.init()

    def test_free_roles_play_exactly_as_before(self):
        worlds = [World(5, map_index=1, teams=matchup(5)), World(5, map_index=1, teams=matchup(5, ['Free']*5))]
        for _ in range(120*20):
            for w in worlds: w.step()
        a, b = [[(tuple(f.pos), f.health, f.shots, f.intention) for f in w.fighters] for w in worlds]
        self.assertEqual(a, b)
        self.assertEqual([f.role for f in worlds[1].fighters], ['Free']*10)

    def test_holders_stay_in_their_zone_more(self):
        """Same players and seeds (pooled, since single matches vary a lot): Holders spend clearly more
        time in their home zone than the same fighters as Free. Reasons start with the role."""
        zone = {'roles': [0, 0], 'free': [0, 0]}
        reasons = set()
        for seed in range(4):
            for label, roles in (('roles', ROLES), ('free', None)):
                w = World(seed, map_index=seed, teams=matchup(seed, roles))
                for tick in range(120*60):
                    w.step()
                    if w.round_over: break
                    if tick % 12 or w.time < 6: continue
                    for i in (2, 4):
                        f = w.fighters[i]
                        if f.alive: zone[label][0] += R.in_zone(w, f); zone[label][1] += 1
                    if roles: reasons |= {f.reason.split(':')[0] for f in w.fighters[:5] if f.alive}
        share = {k: v[0]/v[1] for k, v in zone.items()}
        self.assertGreater(share['roles'], share['free']+.1, share)
        self.assertTrue({'Hold', 'Advance', 'Support'} <= reasons, reasons)

    def test_anchor_preferences_follow_the_role(self):
        """Scoring two anchors, one forward and one back: Advance likes the forward one more than a Free
        fighter does, Support likes it less, and Hold prefers the one inside its zone."""
        from tactics import destination_score
        w = World(3, map_index=0, teams=matchup(3, ROLES))
        for _ in range(120*8): w.step()
        f = next(p for p in w.fighters[:5] if p.alive)
        for p in w.fighters[:5]: p.pos.x = min(p.pos.x, w.width*.45)     # v1.13: the front line stays behind `front`
        back, front = pg.Vector2(w.width*.2, f.pos.y), pg.Vector2(w.width*.6, f.pos.y)
        def lean(role):
            f.role = role
            return destination_score(w, f, front, 300)-destination_score(w, f, back, 300)
        f.intention = 'Engage'
        if not f.known_threats: f.known_threats = [p for p in w.fighters[5:] if p.alive][:1]
        free = lean('Free')
        self.assertGreater(lean('Advance'), free+50)
        self.assertLess(lean('Support'), free)
        f.home = R.home_spot(w, 0, f.pos.y)
        inside, outside = pg.Vector2(w.width*R.HOLD_LINE, f.pos.y), pg.Vector2(w.width*.7, f.pos.y)
        f.role = 'Hold'
        hold = destination_score(w, f, inside, 300)-destination_score(w, f, outside, 300)
        f.role = 'Free'
        self.assertGreater(hold, destination_score(w, f, inside, 300)-destination_score(w, f, outside, 300)+150)

    def test_escorts_stay_near_and_flankers_keep_their_lane(self):
        """Pooled over seeds (single matches vary a lot): an Escort spends clearly more time near its
        partner, and a Flanker more time in its lane, than the same fighters as Free."""
        from tactics import escort_gap
        roles = ['Advance', 'Flank', 'Escort', 'Support', 'Hold']
        near = {'roles': [0, 0], 'free': [0, 0]}
        lane = {'roles': [0, 0], 'free': [0, 0]}
        # v0.32: 8 seeds, not 4. With personality the 4-seed lane gap fell to +5 points by chance (a Flanker
        # dying early leaves few samples); over 24 seeds it is +17 (31% vs 14%).
        # v1.1.0: 16 seeds (0-7 and 10-17; seeds 8-9 would ask for arena 9-10 here). With the v1.1.0 powers seeds 0-7
        # gave the Escort +3 points by chance; over seeds 0-7, 10-17 and 20-27 it measured +10.9 (flank lane +12.7).
        for seed in list(range(8))+list(range(10, 18)):
            for label in ('roles', 'free'):
                w = World(seed, map_index=seed % 10+1, teams=matchup(seed, roles if label == 'roles' else None))
                w.call_mode = [0, 0]      # v0.30: roles alone here; the team call has its own tests
                fl, esc, partner = w.fighters[1], w.fighters[2], w.fighters[3]
                fl.lane = fl.lane or (-1 if fl.pos.y < w.height/2 else 1)     # the same lane, measured for Free
                for tick in range(120*60):
                    w.step()
                    if w.round_over: break
                    if tick % 12 or w.time < 6: continue
                    if esc.alive and partner.alive:
                        near[label][0] += (esc.pos-partner.pos).length() <= 1.5*escort_gap(w, esc); near[label][1] += 1
                    if fl.alive: lane[label][0] += R.in_lane(w, fl); lane[label][1] += 1
        share = lambda d: {k: v[0]/max(1, v[1]) for k, v in d.items()}
        # v0.61: the Escort margin is +5 points, not +10. Over 24 seeds it measured +9.5 (v0.60) and +10.8
        # (v0.61), but an 8-seed window ranges from 0 to +20 on either version; v0.61 seeds 0-7 give +6.4.
        self.assertGreater(share(near)['roles'], share(near)['free']+.05, share(near))
        self.assertGreater(share(lane)['roles'], share(lane)['free']+.1, share(lane))

    def test_flank_prefers_its_lane_and_crossfire(self):
        """Flankers spread over both lanes; a point in the lane beats one outside it, and a point that sees
        the enemy from the side beats one on the team's own line."""
        from tactics import role_position
        roles = ['Flank', 'Flank', 'Hold', 'Support', 'Hold']
        w = World(4, map_index=2, teams=matchup(4, roles))
        a, b = w.fighters[0], w.fighters[1]
        self.assertEqual(sorted((a.lane, b.lane)), [-1, 1])
        top = a if a.lane < 0 else b
        x = w.width*(R.FLANK_NEAR+R.FLANK_FAR)/2
        inside, outside = pg.Vector2(x, w.height*.1), pg.Vector2(x, w.height*.5)
        self.assertGreater(role_position(w, top, inside), role_position(w, top, outside)+100)
        enemy = pg.Vector2(w.width*.8, w.height*.5)
        for p in w.fighters[2:5]: p.pos = pg.Vector2(w.width*.2, w.height*.5)
        top.radio_allies = w.fighters[2:5]
        side_on = pg.Vector2(w.width*.8, w.height*.12)       # straight above the enemy: 90 degrees off the team's line
        in_line = pg.Vector2(w.width*.55, w.height*.12)
        self.assertGreater(R.crossfire(top, side_on, [enemy], top.radio_allies), .9)
        self.assertGreater(role_position(w, top, side_on, [enemy], 'Flank')-role_position(w, top, side_on, None, 'Flank'), 45)     # v1.13: 50 at weight 3 (was 120 at 1.2)

    def test_escort_keeps_its_partner_and_plays_free_when_partner_is_down(self):
        from tactics import role_position, escort_gap
        roles = ['Escort', 'Advance', 'Hold', 'Support', 'Hold']
        w = World(6, map_index=3, teams=matchup(6, roles))
        esc = w.fighters[0]
        self.assertIs(esc.partner, w.fighters[3])                 # the Healer, by default
        self.assertTrue(all(f.partner is None for f in w.fighters[1:]))
        gap = escort_gap(w, esc)
        near = esc.partner.pos+pg.Vector2(gap, 0)
        far = esc.partner.pos+pg.Vector2(gap+400, 0)
        self.assertGreater(role_position(w, esc, near), role_position(w, esc, far)+300)
        esc.partner.alive = False
        self.assertEqual(R.active_role(esc), 'Free')
        self.assertEqual(role_position(w, esc, far), 0)

if __name__ == '__main__': unittest.main()
