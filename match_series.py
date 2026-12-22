"""Match formats (v0.34, Stage 5b): a single round (the game as before) or three rounds scored by
survivor points.

Rules agreed 2026-12-05:
- Three rounds are always all played. Every round starts at full health on a fresh copy of the map.
- Survivor points: the round winner scores one point per fighter it has left (1-5); the loser scores
  0; a drawn round is 0-0. More points wins the match; equal points is a draw.
- Substitutions only between rounds: a substitute takes a starter's slot (and its role); the starter
  goes to the bench. Random sides have no bench.
- Sides stay as they are (left team stays left) so colours and names never move.

Pure bookkeeping: worlds are created and stepped elsewhere; finished ones are passed to `record()`.
"""
import copy
import uuid
from teams import preset_bench, preset_classes
from core_mode import ELIMINATION, normal as normal_mode

SINGLE, THREE = 'single', 'three'
FORMATS = (SINGLE, THREE)
LABELS = {SINGLE: 'Single round', THREE: 'Three rounds'}
ROUNDS = {SINGLE: 1, THREE: 3}
ROUND_SEED_STEP = 10007     # later rounds get their own seed, far from the next match's seed


def round_seed(seed, index):
    """Round 1 keeps the match seed, so a single round replays exactly as before."""
    return seed+ROUND_SEED_STEP*index


def round_points(world):
    """Survivor points for a finished round: [left, right]."""
    if world.winner is None: return [0, 0]
    alive = sum(f.alive and f.team == world.winner for f in world.fighters)
    return [alive, 0] if world.winner == 0 else [0, alive]


def substitute(team, slot, bench_index):
    """A copy of `team` with bench player `bench_index` starting in `slot` and the starter on the bench.
    Classes travel with the players; the role stays with the slot; an Escort guarding the starter
    now guards the substitute."""
    team = copy.deepcopy(team)
    bench, bench_classes = preset_bench(team)
    classes = preset_classes(team)
    if not 0 <= slot < 5 or not 0 <= bench_index < len(bench): raise ValueError('No such player to swap.')
    out, sub = team['members'][slot], bench[bench_index]
    team['members'][slot], bench[bench_index] = sub, out
    classes[slot], bench_classes[bench_index] = bench_classes[bench_index], classes[slot]
    team['classes'], team['bench'], team['bench_classes'] = classes, bench, bench_classes
    if team.get('partners'):
        team['partners'] = [sub if p == out else p for p in team['partners']]
    return team


def core_moments(history, shortest=2.0):
    """Core holder changes without the flicker: a holder counts once it keeps the Core `shortest` seconds
    (or the round ends first). Each item: t, holder (0, 1, 'contested' or None)."""
    out = []
    for i, h in enumerate(history):
        end = history[i+1]['t'] if i+1 < len(history) else None
        if end is not None and end-h['t'] < shortest: continue
        if out and out[-1]['holder'] == h['holder']: continue
        out.append(dict(t=h['t'], holder=h['holder']))
    return out[:40]


def match_points_after(world):
    """Match points after a finished round of a series ([left, right]); None outside a series."""
    info = getattr(world, 'series', None)
    if not info or not world.round_over: return None
    before = info.get('points') or [0, 0]
    now = round_points(world)
    return [before[0]+now[0], before[1]+now[1]]


def fighter_line(f):
    return dict(id=f.character_id, name=f.name, short=f.short_name, cls=f.fighter_class, kills=f.kills,
                damage=round(f.damage, 1), healing=round(f.healing_done, 1), blocked=round(f.damage_blocked, 1),
                shots=f.shots, hits=f.hits, alive=f.alive,
                # v0.53 career player profiles: damage taken, heal saves, and when the player went down (seconds).
                taken=round(getattr(f, 'damage_taken', 0), 1), saves=getattr(f, 'heal_saves', 0),
                died_at=round(getattr(f, 'died_at', 0), 2))


class Series:
    def __init__(self, fmt, seed, map_index, teams, mode=ELIMINATION):
        if fmt not in FORMATS: fmt = SINGLE
        self.mode = normal_mode(mode)      # v0.35: 'elimination' or 'core', the same in every round
        self.id = uuid.uuid4().hex[:12]
        self.format, self.seed, self.map_index = fmt, seed, map_index
        self.start_teams = [copy.deepcopy(t) for t in teams]   # as picked; a rematch starts from these
        self.teams = [copy.deepcopy(t) for t in teams]     # current lineups; substitutions change these
        self.rounds = []

    # --- progress -------------------------------------------------------------
    @property
    def total(self):
        return ROUNDS[self.format]

    @property
    def current(self):
        """1-based number of the round being played (or about to be)."""
        return min(len(self.rounds)+1, self.total)

    def over(self):
        return len(self.rounds) >= self.total

    def info(self, index=None):
        """What a world of this series carries for telemetry and history."""
        index = len(self.rounds) if index is None else index
        # v0.36: points before this round, so a finished round knows the match score after it.
        points = [sum(r['points'][s] for r in self.rounds[:index]) for s in (0, 1)]
        return dict(id=self.id, format=self.format, round=index+1, rounds=self.total, mode=self.mode, points=points)

    def world_args(self):
        """Seed, teams and draft seed for the next round. The draft seed stays the match seed, so a
        random side keeps the same players in every round."""
        return round_seed(self.seed, len(self.rounds)), copy.deepcopy(self.teams), self.seed

    # --- results --------------------------------------------------------------
    def record(self, world):
        if self.over(): raise ValueError('All rounds are played.')
        if not world.round_over: raise ValueError('The round is not finished.')
        points = round_points(world)
        self.rounds.append(dict(
            round=len(self.rounds)+1, seed=world.seed, winner=world.winner, result=world.result,
            time=round(world.time, 2), points=points, core=[round(c, 2) for c in getattr(world, 'core_control', (0, 0))],
            survivors=[sum(f.alive and f.team == s for f in world.fighters) for s in (0, 1)],
            fighters=[[fighter_line(f) for f in world.fighters if f.team == s] for s in (0, 1)],
            lineups=[[f.character_id for f in world.fighters if f.team == s] for s in (0, 1)],
            # v0.36 match report: eliminations, team calls, order changes and Core holder changes.
            kills=list(getattr(world, 'kill_log', ())), calls=list(getattr(world, 'call_history', ())),
            orders=list(getattr(world, 'order_history', ())),
            core_history=core_moments(getattr(world, 'core_history', ()))))
        return points

    def points(self):
        return [sum(r['points'][s] for r in self.rounds) for s in (0, 1)]

    def winner(self):
        """Side that won the match, or None for a draw (or while rounds remain)."""
        if not self.over(): return None
        if self.format == SINGLE: return self.rounds[0]['winner']
        a, b = self.points()
        return None if a == b else (0 if a > b else 1)

    def totals(self, side):
        lines = [f for r in self.rounds for f in r['fighters'][side]]
        shots = sum(f['shots'] for f in lines)
        return dict(survivors=sum(r['survivors'][side] for r in self.rounds),
                    points=self.points()[side], kills=sum(f['kills'] for f in lines),
                    damage=sum(f['damage'] for f in lines),
                    accuracy=100*sum(f['hits'] for f in lines)/shots if shots else 0,
                    healing=sum(f['healing'] for f in lines), blocked=sum(f['blocked'] for f in lines),
                    core=sum(r.get('core', (0, 0))[side] for r in self.rounds))

    def players(self, side):
        """Each player's summed line over the rounds they played, in first-appearance order."""
        out = {}
        for r in self.rounds:
            for f in r['fighters'][side]:
                p = out.setdefault(f['id'], dict(f, rounds=0, kills=0, damage=0., healing=0., blocked=0.,
                                                  shots=0, hits=0, survived=0))
                p['rounds'] += 1
                p['survived'] += f['alive']
                for key in ('kills', 'damage', 'healing', 'blocked', 'shots', 'hits'): p[key] += f[key]
                p['cls'] = f['cls']
        return list(out.values())
