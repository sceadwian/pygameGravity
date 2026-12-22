"""Stage 3d (v0.31.0): headless sweeps comparing teams with roles to all-Free teams.

Plays whole matches with no window, split over several processes, and writes a text report and a JSON
file to sweep_results/. It never records telemetry and never reads or writes team_presets.json,
tournament.json or the character history database: teams are built here from the roster.

Every setup uses the same seeds, so the same ten players meet on the same map; only Team A's roles or
team call change. Each seed is played twice with the teams swapped left and right (unless --no-swap),
so neither side keeps a map advantage. Results are always from Team A's point of view.

    .venv\\Scripts\\python.exe role_sweep.py                  # full sweep, 40 seeds, all setups
    .venv\\Scripts\\python.exe role_sweep.py --quick          # 10 seeds
    .venv\\Scripts\\python.exe role_sweep.py --setups roles_auto,free_vs_free --seeds 20
"""
import argparse
from datetime import datetime
import json
import math
import multiprocessing
import os
from pathlib import Path
import random
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

CLASSES = ['Assault', 'Assault', 'Assault', 'Healer', 'Tank']
FULL = ['Advance', 'Flank', 'Escort', 'Support', 'Hold']   # Escort guards the Healer by default
FREE = ['Free']*5
OUT = Path(__file__).resolve().parent/'sweep_results'


def one_role(role):
    return [r if r == role else 'Free' for r in FULL]


# name: (description, Team A roles, Team A call (1 Auto / 0 Off), Team B roles, Team B call)
SETUPS = {
    'roles_auto': ('Roles, call Auto vs all Free', FULL, 1, FREE, 0),
    'roles_off': ('Roles, call Off vs all Free', FULL, 0, FREE, 0),
    'roles_vs_roles': ('Roles vs roles, both call Auto', FULL, 1, FULL, 1),
    'free_vs_free': ('All Free vs all Free (control)', FREE, 0, FREE, 0),
    **{'only_'+role.lower(): (f'Only {role} (others Free, call Off) vs all Free', one_role(role), 0, FREE, 0)
       for role in FULL},
}


def team(side_id, members, roles):
    preset = dict(id=side_id, name=side_id, members=members, classes=CLASSES[:], revision=1)
    if any(r != 'Free' for r in roles): preset['roles'] = roles[:]
    return preset


def play(job):
    """One match. job = (setup, seed, swapped). Returns Team A's numbers."""
    from characters import load_roster
    from arena_maps import MAP_SIZES
    from simulation import World
    name, seed, swapped = job
    _, roles_a, call_a, roles_b, call_b = SETUPS[name]
    ids = [c.character_id for c in random.Random(seed).sample(load_roster(extra_path=False), 10)]
    a, b = team('A', ids[:5], roles_a), team('B', ids[5:], roles_b)
    side_a = 1 if swapped else 0
    world = World(seed, map_index=seed % len(MAP_SIZES), teams=[b, a] if swapped else [a, b])
    world.call_mode[side_a], world.call_mode[1-side_a] = call_a, call_b
    while not world.round_over: world.step()
    ours = [f for f in world.fighters if f.team == side_a]
    theirs = [f for f in world.fighters if f.team != side_a]

    def fighter(f):
        return dict(role=f.role, seconds=min(world.time, f.died_at) if not f.alive else world.time,
                    kills=f.kills, damage=f.damage, died=int(not f.alive), tactical=dict(f.tactical))
    return dict(setup=name, seed=seed, swapped=swapped, map=world.map_name, length=world.time,
                result='win' if world.winner == side_a else ('loss' if world.winner == 1-side_a else 'draw'),
                a_lost=sum(not f.alive for f in ours), b_lost=sum(not f.alive for f in theirs),
                call_mode=world.call_mode[side_a], call_seconds=world.call_seconds[side_a],
                call_losses=world.call_losses[side_a],
                call_changes=sum(c['team'] == side_a for c in world.call_history),
                fighters=[fighter(f) for f in ours])


def jobs(setups, first, seeds, swap):
    return [(s, seed, sw) for s in setups for seed in range(first, first+seeds) for sw in ((False, True) if swap else (False,))]


def as_rows(matches):
    """Team A fighters in the shape the telemetry tables read (see tactical_metrics)."""
    rows = []
    for i, m in enumerate(matches):
        for f in m['fighters']:
            rows.append(dict(run=i, seconds=f['seconds'], kills=f['kills'], damage=f['damage'], died=f['died'],
                             context=dict(role=f['role'], tactical=f['tactical'], team=0, call_mode=m['call_mode'],
                                          call_seconds=m['call_seconds'], call_losses=m['call_losses'],
                                          call_changes=m['call_changes'])))
    return rows


def score(matches):
    """Share of points (win 1, draw 1/2) and the noise band: two standard errors either way."""
    n = len(matches)
    if not n: return 0, 0
    points = [1 if m['result'] == 'win' else .5 if m['result'] == 'draw' else 0 for m in matches]
    mean = sum(points)/n
    spread = math.sqrt(sum((p-mean)**2 for p in points)/max(1, n-1))
    return mean, 2*spread/math.sqrt(n)


def report(results, setups, first, seeds, swap, seconds):
    from tactical_metrics import role_table, call_table
    from version import VERSION
    by = {s: [m for m in results if m['setup'] == s] for s in setups}
    lines = [f'ROLE SWEEP  v{VERSION}  {datetime.now():%Y-%m-%d %H:%M}',
             f'Seeds {first}-{first+seeds-1} ({seeds}), maps by seed, sides swapped: {"yes" if swap else "no"}, '
             f'{len(results)} matches in {seconds/60:.1f} min.',
             'Team A: Assault, Assault, Assault, Healer, Tank. With roles: Advance, Flank, Escort (guards the Healer),',
             'Support (Healer), Hold (Tank). Team B: the other five players, same classes. Results are Team A\'s.', '',
             'RESULTS',
             'Setup             Matches  W-L-D        Score  Noise   A lost  B lost  Length  Calls',
             ]
    for s in setups:
        ms = by[s]
        if not ms: continue
        w, l, d = (sum(m['result'] == r for m in ms) for r in ('win', 'loss', 'draw'))
        mean, noise = score(ms)
        calls = f'{sum(m["call_changes"] for m in ms)/len(ms):.1f}' if any(m['call_mode'] for m in ms) else '--'
        lines.append(f'{s:17} {len(ms):7}  {f"{w}-{l}-{d}":11} {100*mean:5.0f}%  +-{100*noise:3.0f}  '
                     f'{sum(m["a_lost"] for m in ms)/len(ms):6.2f}  {sum(m["b_lost"] for m in ms)/len(ms):6.2f}  '
                     f'{sum(m["length"] for m in ms)/len(ms):5.0f}s  {calls:>5}')
    lines += ['Score: win 1, draw 1/2, as a share of matches. Noise: two standard errors either way; when two setups\'',
              'bands overlap, the difference between them can be chance. A lost / B lost: fighters lost per match.', '']
    for s in setups:
        ms = by[s]
        if not ms or all(f['role'] == 'Free' for m in ms for f in m['fighters']): continue
        lines += [f'== {s}: {SETUPS[s][0]} ==']+role_table(as_rows(ms))[1:]
        if any(m['call_mode'] for m in ms): lines += ['']+call_table(as_rows(ms))[2:]
        lines.append('')
    lines += ['These are descriptive measurements on a fixed set of seeds, not proof of cause.']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Headless role sweeps (no telemetry, no saved data touched).')
    parser.add_argument('--seeds', type=int, default=40)
    parser.add_argument('--quick', action='store_true', help='10 seeds')
    parser.add_argument('--first', type=int, default=1000, help='first seed')
    parser.add_argument('--setups', default=','.join(SETUPS), help='comma list: '+', '.join(SETUPS))
    parser.add_argument('--no-swap', action='store_true', help='play each seed once, Team A on the left')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2)-1))
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args(argv)
    seeds = 10 if args.quick else args.seeds
    setups = [s.strip() for s in args.setups.split(',') if s.strip()]
    unknown = [s for s in setups if s not in SETUPS]
    if unknown: parser.error('unknown setup: '+', '.join(unknown))
    work = jobs(setups, args.first, seeds, not args.no_swap)
    print(f'{len(work)} matches on {args.workers} processes...', flush=True)
    start = time.time()
    results = []
    if args.workers <= 1:
        for k, job in enumerate(work, 1):
            results.append(play(job)); print(f'\r{k}/{len(work)}', end='', flush=True)
    else:
        with multiprocessing.Pool(args.workers) as pool:
            for k, r in enumerate(pool.imap_unordered(play, work), 1):
                results.append(r); print(f'\r{k}/{len(work)}', end='', flush=True)
    print()
    results.sort(key=lambda m: (setups.index(m['setup']), m['seed'], m['swapped']))
    text = report(results, setups, args.first, seeds, not args.no_swap, time.time()-start)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    (out/f'role_sweep_{stamp}.txt').write_text(text+'\n', encoding='utf-8')
    (out/f'role_sweep_{stamp}.json').write_text(json.dumps(dict(setups=setups, first=args.first, seeds=seeds,
                                                               swap=not args.no_swap, matches=results)), encoding='utf-8')
    print(text)
    print(f'\nSaved to {out/f"role_sweep_{stamp}.txt"}')
    return out/f'role_sweep_{stamp}.txt'


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
