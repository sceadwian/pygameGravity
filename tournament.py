"""Tournament mode (v0.23): a league between saved teams, then a final between the top two.

Pure bookkeeping: the schedule, recorded results, the league table and the final. Matches are
played elsewhere (watched in the arena or simulated without drawing) and reported back here with
`record()`. State lives in tournament.json next to team_presets.json, so a tournament survives
closing the game.

Rules (agreed defaults, v0.23):
- League: every team meets every other team once (or twice with sides swapped in a double league).
- Points: win 3, draw 1, loss 0. Ties broken by survivor difference, then damage difference,
  then the head-to-head result, then name.
- Final: first and second place meet. A drawn final is replayed on the next seed (up to three
  times); after that the team with more damage in the last replay wins.
- Arenas rotate through the chosen list, one per match; seeds count up from the starting seed.
  In a single league the sides alternate so each team plays about half its matches on each side.
- v0.34: a tournament is played in single rounds (as before) or three-round matches. Three-round
  results store survivor points; the table's tiebreak is then point difference instead of survivor
  difference. Tournaments saved before v0.34 are single rounds.
"""
import copy
import itertools
import json
import uuid
from pathlib import Path
from teams import squad
from arena_maps import MAPS

POINTS = {'win': 3, 'draw': 1, 'loss': 0}
MAX_FINAL_REPLAYS = 3
MIN_TEAMS, MAX_TEAMS = 3, 8


def shared_players(a, b):
    """Players in both squads, bench included (v0.33)."""
    return sorted(set(squad(a)) & set(squad(b)))


def check_entrants(teams):
    """Problems that stop a tournament from starting (empty list: fine)."""
    problems = []
    if not MIN_TEAMS <= len(teams) <= MAX_TEAMS:
        problems.append(f'Pick {MIN_TEAMS} to {MAX_TEAMS} teams (you picked {len(teams)}).')
    for a, b in itertools.combinations(teams, 2):
        both = shared_players(a, b)
        if both:
            problems.append(f'{a["name"]} and {b["name"]} share players ({", ".join(both)}); they cannot meet.')
    return problems


def schedule(team_ids, double=False):
    """Round-robin pairings (left side, right side) in rounds, so every team plays in turn.
    Circle method; a bye slot is used for odd team counts."""
    ids = list(team_ids)
    if len(ids) % 2: ids.append(None)
    n = len(ids)
    fixtures = []
    lefts = {t: 0 for t in ids if t is not None}
    for rnd in range(n-1):
        for i in range(n//2):
            a, b = ids[i], ids[n-1-i]
            if a is None or b is None: continue
            # Whoever has started on the left less often takes the left side (ties alternate).
            if lefts[b] < lefts[a] or (lefts[a] == lefts[b] and (rnd+i) % 2): a, b = b, a
            lefts[a] += 1
            fixtures.append((a, b))
        ids = [ids[0]]+[ids[-1]]+ids[1:-1]
    if double:
        fixtures += [(b, a) for a, b in fixtures]
    return fixtures


class Tournament:
    def __init__(self, data):
        self.data = data

    # --- creation and persistence ------------------------------------------
    @classmethod
    def create(cls, name, teams, arenas, seed, double=False, match_format='single', mode='elimination'):
        problems = check_entrants(teams)
        if problems: raise ValueError(problems[0])
        if not arenas: raise ValueError('Pick at least one arena.')
        snapshot = {t['id']: copy.deepcopy(t) for t in teams}
        fixtures = []
        for i, (a, b) in enumerate(schedule([t['id'] for t in teams], double)):
            fixtures.append(dict(stage='league', left=a, right=b, arena=arenas[i % len(arenas)], seed=seed+i,
                                 result=None))
        if match_format not in ('single', 'three'): raise ValueError('Unknown match format.')
        if mode not in ('elimination', 'core'): raise ValueError('Unknown match mode.')
        return cls(dict(schema=1, id=uuid.uuid4().hex, name=name.strip() or 'Tournament', teams=snapshot,
                        order=[t['id'] for t in teams], arenas=list(arenas), seed=seed, double=double,
                        fixtures=fixtures, champion=None, format=match_format, mode=mode))

    @classmethod
    def load(cls, path):
        path = Path(path)
        if not path.exists(): return None
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('schema') != 1: raise ValueError('Unknown tournament file version.')
        return cls(data)

    def save(self, path):
        path = Path(path)
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, indent=2), encoding='utf-8')
        tmp.replace(path)

    # --- queries -------------------------------------------------------------
    @property
    def fixtures(self):
        return self.data['fixtures']

    def team(self, team_id):
        return self.data['teams'][team_id]

    def name_of(self, team_id):
        return self.team(team_id)['name']

    def next_index(self):
        """Index of the next unplayed fixture, adding the final (or a final replay) when due."""
        for i, fx in enumerate(self.fixtures):
            if fx['result'] is None: return i
        if self.data['champion'] is not None: return None
        finals = [fx for fx in self.fixtures if fx['stage'] == 'final']
        if not finals:
            first, second = [row['team'] for row in self.table()[:2]]
            self._add_final(first, second, 0)
        else:
            last = finals[-1]
            if last['result']['winner'] is None and len(finals) <= MAX_FINAL_REPLAYS:
                self._add_final(last['left'], last['right'], len(finals))
            else:
                self.data['champion'] = self._final_winner(last)
                return None
        return len(self.fixtures)-1

    def _add_final(self, first, second, replay):
        used = len(self.fixtures)
        arenas = self.data['arenas']
        # Top of the table starts on the left; a replay swaps sides.
        left, right = (first, second) if replay % 2 == 0 else (second, first)
        self.fixtures.append(dict(stage='final', replay=replay, left=left, right=right,
                                  arena=arenas[used % len(arenas)], seed=self.data['seed']+used, result=None))

    def _final_winner(self, fx):
        r = fx['result']
        if r['winner'] is not None: return r['winner']
        # Still level after the replays: more damage in the last replay wins.
        return fx['left'] if r['damage'][0] >= r['damage'][1] else fx['right']

    def league_done(self):
        return all(fx['result'] is not None for fx in self.fixtures if fx['stage'] == 'league')

    def finished(self):
        return self.data['champion'] is not None

    def progress(self):
        league = [fx for fx in self.fixtures if fx['stage'] == 'league']
        return sum(fx['result'] is not None for fx in league), len(league)

    # --- results -------------------------------------------------------------
    @property
    def format(self):
        return self.data.get('format', 'single')

    @property
    def mode(self):
        """v0.35: 'elimination' or 'core'; tournaments saved before v0.35 are Elimination."""
        return self.data.get('mode', 'elimination')

    def record(self, index, world, series=None):
        """Store a finished match. world.team_presets[0] must be the fixture's left team. A three-round
        match passes its finished series (v0.34); `world` is then its last round. v0.36: with a
        series, the fixture also keeps its match report (`result['report']`)."""
        fresh = self._record(index, world, series)
        if fresh:                                    # v0.66: each player's line, for the stats page
            from career import result_of
            try:
                self.fixtures[index]['result']['stats'] = result_of(world, series)['stats']
            except (ValueError, KeyError, AttributeError):
                pass
        if fresh and series is not None and series.rounds:
            import match_report
            from version import VERSION
            self.fixtures[index]['result']['report'] = match_report.build(series, VERSION)
        return fresh

    def _record(self, index, world, series=None):
        fx = self.fixtures[index]
        if fx['result'] is not None: return False      # rematches never overwrite a result
        if series is not None and series.format == 'three':
            return self._record_series(fx, series)
        if not world.round_over: raise ValueError('The match is not finished.')
        sides = [[f for f in world.fighters if f.team == s] for s in (0, 1)]
        fx['result'] = dict(
            winner=None if world.winner is None else (fx['left'], fx['right'])[world.winner],
            survivors=[sum(f.alive for f in fs) for fs in sides],
            kills=[sum(f.kills for f in fs) for fs in sides],
            damage=[round(sum(f.damage for f in fs), 1) for fs in sides],
            time=round(world.time, 2), map_name=world.map_name, result=world.result)
        if fx['stage'] == 'final' and fx['result']['winner'] is not None:
            self.data['champion'] = fx['result']['winner']
        return True

    def _record_series(self, fx, series):
        if not series.over(): raise ValueError('The match is not finished.')
        winner = series.winner()
        totals = [series.totals(s) for s in (0, 1)]
        fx['result'] = dict(
            winner=None if winner is None else (fx['left'], fx['right'])[winner],
            points=series.points(), survivors=[t['survivors'] for t in totals],
            kills=[t['kills'] for t in totals], damage=[round(t['damage'], 1) for t in totals],
            rounds=[dict(winner=r['winner'], points=r['points'], result=r['result'], time=r['time'],
                         lineups=r['lineups']) for r in series.rounds],
            time=round(sum(r['time'] for r in series.rounds), 2), map_name=MAPS[fx['arena']][0],
            result='DRAW' if winner is None else 'WIN')
        if fx['stage'] == 'final' and winner is not None:
            self.data['champion'] = fx['result']['winner']
        return True

    def player_totals(self):
        """v0.66: {player id: totals line with 'team'} over every played match that kept player lines (from v0.66)."""
        from league_stats import empty_line, add_line
        out = {}
        for fx in self.fixtures:
            r = fx['result']
            if r is None or not r.get('stats'): continue
            for side, tid in enumerate((fx['left'], fx['right'])):
                outcome = 'drawn' if r['winner'] is None else ('won' if r['winner'] == tid else 'lost')
                for line in r['stats'][side]:
                    t = out.setdefault(line['id'], empty_line())
                    add_line(t, line, outcome)
                    t['team'] = tid
        return out

    def team_totals(self):
        """v0.66: {team id: totals} with played/won/drawn/lost over all played matches, the final included."""
        from league_stats import empty_line, add_line
        out = {tid: dict(empty_line(), played=0) for tid in self.data['order']}
        for fx in self.fixtures:
            r = fx['result']
            if r is None: continue
            for side, tid in enumerate((fx['left'], fx['right'])):
                t = out.setdefault(tid, dict(empty_line(), played=0))
                t['played'] += 1
                t['drawn' if r['winner'] is None else ('won' if r['winner'] == tid else 'lost')] += 1
                for line in (r.get('stats') or [[], []])[side]: add_line(t, dict(line, matches=0, won=0, drawn=0, lost=0))
        return out

    def missing_stats(self):
        """Played matches without player lines (played before v0.66)."""
        return sum(fx['result'] is not None and not fx['result'].get('stats') for fx in self.fixtures)

    def table(self):
        """League standings, best first: dicts with team, played, won, drawn, lost, points, sdiff, ddiff."""
        rows = {tid: dict(team=tid, played=0, won=0, drawn=0, lost=0, points=0, sdiff=0, ddiff=0.0)
                for tid in self.data['order']}
        for fx in self.fixtures:
            r = fx['result']
            if fx['stage'] != 'league' or r is None: continue
            for side, tid in enumerate((fx['left'], fx['right'])):
                row = rows[tid]
                row['played'] += 1
                outcome = 'draw' if r['winner'] is None else ('win' if r['winner'] == tid else 'loss')
                row[{'win': 'won', 'draw': 'drawn', 'loss': 'lost'}[outcome]] += 1
                row['points'] += POINTS[outcome]
                diff = r.get('points', r['survivors'])     # v0.34: point difference in three-round play
                row['sdiff'] += diff[side]-diff[1-side]
                row['ddiff'] += r['damage'][side]-r['damage'][1-side]
        def head_to_head(a, b):
            score = 0
            for fx in self.fixtures:
                r = fx['result']
                if fx['stage'] == 'league' and r and {fx['left'], fx['right']} == {a, b} and r['winner']:
                    score += 1 if r['winner'] == a else -1
            return score
        ordered = sorted(rows.values(), key=lambda row: (-row['points'], -row['sdiff'], -row['ddiff'],
                                                          self.name_of(row['team']).casefold()))
        # Head-to-head settles pairs still level on points, survivor and damage difference.
        for i in range(len(ordered)-1):
            a, b = ordered[i], ordered[i+1]
            if (a['points'], a['sdiff'], round(a['ddiff'], 1)) == (b['points'], b['sdiff'], round(b['ddiff'], 1)) \
                    and head_to_head(b['team'], a['team']) > 0:
                ordered[i], ordered[i+1] = b, a
        return ordered
