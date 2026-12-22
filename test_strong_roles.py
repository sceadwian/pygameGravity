"""v1.13: Hold, Advance and Flank stick to their spot, a Flanker's side, roles by class, and focus fire."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import json
import tempfile
import unittest
from pathlib import Path
import pygame as pg
from pygame import Vector2 as V
import focus as F
import roles as R
import tactics
import melee
import rifle
from characters import load_roster
from fighter_classes import apply_class
from simulation import World, Fighter, STEP
from teams import TeamStore
from team_builder import TeamBuilder, role_chip


def fighter(pos, team=0, cls='Assault', role='Free', state='anchored', **kw):
    f = Fighter(1+team, team, V(pos), short_name=f'T{team}{pos[0]}', character_id=f'T{team}{pos[0]}', wait=99,
                state=state, **kw)
    f.ratings = {k: 50 for k in ('slinger_fit', 'tank_fit', 'healer_fit', 'melee_fit', 'shock_fit', 'sniper_fit',
                                 'grenadier_fit', 'aim', 'grip', 'launch')}
    f.source_attributes = {'strength': 50}
    apply_class(f, cls)
    f.normal = V(1 if team == 0 else -1, 0)
    f.angle = 0 if team == 0 else 180
    f.role = role
    return f


def scene(*fighters):
    w = World()
    w.islands, w.damaged_terrain, w.fighters = [], {}, list(fighters)
    for f in fighters: f.home = R.home_spot(w, f.team, f.pos.y)
    return w


def think(w, f, *enemies):
    f.known_threats = list(enemies)
    f.think_timer = 0
    tactics.assess(w, f, STEP, observed=True)


class SpotTests(unittest.TestCase):
    def test_a_holder_fights_from_its_zone_and_heads_back_to_it(self):
        f, e = fighter((400, 300), role='Hold'), fighter((800, 300), team=1)
        w = scene(f, e)
        f.pos = R.home_spot(w, 0, 300)
        self.assertTrue(R.on_spot(w, f))
        think(w, f, e)
        self.assertTrue(f.hold_anchor)
        f.pos = V(w.width*.75, 300)
        e.pos = V(w.width*.75+300, 300)
        f.intent_since = -10
        think(w, f, e)
        self.assertFalse(f.hold_anchor)                                          # off its spot: goes back
        self.assertIn('home zone', f.reason)

    def test_leaves_only_when_badly_hurt_reloading_or_helping_close_by(self):
        f, e, pal = fighter((400, 300), role='Hold'), fighter((900, 300), team=1), fighter((480, 300))
        w = scene(f, e, pal)
        f.pos = R.home_spot(w, 0, 300)
        base = lambda: {'Engage': 30, 'Reposition': 20, 'Withdraw': 50, 'Regroup': 60, 'Cover teammate': 80, 'Reload safely': 75}
        s = base(); f.health = .5*f.max_health; pal.pos = f.pos+V(100, 0)
        tactics.role_preferences(w, f, s, [e], 'Hold', pal)
        self.assertEqual(s['Withdraw'], -100)                                    # hurt, but not badly
        self.assertGreater(s['Cover teammate'], s['Engage'])                     # close by: helps
        self.assertEqual(s['Reload safely'], 75)
        self.assertLess(s['Regroup'], s['Engage'])
        s = base(); f.health = .3*f.max_health; pal.pos = f.pos+V(600, 0)
        tactics.role_preferences(w, f, s, [e], 'Hold', pal)
        self.assertEqual((s['Withdraw'], s['Cover teammate']), (50, -100))       # badly hurt: may go; pal too far

    def test_escort_and_support_unchanged_numbers(self):
        self.assertEqual({k: (v['Escort'], v['Support']) for k, v in tactics.ROLE_WEIGHT.items()},
                         {'safety': (.8, 1.2), 'reload': (.8, 1.2), 'buddy': (.6, 1.2), 'other': (1.6, 1.5)})

    def test_hold_and_lanes_keep_their_job_longer_in_a_quiet_spell(self):
        free, hold = fighter((300, 300)), fighter((300, 400), role='Hold')
        w = scene(free, hold)
        w.time, w.last_attack = 40, 25
        self.assertEqual((tactics.hunting(w, free), tactics.hunting(w, hold)), (True, False))
        w.time = 50
        self.assertTrue(tactics.hunting(w, hold))                                # in the end it searches too (no stalls)


class ClassTests(unittest.TestCase):
    def test_advance_stops_where_the_class_fights(self):
        w = scene(*[fighter((100, 100+i*80), cls=c, role='Advance') for i, c in
                    enumerate(('Assault', 'Sniper', 'Grenadier', 'Healer'))])
        a, s, g, h = w.fighters
        x = lambda share: V(w.width*share, 300)
        self.assertEqual([R.on_spot(w, f, x(.45)) for f in (a, s, g)], [False, True, False])
        self.assertEqual([R.on_spot(w, f, x(.52)) for f in (a, s, g)], [False, True, True])
        self.assertTrue(R.on_spot(w, a, x(.65)))
        a.pos = x(.7)
        self.assertTrue(R.on_spot(w, h, a.pos-V(R.HEALER_BACK, 0)))              # just behind the front teammate
        self.assertFalse(R.on_spot(w, h, a.pos+V(150, 0)))

    def test_a_hold_melee_guards_its_zone(self):
        m, e = fighter((400, 300), cls='Melee', role='Hold'), fighter((700, 300), team=1)
        w = scene(m, e)
        m.pos = R.home_spot(w, 0, 300)
        m.known_threats = [e]
        e.pos = m.pos+V(w.width*R.HOLD_BAND+melee.GUARD_EDGE+60, 0)
        self.assertGreater(melee.LUNGE_RANGE, (e.pos-m.pos).length())
        self.assertEqual(melee.lunge_target(w, m)[0], None)
        m.role = 'Free'
        self.assertIs(melee.lunge_target(w, m)[0], e)

    def test_an_advancing_tank_leads_behind_its_shield(self):
        t, e = fighter((200, 300), cls='Tank', role='Advance'), fighter((900, 300), team=1)
        w = scene(t, e)
        think(w, t, e)
        self.assertTrue(t.shield_wanted)
        t.role = 'Free'
        think(w, t, e)
        self.assertFalse(t.shield_wanted)


class AdvanceTests(unittest.TestCase):
    def test_stops_to_fight_a_close_enemy_on_the_way_up(self):
        f, e = fighter((200, 300), role='Advance'), fighter((550, 300), team=1)
        w = scene(f, e)
        think(w, f, e)
        self.assertTrue(f.hold_anchor)
        self.assertIn('on the way up', f.reason)
        e.pos = V(900, 300)
        f.intent_since = -10
        think(w, f, e)
        self.assertFalse(f.hold_anchor)

    def test_a_melee_on_a_role_waits_longer_to_lunge_and_still_uses_its_power(self):
        import powers as PW
        from fighter_classes import LUNGE_COOLDOWN
        spent = {}
        for role in ('Free', 'Escort', 'Hold', 'Advance', 'Flank'):
            m, e = fighter((400, 300), cls='Melee', role=role), fighter((540, 300), team=1)
            w = scene(m, e)
            m.known_threats, m.health, m.power_charge = [e], .3*m.max_health, PW.CHARGE_TIME
            self.assertTrue(melee.try_lunge(w, m))
            self.assertEqual(m.lunge_timer, LUNGE_COOLDOWN)
            PW.blood_blade(w, m)
            self.assertGreater(m.blood, 0, role)
            melee.tick(m, .3)
            spent[role] = LUNGE_COOLDOWN-m.lunge_timer
            self.assertAlmostEqual(R.lunge_wait(m), LUNGE_COOLDOWN*R.lunge_pace(m)-.3)
        self.assertAlmostEqual(spent['Escort'], spent['Free'])
        for role in ('Hold', 'Advance', 'Flank'): self.assertAlmostEqual(spent[role], spent['Free']/R.ROLE_LUNGE)


class SideTests(unittest.TestCase):
    def lanes(self, *fs):
        w = scene(*fs)
        R.flank_lanes(w, 0)
        return [f.lane for f in fs if f.team == 0]

    def test_picked_sides_and_auto(self):
        top, low = fighter((20, 100), role='Flank'), fighter((20, 200), role='Flank')
        top.side = low.side = 'Bottom'
        self.assertEqual(self.lanes(top, low), [1, 1])                           # both where they were told
        top.side = 'Auto'
        self.assertEqual(self.lanes(top, low), [-1, 1])                          # Auto takes the other lane
        low.side = 'Auto'
        self.assertEqual(self.lanes(top, low), [-1, 1])                          # two on Auto split
        h = World().height
        foes = [fighter((900, h*.2), team=1), fighter((901, h*.8), team=1), fighter((902, h*.1), team=1)]
        self.assertEqual(self.lanes(top, *foes), [1])                            # fewer enemies at the bottom
        foes[2].pos.y = h*.5
        foes[1].role = 'Hold'
        self.assertEqual(self.lanes(low, *foes), [-1])                           # a Holder counts double
        foes[1].role = 'Free'
        low.pos.y = h*.9
        self.assertEqual(self.lanes(low, *foes), [1])                            # even: nearer its spawn


class FocusTests(unittest.TestCase):
    def test_rules(self):
        me = fighter((200, 300))
        a, b, h = fighter((600, 200), team=1), fighter((610, 300), team=1), fighter((620, 400), team=1, cls='Healer')
        w = scene(me, a, b, h)
        me.known_threats = [a, b, h]
        a.health, b.damage = 20, 90
        for rule, want in (('Off', None), ('Weakest', a), ('Healers', h), ('Dangerous', b)):
            w.focus_rule[0], w.focus_pick[0] = rule, None
            F.update(w)
            self.assertIs(F.of(w, 0), want)
        me.known_threats = [b]                                                   # out of sight is not picked
        w.focus_rule[0], w.focus_pick[0] = 'Weakest', None
        F.update(w)
        self.assertIs(F.of(w, 0), b)

    def test_order_beats_the_rule_and_ends_with_the_enemy(self):
        me, a, b = fighter((200, 300)), fighter((600, 200), team=1), fighter((610, 300), team=1)
        w = scene(me, a, b)
        me.known_threats, a.health, w.focus_rule[0] = [a, b], 20, 'Weakest'
        F.update(w)
        self.assertIs(F.order(w, 0, b), b)
        self.assertIs(F.of(w, 0), b)
        self.assertIsNone(F.order(w, 0, b))                                      # again: cleared
        self.assertIs(F.of(w, 0), a)
        F.order(w, 0, b)
        b.alive = False
        F.update(w)
        self.assertIs(F.of(w, 0), a)
        with self.assertRaises(ValueError): F.order(w, 0, me)
        with self.assertRaises(ValueError): F.order(w, 0, b)

    def test_medium_pull(self):
        me, near, far = fighter((200, 300)), fighter((500, 300), team=1), fighter((200, 700), team=1)
        w = scene(me, near, far)
        seen = lambda: [near, far]
        far.pos = me.pos+V(0, 420)
        visible = seen(); F.prefer(w, me, visible)
        self.assertIs(visible[0], near)                                          # no focus: as before
        w.focus_order[0] = far
        visible = seen(); F.prefer(w, me, visible)
        self.assertIs(visible[0], far)                                           # a little further: preferred
        far.pos = me.pos+V(0, 700)
        visible = seen(); F.prefer(w, me, visible)
        self.assertIs(visible[0], near)                                          # much further: not
        visible = [near]; F.prefer(w, me, visible)
        self.assertEqual(visible, [near])                                        # not in sight: normal target


class SavingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.roster = load_roster()
        self.path = Path(self.temp.name)/'presets.json'
        self.members = [c.character_id for c in self.roster[:5]]

    def test_store(self):
        store = TeamStore(self.path, self.roster)
        roles = ['Flank', 'Flank', 'Hold', 'Support', 'Hold']
        team = store.save('One', self.members, roles=roles)
        self.assertFalse({'sides', 'focus'} & set(team))                         # defaults are left out
        team = store.save('One', self.members, team['id'], roles=roles, sides=['Top', 'Auto', 'Bottom', 'Auto', 'Auto'],
                          focus='Healers')
        self.assertEqual((team['sides'], team['focus'], team['revision']), (['Top']+['Auto']*4, 'Healers', 1))
        self.assertEqual(store.save('Two', self.members, team['id'], roles=roles)['focus'], 'Healers')    # kept
        again = TeamStore(self.path, self.roster).get(team['id'])
        w = World(3, teams=[again, None])
        self.assertEqual((w.fighters[0].lane, w.fighters[1].lane, w.focus_rule), (-1, 1, ['Healers', 'Off']))
        data = json.loads(self.path.read_text(encoding='utf-8'))
        data['teams'][0]['focus'] = 'Everyone'
        self.path.write_text(json.dumps(data), encoding='utf-8')
        self.assertIn('focus rule', TeamStore(self.path, self.roster).error)

    def test_builder(self):
        pg.init()
        b = TeamBuilder(self.path, Path(self.temp.name)/'history.sqlite3')
        b.name = 'Sides'
        for cid in self.members: b.add_member(cid)
        b.roles = ['Flank', 'Hold', 'Hold', 'Hold', 'Hold']
        click = lambda pos, button=1: b.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=button, pos=pos), pos)
        click(role_chip(0).center, 3)
        self.assertEqual(b.side_list()[0], 'Top')
        click(b.buttons['focus'].center)
        self.assertEqual(b.focus_rule, 'Weakest')
        click(b.buttons['save'].center)
        saved = b.saved_draft()
        self.assertEqual((saved['sides'][0], saved['focus']), ('Top', 'Weakest'))
        click(role_chip(0).center, 3)
        with self.assertRaises(ValueError): b.saved_draft()                      # an unsaved side
        click(b.buttons['new'].center)
        self.assertEqual((b.sides, b.focus_rule), ({}, 'Off'))


class CareerTests(unittest.TestCase):
    def test_your_club_only(self):
        import career
        c = career.Career.create(load_roster(), [], 8, seed=4)
        c.data['control'] = c.clubs[0]['id']
        club, other = c.club(c.control), next(x for x in c.clubs if x['id'] != c.control)
        self.assertEqual(len(club['members']), 5)
        c.set_role(0, 'Flank')
        c.cycle_side(0)
        c.cycle_focus()
        other['focus'] = 'Weakest'
        self.assertEqual((c.preset(c.control)['sides'][0], c.preset(c.control)['focus']), ('Top', 'Weakest'))
        self.assertNotIn('focus', c.preset(other['id']))
        c.set_role(0, 'Hold')
        self.assertNotIn('Top', c.preset(c.control)['sides'])


if __name__ == '__main__':
    unittest.main()
