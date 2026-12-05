"""Persistent per-character run observations, keyed by immutable IDs."""
import json
import sqlite3
from dataclasses import asdict
from contextlib import contextmanager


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
            db.execute('''CREATE TABLE IF NOT EXISTS observations (
                run TEXT, character_id TEXT, name TEXT, version TEXT, arena TEXT,
                seed INTEGER, complete INTEGER, seconds REAL, manual INTEGER,
                shots INTEGER, hits INTEGER, kills INTEGER, damage REAL, died INTEGER,
                launches INTEGER, catches INTEGER, ratings TEXT, settings TEXT,
                PRIMARY KEY(run, character_id))''')

    def update(self, run, world, version, manual_ids):
        rows = [(run, f.character_id, f.name, version, world.map_name, world.seed,
                 int(world.round_over), min(world.time, f.died_at) if not f.alive else world.time,
                 int(f.character_id in manual_ids), f.shots, f.hits, f.kills, f.damage,
                 int(not f.alive), f.launches, f.catches, json.dumps(f.ratings),
                 json.dumps({'mentalities': world.mentalities, 'team': f.team,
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
                             'role': f.role, 'call_mode': world.call_mode[f.team],
                             'call_seconds': world.call_seconds[f.team], 'call_losses': world.call_losses[f.team],
                             'call_changes': sum(c['team'] == f.team for c in world.call_history),
                             **team_context(world, f.team),
                             'source_attributes': f.source_attributes})) for f in world.fighters]
        with database(self.path) as db:
            db.executemany('INSERT OR REPLACE INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)


def team_context(world, side):
    preset = world.team_presets[side]
    opponent = world.team_presets[1-side]
    return dict(team_id=preset['id'] if preset else None,
                team_name=preset['name'] if preset else 'Random draft',
                team_revision=preset['revision'] if preset else None,
                team_roster=[f.character_id for f in world.fighters if f.team == side],
                team_classes=[f.fighter_class for f in world.fighters if f.team == side],
                team_roles=[f.role for f in world.fighters if f.team == side],
                opponent_name=opponent['name'] if opponent else 'Random draft',
                winner=world.winner)


def career_report(path, version=None, arena=None, include_partial=False, include_manual=False, character_id=None):
    if not path.exists(): return 'No persistent character records yet. Play a run first.'
    filters, params = [], []
    if not include_partial: filters.append('complete=1')
    if not include_manual: filters.append('manual=0')
    if version: filters.append('version=?'); params.append(version)
    if arena: filters.append('arena=?'); params.append(arena)
    if character_id: filters.append('character_id=?'); params.append(character_id)
    where = ' WHERE '+' AND '.join(filters) if filters else ''
    with database(path) as db:
        rows = db.execute('SELECT character_id, MAX(name), COUNT(*), SUM(seconds), SUM(shots), SUM(hits), SUM(kills), SUM(damage), SUM(died), SUM(launches), SUM(catches) FROM observations'+where+' GROUP BY character_id ORDER BY character_id', params).fetchall()
    lines = ['CHARACTER HISTORY — '+('all runs' if include_partial else 'completed rounds only')+
             (' / includes manual play' if include_manual else ' / AI-only observations'),
             f'Engine: {version or "all versions"} | Map: {arena or "all maps"}',
             'ID        Name                   Runs  Minutes Shots/m Hit%  K/min Death% Dmg/min Launch/m Catch%']
    for cid, name, runs, seconds, shots, hits, kills, damage, deaths, launches, catches in rows:
        rate = f'{hits/shots*100:.0f}%' if shots else '--'
        per_min = lambda x: f'{x*60/seconds:.2f}' if seconds else '--'
        catch = f'{100*catches/launches:.0f}%' if launches else '--'
        lines.append(f'{cid:9} {name[:22]:22} {runs:4} {seconds/60:7.1f} {per_min(shots):>7} {rate:>4} {per_min(kills):>6} '
                     f'{100*deaths/runs:5.0f}% {per_min(damage):>7} {per_min(launches):>8} {catch:>6}')
    if not rows: lines.append('No observations match these filters.')
    if character_id:
        with database(path) as db:
            details = db.execute('SELECT run, version, arena, seed, complete, manual, shots, hits, kills, damage, ratings, settings FROM observations'+where+' ORDER BY run DESC LIMIT 20', params).fetchall()
        lines += ['', 'Latest 20 matching run observations and attribute snapshots:']
        for run, ver, name, seed, complete, manual, shots, hits, kills, damage, ratings, settings in details:
            lines += [f'{run} | {ver} | {name} | seed {seed} | complete={complete} manual={manual}',
                      f'  Shots {shots}, hits {hits}, kills {kills}, damage {damage:.0f}',
                      '  Derived ratings: '+ratings, '  Context and source ratings: '+settings]
    from telemetry_trends import load_observations
    from tactical_metrics import summary
    measured = load_observations(path, version, arena, include_partial, include_manual, character_id)
    lines += ['', 'TACTICAL MEASUREMENTS']+summary(measured)
    lines += ['', 'Per-minute rates use alive simulated time, since match lengths vary. Death% = deaths per run.',
              'Catch% = catches per launch. Weighted hit rate = total hits / total shots.',
              'Same-seed rematches count as separate observations, not independent experiments.',
              'These are descriptive statistics, not causal attribute effects. Control map, version, team, and opponents.',
              'Per-run derived and source ratings are preserved in the database for later analysis.']
    return '\n'.join(lines)
