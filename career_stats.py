"""Persistent per-character run observations, keyed by immutable IDs."""
import json
import sqlite3
from dataclasses import asdict
from contextlib import contextmanager
from engine_mark import engine_of
from match_series import match_points_after

COLUMNS = '''run TEXT, character_id TEXT, name TEXT, version TEXT, arena TEXT,
                seed INTEGER, complete INTEGER, seconds REAL, manual INTEGER,
                shots INTEGER, hits INTEGER, kills INTEGER, damage REAL, died INTEGER,
                launches INTEGER, catches INTEGER, ratings TEXT, settings TEXT'''


@contextmanager
def database(path):
    db = sqlite3.connect(path)
    try:
        with db:
            yield db
    finally:
        db.close()


class CareerStore:
    def __init__(self, path):
        self.path = path
        with database(path) as db:
            db.execute(f'CREATE TABLE IF NOT EXISTS observations ({COLUMNS}, PRIMARY KEY(run, character_id))')

    def update(self, run, world, version, manual_ids):
        rows = world_rows(run, world, version, manual_ids)
        with database(self.path) as db:
            db.executemany('INSERT OR REPLACE INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)


def world_rows(run, world, version, manual_ids):
    """One record per fighter for a round, in COLUMNS order."""
    engine = engine_of(world)      # v1.6: the fighting rules this round was played with
    return [(run, f.character_id, f.name, version, world.map_name, world.seed,
             int(world.round_over), min(world.time, f.died_at) if not f.alive else world.time,
             int(f.character_id in manual_ids), f.shots, f.hits, f.kills, f.damage,
             int(not f.alive), f.launches, f.catches, json.dumps(f.ratings),
             json.dumps({'mentalities': world.mentalities, 'team': f.team, 'engine': engine,
                         'physics': asdict(world.settings), 'result': world.result,
                         'any_manual_play': bool(manual_ids),
                         'orders': dict(mentalities=world.mentalities, spacing=world.spacing, support=world.support),
                         'order_history': world.order_history, 'tactical': f.tactical,
                         'fighter_class': f.fighter_class, 'random_classes': world.random_classes,
                         'weapon': f.weapon, 'healing_done': f.healing_done,
                         'healing_received': f.healing_received, 'heal_pool_max': f.heal_pool_max,
                         'damage_blocked': f.damage_blocked, 'shield_breaks': f.shield_breaks,
                         'shield_time': f.shield_time, 'shield_max': f.shield_max, 'mass': f.mass,
                         # v0.20 class telemetry
                         'damage_taken': f.damage_taken, 'intention_time': f.intention_time,
                         'kills_by_class': f.kills_by_class, 'shots_blocked': f.shots_blocked,
                         'healing_self': f.healing_self, 'medkit_regenerated': f.medkit_regenerated,
                         'beam_time': f.beam_time, 'heal_saves': f.heal_saves, 'heal_pool_end': f.heal_pool,
                         'shield_lockout_time': f.shield_lockout_time, 'blocked_for_ward': f.blocked_for_ward,
                         'braced_bumps': f.braced_bumps,
                         # v0.22.1 medkit restocking
                         'restock_time': f.restock_time, 'restock_still_time': f.restock_still_time,
                         'restocks': f.restocks,
                         # v0.31 roles and team call (call numbers are the fighter's team's)
                         'role': f.role, 'call_mode': world.call_mode[f.team], 'personality': world.personality,
                         'series': world.series,
                         # v0.36: match points after this round (three-round matches count once in team records)
                         'match_points': match_points_after(world),
                         # v0.35 match mode; Core time per fighter and team control (Core only)
                         'mode': world.mode, 'core_time': f.core_time,
                         # v0.38 Sniper: hits from beyond the rifle's reach
                         'long_hits': f.long_hits,
                         # v0.39 Grenadier: grenades that went off, enemies hurt, damage to own team
                         'blasts': f.blasts, 'blast_hits': f.blast_hits, 'friendly_damage': f.friendly_damage,
                         # v0.40 Melee: lunges, blade strikes, strikes that hurt / met a shield, blade damage
                         'lunges': f.lunges, 'strikes': f.strikes, 'strike_hits': f.strike_hits,
                         'strikes_blocked': f.strikes_blocked, 'strike_damage': f.strike_damage,
                         # v0.41 Shock: arcs fired / hit, jolts given and enemy seconds taken; jolts taken (any class)
                         'arcs': f.arcs, 'arc_hits': f.arc_hits, 'jolts': f.jolts, 'jolt_time': f.jolt_time,
                         'times_jolted': f.times_jolted, 'jolted_time': f.jolted_time,
                         # v0.42 Slinger: slugs fired / hit, enemies pried off anchors; times pried (any class)
                         'slugs': f.slugs, 'slug_hits': f.slug_hits, 'knock_offs': f.knock_offs,
                         'times_knocked': f.times_knocked,
                         # v0.42.1: drifting enemies staggered, Healer beams cut; medkit HP lost to slugs (any Healer)
                         'grab_blocks': f.grab_blocks, 'beam_cuts': f.beam_cuts, 'slams': f.slams, 'medkit_spilled': f.medkit_spilled,
                         'core_control': world.core_control[f.team],
                         'call_seconds': world.call_seconds[f.team], 'call_losses': world.call_losses[f.team],
                         'call_changes': sum(c['team'] == f.team for c in world.call_history),
                         **team_context(world, f.team),
                         'source_attributes': f.source_attributes})) for f in world.fighters]


def team_context(world, side):
    preset = world.team_presets[side]
    opponent = world.team_presets[1-side]
    return dict(team_id=preset['id'] if preset else None,
                team_name=preset['name'] if preset else 'Random draft',
                team_revision=preset.get('revision') if preset else None,     # career clubs have none
                team_roster=[f.character_id for f in world.fighters if f.team == side],
                team_classes=[f.fighter_class for f in world.fighters if f.team == side],
                team_roles=[f.role for f in world.fighters if f.team == side],
                opponent_name=opponent['name'] if opponent else 'Random draft',
                winner=world.winner)


def career_report(path, version=None, arena=None, include_partial=False, include_manual=False, character_id=None,
                  engine='current', source='both'):
    from telemetry_trends import read_records, scope_line, select, older_note
    records = read_records(path, engine, source)
    rows = [r for r in select(records, version, arena, include_partial, True, character_id)
            if include_manual or not r['manual']]
    lines = ['CHARACTER HISTORY — '+('all runs' if include_partial else 'completed rounds only')+
             (' / includes manual play' if include_manual else ' / AI-only observations'),
             scope_line(engine, source),
             f'Version: {version or "all versions"} | Map: {arena or "all maps"}',
             'ID        Name                   Runs  Minutes Shots/m Hit%  K/min Death% Dmg/min Launch/m Catch%']
    people = {}
    for r in rows: people.setdefault(r['character_id'], []).append(r)
    for cid, data in sorted(people.items()):
        name, runs = max(r['name'] for r in data), len(data)
        seconds, shots, hits, kills, damage, deaths, launches, catches = (
            sum(r[k] for r in data) for k in ('seconds', 'shots', 'hits', 'kills', 'damage', 'died', 'launches', 'catches'))
        rate = f'{hits/shots*100:.0f}%' if shots else '--'
        per_min = lambda x: f'{x*60/seconds:.2f}' if seconds else '--'
        catch = f'{100*catches/launches:.0f}%' if launches else '--'
        lines.append(f'{cid:9} {name[:22]:22} {runs:4} {seconds/60:7.1f} {per_min(shots):>7} {rate:>4} {per_min(kills):>6} '
                     f'{100*deaths/runs:5.0f}% {per_min(damage):>7} {per_min(launches):>8} {catch:>6}')
    if not rows: lines += ['No observations match these filters.', *older_note(path, engine, source)]
    if character_id:
        lines += ['', 'Latest 20 matching run observations and attribute snapshots:']
        for r in sorted(rows, key=lambda r: r['run'], reverse=True)[:20]:
            lines += [f'{r["run"]} | {r["version"]} | {r["arena"]} | seed {r["seed"]} | complete={r["complete"]} manual={r["manual"]}',
                      f'  Shots {r["shots"]}, hits {r["hits"]}, kills {r["kills"]}, damage {r["damage"]:.0f}',
                      '  Derived ratings: '+json.dumps(r['attributes']), '  Context and source ratings: '+json.dumps(r['context'])]
    from tactical_metrics import summary
    lines += ['', 'TACTICAL MEASUREMENTS']+summary(select(records, version, arena, include_partial, include_manual, character_id))
    lines += ['', 'Per-minute rates use alive simulated time, since match lengths vary. Death% = deaths per run.',
              'Catch% = catches per launch. Weighted hit rate = total hits / total shots.',
              'Same-seed rematches count as separate observations, not independent experiments.',
              'These are descriptive statistics, not causal attribute effects. Control map, version, team, and opponents.',
              'Per-run derived and source ratings are preserved in the database for later analysis.']
    return '\n'.join(lines)


def match_key(row):
    """Rounds of one three-round match share a key; every other run is a match of its own."""
    series = row['context'].get('series') or {}
    if series.get('format') == 'three' and series.get('id'): return 'series:'+series['id']
    return 'run:'+row['run']


def group_matches(rows):
    """v0.36: one entry per match (oldest first) from one team's observations. A three-round match
    is one match: finished when all its rounds are complete, decided on match points (runs from
    v0.34-v0.35 have no points and fall back to rounds won). Each entry: run (first round), runs,
    rounds, outcome (WIN / DRAW / LOSS / UNFINISHED), points ([ours, theirs] or None), context
    (first round), arena, seed, version."""
    runs = {}
    for r in rows: runs.setdefault(r['run'], r)
    groups = {}
    for run, r in sorted(runs.items()): groups.setdefault(match_key(r), []).append(r)
    out = []
    for key, rs in groups.items():
        first, ctx = rs[0], rs[0]['context']
        side = ctx.get('team')
        points = None
        if key.startswith('run:'):
            winner = ctx.get('winner')
            outcome = ('UNFINISHED' if not first['complete'] else 'DRAW' if winner is None else
                       'WIN' if winner == side else 'LOSS')
        else:
            series = ctx['series']
            done = {r['context']['series'].get('round') for r in rs if r['complete']}
            if len(done) < series.get('rounds', 3): outcome = 'UNFINISHED'
            else:
                last = max(rs, key=lambda r: r['context']['series'].get('round', 0))
                after = last['context'].get('match_points')
                if after:
                    points = [after[side], after[1-side]]
                    ours, theirs = points
                else:   # v0.34-v0.35 rounds: no match points saved, so compare rounds won
                    ours, theirs = [sum(r['context'].get('winner') == s for r in rs) for s in (side, 1-side)]
                outcome = 'DRAW' if ours == theirs else ('WIN' if ours > theirs else 'LOSS')
        out.append(dict(run=first['run'], runs=[r['run'] for r in rs], rounds=len(rs), outcome=outcome, points=points,
                        context=ctx, arena=first['arena'], seed=first['seed'], version=first['version']))
    return sorted(out, key=lambda m: m['run'])
