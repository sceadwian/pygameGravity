"""v0.65: an empty-squads career start (every club builds its squad from free agents with EMPTY_CASH, at the usual
prices; v0.65.2: a draft you take part in, one pick a round in a new random order), and roles for every career club (Auto roles
from the classes unless you set your own on the squad page)."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import unittest
import career as C
from career_ui import class_balance
from characters import load_roster
from fighter_classes import best_fit
from roles import auto_roles

ROSTER = load_roster()          # v1.2: the full roster (16 clubs x 9 players is more than the master's 123)


def empty_league(seed=11, pick=True):
    c = C.Career.create(ROSTER, [], tiers=2, seed=seed, start='empty')
    if pick: c.pick(c.clubs[3]['id'])          # v0.65.2: picking your club opens the draft
    return c


def draft_six(c):
    """Take a Tank, a Healer, then the strongest affordable players on your turns until six; then stop."""
    agents = lambda: [c.people[x] for x in c.data['free_agents']]
    while c.drafting:
        assert c.draft_turn() == c.control
        have = {best_fit(c.people[x]) for x in c.squad(c.control)}
        need = next((k for k in ('Tank', 'Healer') if k not in have), None)
        if len(c.squad(c.control)) >= C.SQUAD_MIN:
            c.draft_pass(done=True)
            continue
        # v1.3.1: the book characters spread prices wider, so spend no more than an even share of what is left.
        cap = min(150_000, c.club(c.control)['cash']//(C.SQUAD_MIN-len(c.squad(c.control))))
        pool = ([a for a in agents() if C.season_fee(a) <= cap and (need is None or best_fit(a) == need)]
                or [a for a in agents() if C.season_fee(a) <= cap] or agents())
        c.draft_pick(max(pool, key=C.strength).character_id, 1)


class EmptyStartTests(unittest.TestCase):
    def test_every_club_starts_empty_with_the_building_money(self):
        c = empty_league(pick=False)
        self.assertEqual(c.phase, 'preseason')
        # v1.4: enough free agents for every squad plus FA_START; the rest arrive season by season
        self.assertEqual(len(c.data['free_agents']), 16*(C.STARTERS+C.BENCH)+C.FA_START)
        self.assertEqual(len(c.data['free_agents'])+len(c.data['waiting']), len(ROSTER))
        self.assertFalse(c.contracts)
        self.assertEqual(len(c.clubs), 16)
        for club in c.clubs:
            self.assertEqual(club['members'], [])
            self.assertEqual(club['cash'], C.EMPTY_CASH)
            self.assertEqual(club['source'], 'new')
        self.assertEqual(sum(club['tier'] for club in c.clubs), 8)          # 8 in each league
        self.assertTrue(c.empty_start)
        self.assertIsNone(c.draft)
        self.assertEqual(c.club_strength(c.clubs[0]['id'], c.people), 0.0)

    def test_the_same_clubs_as_a_drafted_start_just_without_players(self):
        preset = dict(id='p1', name='Mine', color='Lime', trim='Light', pattern='band',
                      members=[ch.character_id for ch in ROSTER[:5]], classes=['Assault']*5, roles=['Hold']*5)
        empty = C.Career.create(ROSTER, [preset], tiers=2, seed=3, start='empty')
        full = C.Career.create(ROSTER, [preset], tiers=2, seed=3)
        kit = lambda c: [(x['id'], x['name'], x['color'], x['trim'], x['pattern'], x['source']) for x in c.clubs]
        self.assertEqual(kit(empty), kit(full))                         # your saved team keeps its name and kit
        self.assertIn('Mine', [club['name'] for club in empty.clubs])
        for club in empty.clubs:
            self.assertEqual((club['members'], club['bench'], club['classes']), ([], [], []))
            self.assertNotIn('roles', club)
        self.assertEqual(len(empty.data['free_agents'])+len(empty.data['waiting']), len(ROSTER))  # its players too

    def test_picking_your_club_opens_the_draft_and_waits_for_your_turn(self):
        c = empty_league()
        self.assertTrue(c.drafting)
        self.assertEqual(c.draft_turn(), c.control)
        d = c.draft
        ahead = d['order'].index(c.control)
        self.assertEqual(len(d['log']), ahead)                  # the clubs before you in round 1 have picked
        self.assertTrue(all(e['club'] != c.control for e in d['log']))
        ch = c.people[c.data['free_agents'][0]]
        other = next(x['id'] for x in c.clubs if x['id'] != c.control)
        self.assertIsNone(c.can_sign(c.control, ch, 1))         # your turn: you may sign
        with self.assertRaises(ValueError): c.start_season()    # not while the draft is on

    def test_prices_are_the_usual_season_fees_paid_at_signing(self):
        c = empty_league()
        ch = c.people[c.data['free_agents'][0]]
        for seasons in C.CONTRACT_SEASONS:
            self.assertEqual(c.signing_cost(ch, seasons), (C.season_fee(ch, seasons),)*2)
        before = c.club(c.control)['cash']
        c.draft_pick(ch.character_id, 2)
        self.assertEqual(c.club(c.control)['cash'], before-C.season_fee(ch, 2))
        self.assertEqual(c.committed(c.control), 0)        # season 1 is paid at signing, not covered by the league

    def test_one_pick_a_turn_and_others_pick_between_your_turns(self):
        c = empty_league()
        first = c.data['free_agents'][0]
        made = c.draft_pick(first, 1)
        self.assertTrue(made)                                   # computer clubs picked after you
        self.assertEqual(c.draft_turn(), c.control)             # ... up to your next turn
        self.assertEqual(c.draft['round'], 2)
        self.assertEqual(c.can_sign(c.control, c.people[c.data['free_agents'][0]], 1) is None, True)
        with self.assertRaises(ValueError): c.draft_pick(first, 1)     # gone already

    def test_computer_clubs_draft_balanced_squads_within_their_money(self):
        c = empty_league()
        draft_six(c)
        self.assertFalse(c.drafting)
        done = c.start_season()
        self.assertEqual(c.phase, 'season')
        self.assertTrue(c.fixtures)
        self.assertFalse(c.empty_start)
        self.assertEqual(len(c.squad(c.control)), C.SQUAD_MIN)
        for club in c.clubs:
            if club['id'] == c.control: continue
            self.assertEqual(len(c.squad(club['id'])), C.EMPTY_TARGET)
            self.assertIn('Tank', club['classes'])
            self.assertIn('Healer', club['classes'])
            self.assertGreaterEqual(club['cash'], 0)
            starters = [C.strength(c.people[x]) for x in club['members']]
            self.assertGreaterEqual(min(starters), max([C.strength(c.people[x]) for x in club['bench']] or [0]))
        self.assertEqual(sum(done['signed'].values()), 15*C.EMPTY_TARGET)

    def test_the_draft_order_is_random_and_new_every_round(self):
        c = empty_league()
        draft_six(c)
        rounds = c.draft['rounds']
        self.assertGreaterEqual(len(rounds), C.EMPTY_TARGET)
        everyone = sorted(club['id'] for club in c.clubs)
        for order in rounds: self.assertEqual(sorted(order), everyone)          # you are in every round
        self.assertEqual(len({tuple(order) for order in rounds}), len(rounds))  # every round its own order
        self.assertGreater(len({order.index(c.control) for order in rounds}), 1)   # your turn moves
        firsts = {C.Career.create(ROSTER, [], tiers=2, seed=seed, start='empty') for seed in (1, 2, 3)}
        orders = set()
        for other in firsts:
            other.pick(other.clubs[0]['id'])
            orders.add(other.name_of(other.draft['rounds'][0][0]))
        self.assertGreater(len(orders), 1)                                      # and differs between leagues

    def test_passing_skips_a_turn_and_done_ends_your_part(self):
        c = empty_league()
        c.draft_pass()
        self.assertEqual(c.draft_turn(), c.control)             # back next round
        self.assertEqual(len(c.squad(c.control)), 0)
        c.draft_pass(done=True)
        self.assertFalse(c.drafting)                            # the others finished without you
        with self.assertRaises(ValueError): c.start_season()    # you can still afford players: sign six first
        for cid in sorted(c.data['free_agents'], key=lambda x: C.season_fee(c.people[x]))[:C.SQUAD_MIN]:
            c.sign(c.control, cid, 1)                           # after the draft the market is open
        c.start_season()
        self.assertEqual(len(c.squad(c.control)), C.SQUAD_MIN)

    def test_a_league_whose_draft_never_began_still_drafts(self):
        c = empty_league(pick=False)
        signed = c.cpu_draft()
        self.assertEqual(sum(signed.values()), 16*C.EMPTY_TARGET)

    def test_the_drafted_start_is_unchanged(self):
        c = C.Career.create(ROSTER, [], tiers=2, seed=11)
        self.assertEqual(c.phase, 'season')
        self.assertTrue(all(len(club['members']) == C.STARTERS for club in c.clubs))
        self.assertFalse(c.empty_start)
        self.assertIsNone(c.draft)


class CareerRoleTests(unittest.TestCase):
    def test_every_club_plays_auto_roles_unless_you_set_your_own(self):
        c = C.Career.create(ROSTER, [], tiers=2, seed=11)
        c.pick(c.clubs[0]['id'])
        for club in c.clubs:
            self.assertEqual(c.preset(club['id'])['roles'], auto_roles(club['classes']))
        c.set_role(2, 'Flank')
        roles = c.roles_of(c.control)
        self.assertEqual(roles[2], 'Flank')
        self.assertEqual(c.preset(c.control)['roles'], roles)

    def test_a_lineup_change_returns_to_auto_roles(self):
        c = C.Career.create(ROSTER, [], tiers=2, seed=11)
        mine = c.clubs[0]['id']
        c.pick(mine)
        c.set_role(0, 'Advance')
        club = c.club(mine)
        gone = club['members'][0]
        c._leave(club, gone)
        self.assertNotIn('roles', club)

    def test_class_balance_warning(self):
        self.assertEqual(class_balance(['Tank', 'Healer', 'Assault']), '')
        self.assertIn('Healer', class_balance(['Tank', 'Assault']))
        self.assertIn('Tank and no Healer', class_balance(['Assault']))


if __name__ == '__main__':
    unittest.main()
