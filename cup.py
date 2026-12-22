"""v0.68: the I Am'nt Cup, a knockout cup alongside the league (the user's name for it).

Every club of the career (both leagues together) is drawn at random into a bracket of 8 or 16 places; with fewer
clubs than places some clubs get a bye (never two byes in one tie). Each cup round has a matchday of its own
between league matchdays ("cup days"), spread over the season, the last one before the final league matchday.
The last cup day holds the final and the match for third place, so the cup ends with places 1-4.

A cup tie is one match in the career's format and mode. A draw goes to one sudden-death round (a single round,
added to the same cup day); if that is drawn too, the side that did more damage in it goes through.
Money: tickets and a win bonus per cup match (no league share), CUP_ROUND_WIN for every tie won (not the
third-place match), and CUP_PRIZES for places 1-4, paid when the final and the third-place match are played.
Cup player lines are kept apart from the league's (data['cup_stats'][season]); the Cup MVP award comes from them.

Cup fixtures live in the career's fixture list (so playing, watching and background matches work as for league
fixtures) with tier CUP_TIER, so league tables never count them, and a `cup` dict: round, slot ('third' for the
third-place match) and decider (the sudden-death round)."""
import random

CUP_NAME = "I Am'nt Cup"
CUP_TIER = -1
CUP_PRIZES = (250_000, 150_000, 100_000, 60_000)       # 1st, 2nd, 3rd, 4th
CUP_ROUND_WIN = 20_000                                  # every tie won (byes and the third-place match not)
CUP_TICKETS, CUP_WIN = 7_500, 8_000                     # per cup match: tickets for both, a bonus for the winner
PLACES = ('Winners', 'Runners-up', 'Third', 'Fourth')


def bracket_size(clubs):
    return 8 if clubs <= 8 else 16 if clubs <= 16 else 32       # v1.4: 24 or 32 clubs: a bracket of 32


def cup_days(league_days, rounds):
    """After how many league matchdays each cup round is played: spread evenly, the last before the final league day."""
    out = []
    for k in range(rounds):
        p = max(1, round((k+1)*league_days/(rounds+1)))
        if out: p = max(p, out[-1]+1)
        out.append(min(p, league_days-1))
    return out


def round_name(clubs_left):
    return {2: 'Final', 4: 'Semi-finals', 8: 'Quarter-finals'}.get(clubs_left, f'Round of {clubs_left}')


def draw(club_ids, size, rng):
    """Round-one slots: every club once, None for a bye; byes go to different ties."""
    ids = list(club_ids)
    rng.shuffle(ids)
    ties = size//2
    byes = size-len(ids)
    if byes < 0 or byes > ties: raise ValueError('Too many or too few clubs for the cup.')
    bye_ties = set(rng.sample(range(ties), byes))
    slots, it = [], iter(ids)
    for t in range(ties):
        slots.append(next(it))
        slots.append(None if t in bye_ties else next(it))
    return slots


class CupMixin:
    """Career methods for the cup (Career inherits these)."""

    @property
    def cup(self):
        cup = self.data.get('cup')
        return cup if cup and cup.get('season') == self.data['season'] else None

    def plan_cup(self, league_days, rng):
        """At make_fixtures: the bracket and the cup days. Returns the cup days (after how many league days)."""
        ids = [c['id'] for c in self.clubs]
        size = bracket_size(len(ids))
        rounds = size.bit_length()-1
        after = cup_days(league_days, rounds)
        slots = [draw(ids, size, rng)]+[[None]*(size >> r) for r in range(1, rounds)]
        self.data['cup'] = dict(season=self.data['season'], size=size, rounds=rounds, after=after,
                                days=[a+k for k, a in enumerate(after)], slots=slots,
                                losers=[[None]*(size >> (r+1)) for r in range(rounds)],
                                final=None, third=None, places=None, seed=rng.randrange(1, 10**9))
        return after

    def cup_round_of_day(self, day=None):
        cup = self.cup
        day = self.matchday if day is None else day
        return cup['days'].index(day) if cup and day in cup['days'] else None

    def is_cup(self, fx):
        return bool(fx.get('cup'))

    def cup_round_name(self, r):
        cup = self.cup or self.data.get('cup')
        return round_name(cup['size'] >> r)

    def fixture_label(self, fx):
        """'Morfigo Floater League - League A' or "I Am'nt Cup - Semi-finals" (sudden death / third place)."""
        if not self.is_cup(fx): return self.league_name(fx.get('tier', 0))
        k = fx['cup']
        name = 'Third-place match' if k['slot'] == 'third' else self.cup_round_name(k['round'])
        return f'{CUP_NAME} - {name}' + (' - sudden death' if k.get('decider') else '')

    def _cup_fixture(self, day, left, right, r, slot, rng, decider=False, arena=None):
        from career import ARENAS
        fx = dict(matchday=day, left=left, right=right, seed=rng.randrange(1, 10**9),
                  arena=ARENAS[rng.randrange(len(ARENAS))] if arena is None else arena, result=None, tier=CUP_TIER,
                  cup=dict(round=r, slot=slot, decider=decider))
        self.data['fixtures'].append(fx)
        return fx

    def make_cup_round(self, r):
        """The fixtures of cup round r on its cup day (byes go straight through). Called when that day starts."""
        cup = self.cup
        if cup is None or any(self.is_cup(fx) and fx['cup']['round'] == r for fx in self.fixtures): return
        day = cup['days'][r]
        rng = random.Random(cup['seed']*13+r)
        slots = cup['slots'][r]
        for j in range(len(slots)//2):
            a, b = slots[2*j], slots[2*j+1]
            if a and b: self._cup_fixture(day, a, b, r, j, rng)
            elif a or b: cup['slots'][r+1][j] = a or b                    # a bye
        if r == cup['rounds']-1:
            a, b = cup['losers'][r-1]
            if a and b: self._cup_fixture(day, a, b, r, 'third', rng)

    def cup_income(self, fx, side):
        r = fx['result']
        parts = dict(tickets=CUP_TICKETS)
        if r['winner'] == side: parts['win'] = CUP_WIN
        return parts

    def cup_after(self, index):
        """After a cup fixture is recorded: a sudden-death round on a draw, else the winner goes through."""
        fx = self.fixtures[index]
        k, r = fx['cup'], fx['result']
        side = r['winner']
        if side is None and not k.get('decider'):
            rng = random.Random(fx['seed']*3+1)
            self._cup_fixture(fx['matchday'], fx['left'], fx['right'], k['round'], k['slot'], rng, decider=True,
                              arena=fx['arena'])
            return None
        if side is None: side = 0 if r['damage'][0] >= r['damage'][1] else 1      # drawn again: more damage
        cup = self.cup
        won, lost = (fx['left'], fx['right'])[side], (fx['left'], fx['right'])[1-side]
        rnd, slot = k['round'], k['slot']
        if slot == 'third': cup['third'] = [won, lost]
        else:
            self.pay(won, CUP_ROUND_WIN, 'cup', f'{CUP_NAME}: {self.cup_round_name(rnd)} won')
            if rnd == cup['rounds']-1: cup['final'] = [won, lost]
            else:
                cup['slots'][rnd+1][slot] = won
                cup['losers'][rnd][slot] = lost
        if cup['final'] and cup['third'] and not cup['places']:
            cup['places'] = cup['final']+cup['third']
            for place, club in enumerate(cup['places']):
                self.pay(club, CUP_PRIZES[place], 'cup', f'{CUP_NAME}: {PLACES[place].lower()}')
        return won

    def cup_ties(self, r):
        """Round r of the bracket for drawing: per tie dict(left, right, fixtures, winner, bye); the final round
        has the final first, then the third-place match."""
        cup = self.cup
        if cup is None: return []
        fixtures = [fx for fx in self.fixtures if self.is_cup(fx) and fx['cup']['round'] == r]
        out = []
        slots = cup['slots'][r]
        for j in range(len(slots)//2):
            a, b = slots[2*j], slots[2*j+1]
            fxs = [fx for fx in fixtures if fx['cup']['slot'] == j]
            out.append(dict(left=a, right=b, fixtures=fxs, bye=bool(a) != bool(b), winner=self.tie_winner(r, j)))
        if r == cup['rounds']-1:
            fxs = [fx for fx in fixtures if fx['cup']['slot'] == 'third']
            a, b = cup['losers'][r-1]
            out.append(dict(left=a, right=b, fixtures=fxs, bye=False, third=True,
                            winner=cup['third'][0] if cup['third'] else None))
        return out

    def tie_winner(self, r, j):
        cup = self.cup
        if r == cup['rounds']-1: return cup['final'][0] if cup['final'] else None
        return cup['slots'][r+1][j]

    def cup_status(self, club_id):
        """Where a club stands in this season's cup: a short text."""
        cup = self.cup
        if cup is None: return 'No cup this season.'
        if cup['places'] and club_id in cup['places']:
            return f'{PLACES[cup["places"].index(club_id)]} of the {CUP_NAME}.'
        last = cup['rounds']-1
        for r in range(cup['rounds']):
            for tie in self.cup_ties(r):
                if tie.get('third') or tie['bye'] or club_id not in (tie['left'], tie['right']): continue
                if tie['winner'] is None or tie['winner'] == club_id: continue
                if r == last: return 'Runners-up.'
                if r == last-1: return 'Semi-final lost: plays for third place.'
                return f'Out in the {self.cup_round_name(r).lower()}.'
        deepest = max((r for r in range(cup['rounds']) if club_id in cup['slots'][r]), default=0)
        return f'{"Through to" if deepest else "In"} the {self.cup_round_name(deepest).lower()}.'

    def add_cup_stats(self, line, club_id, outcome):
        season = self.data.setdefault('cup_stats', {}).setdefault(str(self.data['season']), {})
        from league_stats import empty_line, add_line
        t = season.setdefault(line['id'], empty_line())
        t['club'] = club_id
        add_line(t, line, outcome)

    def cup_history(self):
        return self.data.setdefault('cup_history', [])
