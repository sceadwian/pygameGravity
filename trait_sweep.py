"""Stage 4c (v0.32.0): headless trait sweep. Do personalities show as styles, and does any break a character?

Plays random-draft matches (all Assault, no roles, call Off) with no window, split over several
processes, each seed twice: personality on and personality off. The same seed gives the same ten
players on the same map, so the two halves differ only by personality. Writes a text report and a
JSON file to sweep_results/. It never records telemetry and never reads or writes team_presets.json,
tournament.json or the character history database.

    .venv\\Scripts\\python.exe trait_sweep.py              # 200 seeds, on and off: 400 matches
    .venv\\Scripts\\python.exe trait_sweep.py --quick      # 40 seeds
    .venv\\Scripts\\python.exe trait_sweep.py --seeds 100 --only-on
"""
import argparse
from datetime import datetime
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

OUT = Path(__file__).resolve().parent/'sweep_results'
STUCK_ANCHOR = 15     # seconds on one anchor that counts as stuck
SILENT_AFTER = 30     # alive this long without firing a shot counts as silent
STYLE_KEYS = (('Engage', 'Engage%'), ('Withdraw', 'Withdraw%'), ('anchored', 'Anchored%'),
              ('switches', 'Switch/min'), ('launches', 'Launch/min'), ('died', 'Death%'), ('kills', 'K/min'))


def play(job):
    """One match. job = (seed, personality). Returns every fighter's numbers."""
    from arena_maps import MAP_SIZES
    from simulation import World
    seed, personality = job
    world = World(seed, map_index=seed % len(MAP_SIZES), personality=personality)
    while not world.round_over: world.step()

    def fighter(f):
        return dict(id=f.character_id, name=f.name, seconds=min(world.time, f.died_at) if not f.alive else world.time,
                    kills=f.kills, damage=f.damage, died=int(not f.alive), shots=f.shots, launches=f.launches,
                    context=dict(personality=personality, tactical=dict(f.tactical),
                                 intention_time=dict(f.intention_time), source_attributes=dict(f.source_attributes)))
    return dict(seed=seed, personality=personality, map=world.map_name, length=world.time,
                result=world.result, fighters=[fighter(f) for f in world.fighters])


def jobs(first, seeds, compare):
    return [(seed, on) for seed in range(first, first+seeds) for on in ((True, False) if compare else (True,))]


def rows_of(matches):
    rows = []
    for i, m in enumerate(matches):
        for f in m['fighters']:
            rows.append(dict(f, run=i))
    return rows


def style(rows):
    """The numbers compared between personality on and off, for one group of fighter-matches."""
    seconds = sum(r['seconds'] for r in rows)
    sampled = sum(r['context']['tactical'].get('sampled_seconds', 0) for r in rows)
    intent = lambda name: sum(r['context']['intention_time'].get(name, 0) for r in rows)
    per_min = lambda value: 60*value/seconds if seconds else 0
    return {'Engage%': 100*intent('Engage')/sampled if sampled else 0,
            'Withdraw%': 100*intent('Withdraw')/sampled if sampled else 0,
            'Anchored%': 100*sum(r['context']['tactical'].get('anchored_seconds', 0) for r in rows)/sampled if sampled else 0,
            'Switch/min': per_min(sum(r['context']['tactical'].get('switches', 0) for r in rows)),
            'Launch/min': per_min(sum(r['launches'] for r in rows)),
            'Death%': 100*sum(r['died'] for r in rows)/len(rows) if rows else 0,
            'K/min': per_min(sum(r['kills'] for r in rows))}


def broken(rows):
    """Fighter-matches that look stuck (long on one anchor) or silent (alive a while, no shot fired)."""
    stuck = sum(r['context']['tactical'].get('longest_anchor', 0) >= STUCK_ANCHOR for r in rows)
    silent = sum(r['seconds'] >= SILENT_AFTER and not r['shots'] for r in rows)
    longest = max((r['context']['tactical'].get('longest_anchor', 0) for r in rows), default=0)
    return stuck, silent, longest


def report(matches, first, seeds, compare, seconds):
    from tactical_metrics import personality_table, trait_value, TRAIT_BANDS
    from version import VERSION
    on = rows_of([m for m in matches if m['personality']])
    off = rows_of([m for m in matches if not m['personality']])
    lines = [f'TRAIT SWEEP  v{VERSION}  {datetime.now():%Y-%m-%d %H:%M}',
             f'Seeds {first}-{first+seeds-1} ({seeds}), maps by seed, random drafts (all Assault, no roles, call Off), '
             f'personality {"on and off" if compare else "on only"}: {len(matches)} matches in {seconds/60:.1f} min.',
             'Every fighter on both teams is counted: '+f'{len(on)} fighter-matches with personality on.', '']
    lines += personality_table(on)
    if compare and off:
        lines += ['', 'STYLE SHIFT: the same seeds with personality on minus off (same players, same maps)',
                  'Trait      Band   '+'  '.join(f'{label:>10}' for _, label in STYLE_KEYS)]
        for trait in ('aggression', 'patience', 'steadiness'):
            for band, low, high in TRAIT_BANDS:
                pick = lambda rows: [r for r in rows if low <= trait_value(r['context']['source_attributes'], trait) < high+1]
                a, b = style(pick(on)), style(pick(off))
                if not pick(on) or not pick(off): continue
                lines.append(f'{trait.capitalize():10} {band:5}  '+'  '.join(f'{a[label]-b[label]:+10.2f}' for _, label in STYLE_KEYS))
        lines += ['Aggression already worked this way before v0.32, so its rows should move little. Patience should',
                  'show in Switch/min and Anchored%; low steadiness only slightly in Withdraw% and Death%, since panic is rare.']
    lines += ['', 'BROKEN-CHARACTER CHECK',
              f'Mode            Fighter-matches  Stuck ({STUCK_ANCHOR}s+ on one anchor)  Silent ({SILENT_AFTER}s+ alive, no shot)  Longest anchor']
    for label, rows in (('Personality on', on), ('Personality off', off)):
        if not rows: continue
        stuck, silent, longest = broken(rows)
        lines.append(f'{label:15} {len(rows):16} {stuck:30} {silent:30} {longest:13.1f}s')
    if compare and off:
        lines += ['', 'MOST CHANGED CHARACTERS (at least 5 matches each way; Switch/min and Anchored%, on minus off)']
        ids = sorted({r['id'] for r in on})
        changes = []
        for cid in ids:
            a = [r for r in on if r['id'] == cid]
            b = [r for r in off if r['id'] == cid]
            if len(a) < 5 or len(b) < 5: continue
            sa, sb = style(a), style(b)
            attrs = a[0]['context']['source_attributes']
            changes.append((abs(sa['Anchored%']-sb['Anchored%'])+5*abs(sa['Switch/min']-sb['Switch/min']), a[0]['name'],
                            trait_value(attrs, 'patience'), trait_value(attrs, 'steadiness'),
                            sa['Switch/min']-sb['Switch/min'], sa['Anchored%']-sb['Anchored%'], len(a)))
        lines.append('Character              Patience  Steadiness  Switch/min  Anchored%  Matches')
        for _, name, patience, steady, switch, anchored, n in sorted(changes, reverse=True)[:8]:
            lines.append(f'{name[:22]:22} {patience:8.0f} {steady:11.1f} {switch:+11.2f} {anchored:+10.1f} {n:8}')
        lines.append('A few matches per character: big swings here are mostly the match going differently, not the trait.')
    lines += ['', 'These are descriptive measurements on a fixed set of seeds, not proof of cause.']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Headless trait sweep (no telemetry, no saved data touched).')
    parser.add_argument('--seeds', type=int, default=200)
    parser.add_argument('--quick', action='store_true', help='40 seeds')
    parser.add_argument('--first', type=int, default=2000, help='first seed')
    parser.add_argument('--only-on', action='store_true', help='skip the personality-off comparison')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2)-1))
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args(argv)
    seeds = 40 if args.quick else args.seeds
    work = jobs(args.first, seeds, not args.only_on)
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
    results.sort(key=lambda m: (m['seed'], not m['personality']))
    text = report(results, args.first, seeds, not args.only_on, time.time()-start)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    (out/f'trait_sweep_{stamp}.txt').write_text(text+'\n', encoding='utf-8')
    (out/f'trait_sweep_{stamp}.json').write_text(json.dumps(dict(first=args.first, seeds=seeds, compare=not args.only_on,
                                                                matches=results)), encoding='utf-8')
    print(text)
    print(f'\nSaved to {out/f"trait_sweep_{stamp}.txt"}')
    return out/f'trait_sweep_{stamp}.txt'


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
