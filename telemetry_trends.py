"""Descriptive multi-run compilations from saved character observations."""
from collections import defaultdict
import json
import sqlite3
from career_stats import database
from tactical_metrics import summary, comparison


def load_observations(path, version=None, arena=None, include_partial=False, include_manual=False, character_id=None):
    if not path.exists(): return []
    with database(path) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(r) for r in db.execute('SELECT * FROM observations ORDER BY run, character_id')]
    for r in rows:
        r['context'] = json.loads(r['settings'])
        r['attributes'] = json.loads(r['ratings'])
    manual_runs = {r['run'] for r in rows if r['manual'] or r['context'].get('any_manual_play')}
    return [r for r in rows if (include_partial or r['complete'])
            and (include_manual or r['run'] not in manual_runs)
            and (not version or r['version'] == version)
            and (not arena or r['arena'] == arena)
            and (not character_id or r['character_id'] == character_id)]


def metrics(rows):
    shots = sum(r['shots'] for r in rows)
    seconds = sum(r['seconds'] for r in rows)
    return dict(runs=len({r['run'] for r in rows}), observations=len(rows),
                characters=len({r['character_id'] for r in rows}), shots=shots,
                hit_rate=100*sum(r['hits'] for r in rows)/shots if shots else None,
                damage_min=60*sum(r['damage'] for r in rows)/seconds if seconds else None,
                kills_min=60*sum(r['kills'] for r in rows)/seconds if seconds else None,
                death_rate=100*sum(r['died'] for r in rows)/len(rows) if rows else None,
                minutes=seconds/60)


def table(groups):
    lines = ['Group                           Runs Obs  Chars Shots  Hit%  Dmg/min K/min Death%']
    def fmt(x): return '--' if x is None else f'{x:.1f}'
    for label, rows in groups:
        m = metrics(rows)
        lines.append(f'{label[:30]:30} {m["runs"]:4} {m["observations"]:4} {m["characters"]:5} {m["shots"]:5} '
                     f'{fmt(m["hit_rate"]):>5} {fmt(m["damage_min"]):>8} {fmt(m["kills_min"]):>5} {fmt(m["death_rate"]):>6}')
    return lines


def group_by(rows, key):
    grouped = defaultdict(list)
    for r in rows: grouped[key(r)].append(r)
    return sorted(grouped.items())


def compilation_report(path, version=None, arena=None, include_partial=False, include_manual=False, character_id=None):
    rows = load_observations(path, version, arena, include_partial, include_manual, character_id)
    lines = ['MULTI-RUN COMPILATION',
             f'Version: {version or "ALL"} | Map: {arena or "ALL"} | Character: {character_id or "ALL"}',
             f'Partial runs: {include_partial} | Human-involved runs: {include_manual}']
    if not rows:
        return '\n'.join(lines+['', 'No matching records. Play completed rounds or enable Include partial runs.',
                                'History starts at v0.10.0; older JSONL files are not backfilled.'])
    runs = {r['run'] for r in rows}
    scenarios = {(r['version'], r['arena'], r['seed']) for r in rows}
    lines += ['', f'{len(runs)} runs; {len(scenarios)} distinct version/map/seed combinations.',
              'Rematches remain included. Identical seeds are not independent evidence.', '']
    lines += table([('ALL SELECTED DATA', rows)])
    lines += ['', 'CHARACTER COMPARISON (fewer than 5 runs marked *)']
    lines += table([((' * ' if len({r['run'] for r in data}) < 5 else '   ')+f'{key} {data[-1]["name"]}', data)
                    for key, data in group_by(rows, lambda r: r['character_id'])])
    lines += ['', 'MAP BREAKDOWN']+table(group_by(rows, lambda r: r['arena']))
    lines += ['', 'ENGINE VERSION BREAKDOWN']+table(group_by(rows, lambda r: r['version']))
    # Records before v0.17 have no class; every fighter then was effectively Assault.
    lines += ['', 'CLASS BREAKDOWN']+table(group_by(
        rows, lambda r: r['context'].get('fighter_class', 'Assault (before v0.17)')))
    healers = [r for r in rows if r['context'].get('fighter_class') == 'Healer' and 'healing_done' in r['context']]
    if healers:
        healed = sum(r['context']['healing_done'] for r in healers)
        pool = sum(r['context'].get('heal_pool_max', 0) for r in healers)
        received = sum(r['context'].get('healing_received', 0) for r in rows)
        lines += [f'Healing (v0.18+): {len(healers)} healer observations healed {healed:.0f} HP '
                  f'({healed/len(healers):.0f} per healer-run; {100*healed/pool:.0f}% of medkits used). '
                  f'Received by all fighters: {received:.0f} HP.' if pool else
                  f'Healing (v0.18+): {healed:.0f} HP.']
    tanks = [r for r in rows if r['context'].get('fighter_class') == 'Tank' and 'damage_blocked' in r['context']]
    if tanks:
        blocked = sum(r['context']['damage_blocked'] for r in tanks)
        breaks = sum(r['context'].get('shield_breaks', 0) for r in tanks)
        up = sum(r['context'].get('shield_time', 0) for r in tanks)
        lines += [f'Shields (v0.19+): {len(tanks)} tank observations blocked {blocked:.0f} damage '
                  f'({blocked/len(tanks):.0f} per tank-run); {breaks} breaks; shield up {up/len(tanks):.1f}s per tank-run.']
    lines += ['', 'TIME TREND: CHRONOLOGICAL BLOCKS OF UP TO 10 RUNS (UTC filename order)']
    ordered = sorted(runs)
    blocks = []
    for i in range(0, len(ordered), 10):
        subset = set(ordered[i:i+10])
        blocks.append((f'Runs {i+1}-{min(i+10,len(ordered))}', [r for r in rows if r['run'] in subset]))
    lines += table(blocks)
    lines += ['', 'ATTRIBUTE BANDS: per-character-per-run ratings, not causal effects']
    for attribute in ('aim', 'grip', 'launch', 'mobility', 'handling', 'judgment', 'aggression', 'durability'):
        bands = []
        for lo, hi in ((1, 39), (40, 59), (60, 79), (80, 99)):
            subset = [r for r in rows if lo <= r['attributes'].get(attribute, -1) < hi+1]
            if subset: bands.append((f'{attribute} {lo}-{hi}', subset))
        lines += table(bands)+['']
    lines += ['', 'TACTICAL MEASUREMENTS']+summary(rows)+['']+comparison(rows)
    lines += ['', 'READING THE TABLES',
              'Obs = fighter-run observations, not independent samples. Chars = distinct character IDs.',
              'Hit% = total hits / total shots. Dmg/min and K/min use summed alive simulated time.',
              'Death% = deaths / fighter-run observations; partial runs bias this downward.',
              'Empty denominators show --. Rates are never unweighted averages of individual percentages.',
              'Attribute bands use historical snapshots; a character can appear in multiple bands after edits.',
              'Maps, teammates, opponents, mentality, physics and engine changes confound attribute comparisons.',
              'Filter to one engine version/map and compare controlled seeds before drawing conclusions.',
              'Human-involved runs are excluded in full by default, including AI opponents in those runs.',
              'No significance tests, causal claims, or automatic deduplication are applied.']
    return '\n'.join(lines)
