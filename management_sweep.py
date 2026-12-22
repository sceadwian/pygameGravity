"""Stage 5e (v0.37.0): headless management sweep. Do different builds and styles win in different
ways in Elimination and in Core?

Team A tries a build (its five classes) and a style (mentality, with roles from the builder's
suggestion and the team call on Auto). Team B is always the reference: Assault x3, Healer, Tank with
the suggested roles (Advance, Flank, Escort, Support, Hold), Balanced, call Auto. Every setup meets
the same ten players on the same seeds and maps, in both modes, and each seed is played twice with
the sides swapped. Results are Team A's. Single rounds: a won round's survivor points are its margin.
standard_balanced is the reference against itself: the control, which should score about 50%.

v0.38 (Stage 6a) adds two Sniper builds and a per-class table of Team A's fighters; v0.39 two Grenadier builds;
v0.40 two Melee builds and a Strikes column; v0.41 two Shock builds and a Jolts column; v0.42 two Slinger builds
and a Pried column.

It changes nothing in play. It never records telemetry and never reads or writes team_presets.json,
tournament.json or the character history; it writes a text report and a JSON file to sweep_results/.

    .venv\\Scripts\\python.exe management_sweep.py              # 12 seeds, every setup, both modes
    .venv\\Scripts\\python.exe management_sweep.py --quick      # 4 seeds
    .venv\\Scripts\\python.exe management_sweep.py --setups standard_balanced,two_tanks_defensive --modes core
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

OUT = Path(__file__).resolve().parent/'sweep_results'
MODES = ('elimination', 'core')
CLASS_ORDER = ('Assault', 'Healer', 'Tank', 'Sniper', 'Grenadier', 'Melee', 'Shock', 'Slinger')
ARENAS = (0, 1, 2, 3, 5, 6, 7, 8, 9)     # Expanse (double size, slow) left out, as in tournaments
BUILDS = {
    'standard': ['Assault', 'Assault', 'Assault', 'Healer', 'Tank'],
    'two_tanks': ['Assault', 'Assault', 'Tank', 'Tank', 'Healer'],
    'two_healers': ['Assault', 'Assault', 'Healer', 'Healer', 'Tank'],
    'all_assault': ['Assault']*5,
    'one_sniper': ['Assault', 'Assault', 'Sniper', 'Healer', 'Tank'],      # v0.38: a Sniper for an Assault
    'two_snipers': ['Assault', 'Sniper', 'Sniper', 'Healer', 'Tank'],
    'one_grenadier': ['Assault', 'Assault', 'Grenadier', 'Healer', 'Tank'],  # v0.39
    'two_grenadiers': ['Assault', 'Grenadier', 'Grenadier', 'Healer', 'Tank'],
    'one_melee': ['Assault', 'Assault', 'Melee', 'Healer', 'Tank'],            # v0.40
    'two_melees': ['Assault', 'Melee', 'Melee', 'Healer', 'Tank'],
    'one_shock': ['Assault', 'Assault', 'Shock', 'Healer', 'Tank'],            # v0.41
    'two_shocks': ['Assault', 'Shock', 'Shock', 'Healer', 'Tank'],
    'one_slinger': ['Assault', 'Assault', 'Slinger', 'Healer', 'Tank'],        # v0.42
    'two_slingers': ['Assault', 'Slinger', 'Slinger', 'Healer', 'Tank'],
}
STYLES = {'defensive': -1, 'balanced': 0, 'aggressive': 1}
# name: (description, build, mentality, roles on (suggested) / off (all Free, call Off))
SETUPS = {f'{b}_{s}': (f'{b.replace("_", " ").title()}, {s}', b, m, True) for b in BUILDS for s, m in STYLES.items()}
SETUPS['standard_free'] = ('Standard, balanced, no roles and call Off', 'standard', 0, False)


def team(side_id, members, build, roles_on):
    from roles import auto_roles
    classes = BUILDS[build][:]
    preset = dict(id=side_id, name=side_id, members=members, classes=classes, revision=1)
    if roles_on: preset['roles'] = auto_roles(classes)
    return preset


def how(world):
    r = world.result
    if 'TAKES THE CORE' in r: return 'core_take'
    if 'CORE TIME' in r: return 'core_time'
    if r.startswith('DRAW'): return 'draw'
    return 'elimination'


def play(job):
    """One single-round match. job = (setup, mode, seed, swapped). Returns Team A's numbers."""
    from characters import load_roster
    from simulation import World
    import team_call
    name, mode, seed, swapped = job
    _, build, mentality, roles_on = SETUPS[name]
    ids = [c.character_id for c in random.Random(seed).sample(load_roster(extra_path=False), 10)]
    a = team('A', ids[:5], build, roles_on)
    b = team('B', ids[5:], 'standard', True)
    side_a = 1 if swapped else 0
    world = World(seed, map_index=ARENAS[seed % len(ARENAS)], teams=[b, a] if swapped else [a, b], mode=mode)
    world.mentalities[side_a] = mentality
    world.call_mode[side_a] = team_call.AUTO if roles_on else team_call.OFF
    world.call_mode[1-side_a] = team_call.AUTO
    while not world.round_over: world.step()
    alive = [sum(f.alive and f.team == s for f in world.fighters) for s in (0, 1)]
    won = world.winner == side_a
    lost = world.winner == 1-side_a
    return dict(setup=name, mode=mode, seed=seed, swapped=swapped, map=world.map_name, length=round(world.time, 2),
                result='win' if won else ('loss' if lost else 'draw'), how=how(world),
                points_for=alive[side_a] if won else 0, points_against=alive[1-side_a] if lost else 0,
                a_lost=5-alive[side_a], b_lost=5-alive[1-side_a],
                core_for=round(world.core_control[side_a], 2), core_against=round(world.core_control[1-side_a], 2),
                damage_for=round(sum(f.damage for f in world.fighters if f.team == side_a), 1),
                damage_against=round(sum(f.damage for f in world.fighters if f.team != side_a), 1),
                healing=round(sum(f.healing_done for f in world.fighters if f.team == side_a), 1),
                blocked=round(sum(f.damage_blocked for f in world.fighters if f.team == side_a), 1),
                fighters=[dict(cls=f.fighter_class, kills=f.kills, damage=round(f.damage, 1), shots=f.shots,
                               hits=f.hits, long_hits=f.long_hits, alive=f.alive, own=round(f.friendly_damage, 1),
                               strikes=f.strike_hits, lunges=f.lunges, jolts=f.jolts,
                               pried=f.knock_offs, grab_blocks=f.grab_blocks, beam_cuts=f.beam_cuts, slams=f.slams,
                               powers=f.power_uses, power_hits=f.power_hits)     # v0.70.2: were never recorded
                          for f in world.fighters if f.team == side_a])


def class_table(results, modes):
    """v0.38: Team A's fighters by class, per fighter and round, over every setup played."""
    lines = ['TEAM A BY CLASS (per fighter per match, all setups)',
             f'{"Class":10} {"Mode":12} {"Fighters":>8} {"Kills":>6} {"Damage":>7} {"Shots":>6} {"Hit%":>5} '
             f'{"Long":>5} {"Strikes":>7} {"Jolts":>6} {"Pried":>6} {"Blocks":>6} {"Cuts":>5} {"Slams":>5} {"Survived":>8} {"Own dmg":>8}'
             f' {"Powers":>6} {"Effects":>7}']
    for cls in CLASS_ORDER:
        for mode in modes:
            rows = [f for m in results if m['mode'] == mode for f in m.get('fighters', ()) if f['cls'] == cls]
            if not rows: continue
            n, shots = len(rows), sum(f['shots'] for f in rows)
            hit = f'{100*sum(f["hits"] for f in rows)/shots:.0f}' if shots else '--'
            lines.append(f'{cls:10} {mode:12} {n:8} {sum(f["kills"] for f in rows)/n:6.2f} '
                         f'{sum(f["damage"] for f in rows)/n:7.0f} {shots/n:6.1f} {hit:>5} '
                         f'{sum(f["long_hits"] for f in rows)/n:5.2f} {sum(f.get("strikes", 0) for f in rows)/n:7.2f} '
                         f'{sum(f.get("jolts", 0) for f in rows)/n:6.2f} {sum(f.get("pried", 0) for f in rows)/n:6.2f} '
                         f'{sum(f.get("grab_blocks", 0) for f in rows)/n:6.2f} {sum(f.get("beam_cuts", 0) for f in rows)/n:5.2f} {sum(f.get("slams", 0) for f in rows)/n:5.2f} '
                         f'{100*sum(f["alive"] for f in rows)/n:7.0f}% '
                         f'{sum(f.get("own", 0) for f in rows)/n:8.1f} '
                         f'{sum(f.get("powers", 0) for f in rows)/n:6.2f} {sum(f.get("power_hits", 0) for f in rows)/n:7.2f}')
    return lines


def jobs(setups, modes, first, seeds, swap):
    return [(s, m, seed, sw) for s in setups for m in modes for seed in range(first, first+seeds)
            for sw in ((False, True) if swap else (False,))]


def score(matches):
    """Share of points (win 1, draw 1/2) and the noise band: two standard errors either way."""
    n = len(matches)
    if not n: return 0, 0
    points = [1 if m['result'] == 'win' else .5 if m['result'] == 'draw' else 0 for m in matches]
    mean = sum(points)/n
    spread = math.sqrt(sum((p-mean)**2 for p in points)/max(1, n-1))
    return mean, 2*spread/math.sqrt(n)


def avg(ms, key):
    return sum(m[key] for m in ms)/len(ms) if ms else 0


def ways(ms, result):
    """'E 5 / C 2 / T 1': how the wins (or losses) came: elimination, taking the Core, Core time."""
    sub = [m for m in ms if m['result'] == result]
    counts = [sum(m['how'] == k for m in sub) for k in ('elimination', 'core_take', 'core_time')]
    return f'E{counts[0]:>3} C{counts[1]:>3} T{counts[2]:>3}'


def mode_table(results, setups, mode):
    lines = [f'{mode.upper()}',
             'Setup                     Matches W-L-D       Score  Noise   Wins by        Losses by      '
             'Margin  Lost  Kills  Length' + ('  Core A:B' if mode == 'core' else '')]
    for s in setups:
        ms = [m for m in results if m['setup'] == s and m['mode'] == mode]
        if not ms: continue
        w, l, d = (sum(m['result'] == r for m in ms) for r in ('win', 'loss', 'draw'))
        mean, noise = score(ms)
        line = (f'{s:25} {len(ms):7} {f"{w}-{l}-{d}":10} {100*mean:5.0f}%  +-{100*noise:3.0f}  {ways(ms, "win")}  '
                f'{ways(ms, "loss")}  {avg(ms, "points_for")-avg(ms, "points_against"):+5.2f}  {avg(ms, "a_lost"):4.1f}  '
                f'{avg(ms, "b_lost"):5.1f}  {avg(ms, "length"):5.0f}s')
        if mode == 'core': line += f'  {avg(ms, "core_for"):4.1f}:{avg(ms, "core_against"):<4.1f}'
        lines.append(line)
    return lines


def group_table(results, setups, modes, key, label):
    """Averages over the other dimension: by build (over styles) or by style (over builds)."""
    names = sorted({SETUPS[s][1] if key == 'build' else s.rsplit('_', 1)[1] for s in setups
                    if s != 'standard_free'})
    lines = [f'BY {label}' + ''.join(f'  {m.title():>13}' for m in modes) + ('  Core - Elim' if len(modes) == 2 else '')]
    for name in names:
        chosen = [s for s in setups if s != 'standard_free' and
                  (SETUPS[s][1] == name if key == 'build' else s.endswith('_'+name))]
        cells, means = [], []
        for mode in modes:
            mean, noise = score([m for m in results if m['setup'] in chosen and m['mode'] == mode])
            means.append(mean)
            cells.append(f'  {100*mean:5.0f}% +-{100*noise:3.0f}')
        lines.append(f'{name:25}'+''.join(cells)+(f'  {100*(means[1]-means[0]):+8.0f}' if len(modes) == 2 else ''))
    return lines


def comparison(results, setups):
    """Score change from Elimination to Core per setup; flagged where it is bigger than the noise."""
    lines = ['MODE CHANGE (Core score minus Elimination score)',
             'Setup                       Elim   Core  Change  Beyond noise']
    for s in setups:
        e = [m for m in results if m['setup'] == s and m['mode'] == 'elimination']
        c = [m for m in results if m['setup'] == s and m['mode'] == 'core']
        if not e or not c: continue
        (me, ne), (mc, nc) = score(e), score(c)
        beyond = abs(mc-me) > math.sqrt(ne**2+nc**2)
        lines.append(f'{s:25} {100*me:5.0f}% {100*mc:5.0f}%  {100*(mc-me):+5.0f}   {"yes" if beyond else "-"}')
    return lines


def report(results, setups, modes, first, seeds, swap, seconds):
    from version import VERSION
    lines = [f'MANAGEMENT SWEEP  v{VERSION}  {datetime.now():%Y-%m-%d %H:%M}',
             f'Seeds {first}-{first+seeds-1} ({seeds}), arenas by seed (Expanse left out), sides swapped: '
             f'{"yes" if swap else "no"}, modes: {", ".join(modes)}; {len(results)} matches in {seconds/60:.1f} min.',
             'Team B (reference): Assault x3, Healer, Tank; Advance, Flank, Escort, Support, Hold; Balanced; call Auto.',
             'Team A: the build and style named; roles are the builder\'s suggestion for its classes, call Auto.',
             'Single rounds. Results are Team A\'s. standard_balanced is the mirror match (control): about 50% expected.', '']
    for mode in modes: lines += mode_table(results, setups, mode)+['']
    lines += ['Score: win 1, draw 1/2, as a share of matches; Noise: two standard errors either way (overlapping bands',
              'can be chance). Wins by / Losses by: E elimination, C took the Core, T more Core time at the limit.',
              'Margin: survivor points for minus against per match. Lost: own fighters lost; Kills: enemy fighters lost.', '']
    lines += group_table(results, setups, modes, 'build', 'BUILD (average over the three styles)')+['']
    lines += group_table(results, setups, modes, 'style', f'STYLE (average over the builds played)')+['']
    lines += class_table(results, modes)+['', "Long: hits from beyond the rifle's reach (760). Survived: still up at the end. Own dmg: blast damage to its own team.",
                                      'Strikes: Melee blade strikes that hurt an enemy. Jolts: Shock arcs that jolted an enemy.',
                                      'Pried: enemies a Slinger knocked off their anchors. Blocks: drifting enemies its slugs kept off a rock (v0.42.1).',
                                      'Cuts: Healer beams its slugs cut (v0.42.1). Slams: enemies its slugs slammed into rock (v0.46).', '']
    if len(modes) == 2: lines += comparison(results, setups)+['']
    lines += ['These are descriptive measurements on a fixed set of seeds, not proof of cause. Nothing here changes play.']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Headless management sweep (no telemetry, no saved data touched).')
    parser.add_argument('--seeds', type=int, default=12)
    parser.add_argument('--quick', action='store_true', help='4 seeds')
    parser.add_argument('--first', type=int, default=2000, help='first seed')
    parser.add_argument('--setups', default=','.join(SETUPS), help='comma list: '+', '.join(SETUPS))
    parser.add_argument('--modes', default=','.join(MODES), help='elimination, core or both')
    parser.add_argument('--no-swap', action='store_true', help='play each seed once, Team A on the left')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2)-1))
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args(argv)
    seeds = 4 if args.quick else args.seeds
    setups = [s.strip() for s in args.setups.split(',') if s.strip()]
    modes = [m.strip() for m in args.modes.split(',') if m.strip()]
    unknown = [s for s in setups if s not in SETUPS]+[m for m in modes if m not in MODES]
    if unknown: parser.error('unknown setup or mode: '+', '.join(unknown))
    work = jobs(setups, modes, args.first, seeds, not args.no_swap)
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
    results.sort(key=lambda m: (setups.index(m['setup']), modes.index(m['mode']), m['seed'], m['swapped']))
    text = report(results, setups, modes, args.first, seeds, not args.no_swap, time.time()-start)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    (out/f'management_sweep_{stamp}.txt').write_text(text+'\n', encoding='utf-8')
    (out/f'management_sweep_{stamp}.json').write_text(json.dumps(dict(setups=setups, modes=modes, first=args.first,
                                                                     seeds=seeds, swap=not args.no_swap,
                                                                     matches=results)), encoding='utf-8')
    print(text)
    print(f'\nSaved to {out/f"management_sweep_{stamp}.txt"}')
    return out/f'management_sweep_{stamp}.txt'


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
