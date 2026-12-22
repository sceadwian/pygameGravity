"""Stage 6f step 3 (v0.44.0): headless class-vs-class sweep. Which builds beat which?

Ten entrants play a round-robin: every entrant meets every other one on the same seeds, in both modes.
Every entrant has at least one Tank and one Healer (user rule: no all-Assault or five-of-a-class teams).
'mixed' is a random draft with Mixed by fit classes (v0.43), so its classes follow the five players drawn.
Both teams play Balanced, with the builder's suggested roles for their classes and the team call on Auto.

Each seed is played twice: the second time the two builds trade players and sides, so over a pair of
matches each build has had both sets of five and both ends of the arena. Single rounds.

It changes nothing in play. It never records telemetry and never reads or writes team_presets.json,
tournament.json or the character history; it writes a text report and a JSON file to sweep_results/.

    .venv\\Scripts\\python.exe class_sweep.py              # 12 seeds, all 45 pairings, both modes
    .venv\\Scripts\\python.exe class_sweep.py --quick      # 4 seeds
    .venv\\Scripts\\python.exe class_sweep.py --entrants standard,two_healers,one_melee --modes core
"""
import argparse
from datetime import datetime
from itertools import combinations
import json
import multiprocessing
import os
from pathlib import Path
import random
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

from management_sweep import ARENAS, BUILDS, MODES, class_table, how, score

OUT = Path(__file__).resolve().parent/'sweep_results'
MIXED = 'mixed'
ENTRANTS = ('standard', 'two_healers', 'two_tanks', 'one_sniper', 'one_grenadier', 'two_grenadiers',
            'one_melee', 'one_shock', 'one_slinger', MIXED)
SHORT = dict(standard='Std', two_healers='2Heal', two_tanks='2Tank', one_sniper='Snip', one_grenadier='Gren',
             two_grenadiers='2Gren', one_melee='Melee', one_shock='Shock', one_slinger='Sling', mixed='Mixed')


def classes_for(entrant, characters):
    from fighter_classes import mixed_classes
    return mixed_classes(characters) if entrant == MIXED else BUILDS[entrant][:]


def team(side_id, characters, entrant):
    from roles import auto_roles
    classes = classes_for(entrant, characters)
    return dict(id=side_id, name=side_id, members=[c.character_id for c in characters], classes=classes,
                revision=1, roles=auto_roles(classes))


def play(job):
    """One single-round match. job = (x, y, mode, seed, swapped). Not swapped: x has the first five players
    and the left side; swapped: x has the second five and the right side. Returns both teams' numbers."""
    from characters import load_roster
    from simulation import World
    import team_call
    x, y, mode, seed, swapped, *rest = job
    powers = rest[0] if rest else True      # v0.70: class powers on (default) or off
    drawn = random.Random(seed).sample(load_roster(extra_path=False), 10)
    first, second = drawn[:5], drawn[5:]
    left = team('L', first, y if swapped else x)       # the first five always play left, the second five right:
    right = team('R', second, x if swapped else y)     # trading builds trades players and sides at once
    side_x = 1 if swapped else 0
    world = World(seed, map_index=ARENAS[seed % len(ARENAS)], teams=[left, right], mode=mode, powers=powers)
    world.mentalities[:] = [0, 0]
    world.call_mode[0] = world.call_mode[1] = team_call.AUTO
    while not world.round_over: world.step()
    alive = [sum(f.alive and f.team == s for f in world.fighters) for s in (0, 1)]
    won, lost = world.winner == side_x, world.winner == 1-side_x
    sides = {}
    for name, s in ((x, side_x), (y, 1-side_x)):
        sides[name] = dict(classes=[f.fighter_class for f in world.fighters if f.team == s],
                           fighters=[dict(cls=f.fighter_class, kills=f.kills, damage=round(f.damage, 1), shots=f.shots,
                                          hits=f.hits, long_hits=f.long_hits, alive=f.alive, own=round(f.friendly_damage, 1),
                                          strikes=f.strike_hits, lunges=f.lunges, jolts=f.jolts, pried=f.knock_offs,
                                          grab_blocks=f.grab_blocks, beam_cuts=f.beam_cuts, slams=f.slams,
                                          powers=f.power_uses, power_hits=f.power_hits)
                                     for f in world.fighters if f.team == s])
    return dict(x=x, y=y, mode=mode, seed=seed, swapped=swapped, map=world.map_name, length=round(world.time, 2),
                result='win' if won else ('loss' if lost else 'draw'), how=how(world),
                x_alive=alive[side_x], y_alive=alive[1-side_x], sides=sides)


def jobs(entrants, modes, first, seeds, swap=True, powers=True):
    return [(x, y, m, seed, sw, powers) for x, y in combinations(entrants, 2) for m in modes
            for seed in range(first, first+seeds) for sw in ((False, True) if swap else (False,))]


FLIP = dict(win='loss', loss='win', draw='draw')


def seen_by(results, entrant, opponent=None, mode=None):
    """The matches one entrant played, each from its own side: result, how, opponent."""
    out = []
    for m in results:
        if mode and m['mode'] != mode: continue
        if m['x'] == entrant and opponent in (None, m['y']):
            out.append(dict(m, result=m['result'], opponent=m['y'], own_alive=m['x_alive'], their_alive=m['y_alive']))
        elif m['y'] == entrant and opponent in (None, m['x']):
            out.append(dict(m, result=FLIP[m['result']], opponent=m['x'], own_alive=m['y_alive'], their_alive=m['x_alive']))
    return out


def standings(results, entrants, modes):
    """Overall score per entrant (all opponents), per mode and together, best first."""
    rows = []
    for e in entrants:
        ms = seen_by(results, e)
        if not ms: continue
        mean, noise = score(ms)
        rows.append((mean, e, ms, noise))
    rows.sort(key=lambda r: (-r[0], entrants.index(r[1])))
    lines = ['STANDINGS (every opponent, both modes)',
             f'{"Entrant":15} {"Matches":>7} {"W-L-D":11} {"Score":>6} {"Noise":>6}'
             + ''.join(f' {m.title():>12}' for m in modes) + f' {"Margin":>7}']
    for mean, e, ms, noise in rows:
        w, l, d = (sum(m['result'] == r for m in ms) for r in ('win', 'loss', 'draw'))
        cells = ''.join(f' {100*score([m for m in ms if m["mode"] == mode])[0]:11.0f}%' for mode in modes)
        margin = sum((m['own_alive'] if m['result'] == 'win' else 0)-(m['their_alive'] if m['result'] == 'loss' else 0)
                     for m in ms)/len(ms)
        lines.append(f'{e:15} {len(ms):7} {f"{w}-{l}-{d}":11} {100*mean:5.0f}% {"+-":>3}{100*noise:3.0f}{cells} {margin:+7.2f}')
    return lines


def matrix(results, entrants, mode=None):
    """Row entrant's score against each column entrant (blank on the diagonal)."""
    title = f'HEAD TO HEAD, {mode.upper()}' if mode else 'HEAD TO HEAD, BOTH MODES'
    lines = [f'{title} (row\'s score against column)', f'{"":15}' + ''.join(f'{SHORT.get(e, e)[:6]:>7}' for e in entrants)
             + f'{"All":>7}']
    for r in entrants:
        cells = []
        for c in entrants:
            ms = [] if r == c else seen_by(results, r, c, mode)
            cells.append(f'{100*score(ms)[0]:6.0f}%' if ms else f'{"--" if r == c else "":>7}')
        overall = seen_by(results, r, None, mode)
        lines.append(f'{r:15}' + ''.join(cells) + (f'{100*score(overall)[0]:6.0f}%' if overall else ''))
    return lines


def mixed_drafts(results):
    """How often each class turned up in the Mixed by fit teams that played."""
    counts, teams = {}, 0
    for m in results:
        if MIXED in m['sides']:
            teams += 1
            for cls in m['sides'][MIXED]['classes']: counts[cls] = counts.get(cls, 0)+1
    if not teams: return []
    from management_sweep import CLASS_ORDER
    return [f'MIXED BY FIT DRAFTS ({teams} teams): ' + ', '.join(f'{c} {counts[c]}' for c in CLASS_ORDER if c in counts)]


def fighter_rows(results, modes):
    """Both teams' fighters, for the per-class table."""
    rows = [dict(mode=m['mode'], fighters=s['fighters']) for m in results for s in m['sides'].values()]
    lines = class_table(rows, modes)
    lines[0] = 'BY CLASS (per fighter per match, both teams, every pairing)'
    return lines


def report(results, entrants, modes, first, seeds, swap, seconds, powers=True):
    from version import VERSION
    pairs = len(list(combinations(entrants, 2)))
    lines = [f'CLASS SWEEP  v{VERSION}  {datetime.now():%Y-%m-%d %H:%M}',
             f'{len(entrants)} entrants, {pairs} pairings. Seeds {first}-{first+seeds-1} ({seeds}), arenas by seed '
             f'(Expanse left out), players and sides traded: {"yes" if swap else "no"}, modes: {", ".join(modes)}; '
             f'{len(results)} matches in {seconds/60:.1f} min. Class powers (v0.70): {"on" if powers else "off"}.',
             'Both teams Balanced, the builder\'s suggested roles, call Auto. Single rounds. Every entrant has a Tank and a Healer.',
             'Entrants: ' + ', '.join(f'{e} ({SHORT.get(e, e)})' for e in entrants) + '.',
             'mixed: a random draft with Mixed by fit classes (one Healer, one Tank, the rest their best attack class).', '']
    lines += standings(results, entrants, modes) + ['']
    lines += ['Score: win 1, draw 1/2, as a share of matches; Noise: two standard errors either way. Margin: survivor',
              'points for minus against per match. Each entrant\'s matches are spread evenly over the other entrants.', '']
    lines += matrix(results, entrants) + ['']
    for mode in modes: lines += matrix(results, entrants, mode) + ['']
    lines += ['One cell is 2 x seeds matches per mode (about +-20 points of noise at 12 seeds): read single cells as hints,',
              'rows and the All column as the evidence.', '']
    lines += mixed_drafts(results) + ['']
    lines += fighter_rows(results, modes) + ['', "Long: hits from beyond the rifle's reach (760). Survived: still up at the end. Own dmg: blast damage to its own team.",
                                            'Strikes: Melee blade strikes. Jolts: Shock arcs. Pried: knocked off anchors by a Slinger. Blocks: drifting',
                                            'enemies a Slinger kept off a rock. Cuts: Healer beams a Slinger cut. Slams: enemies slammed into rock (v0.46).',
                                            'Powers: class powers used. Effects: enemies a power reached (bubbles and thrusters: none; blood blade and',
                                            'drain arc: heals; shield charge: rams; mine, knockout, concussion: enemies hit) (v0.70).', '']
    lines += ['These are descriptive measurements on a fixed set of seeds, not proof of cause. Nothing here changes play.']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Headless class-vs-class sweep (no telemetry, no saved data touched).')
    parser.add_argument('--seeds', type=int, default=12)
    parser.add_argument('--quick', action='store_true', help='4 seeds')
    parser.add_argument('--first', type=int, default=2000, help='first seed')
    parser.add_argument('--entrants', default=','.join(ENTRANTS), help='comma list: '+', '.join(ENTRANTS))
    parser.add_argument('--modes', default=','.join(MODES), help='elimination, core or both')
    parser.add_argument('--no-swap', action='store_true', help='play each seed once, without trading players and sides')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2)-1))
    parser.add_argument('--out', default=str(OUT))
    parser.add_argument('--no-powers', action='store_true', help='play without the v0.70 class powers')
    args = parser.parse_args(argv)
    seeds = 4 if args.quick else args.seeds
    entrants = [e.strip() for e in args.entrants.split(',') if e.strip()]
    modes = [m.strip() for m in args.modes.split(',') if m.strip()]
    unknown = [e for e in entrants if e not in ENTRANTS]+[m for m in modes if m not in MODES]
    if unknown: parser.error('unknown entrant or mode: '+', '.join(unknown))
    if len(entrants) < 2: parser.error('need at least two entrants')
    work = jobs(entrants, modes, args.first, seeds, not args.no_swap, not args.no_powers)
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
    results.sort(key=lambda m: (entrants.index(m['x']), entrants.index(m['y']), modes.index(m['mode']), m['seed'], m['swapped']))
    text = report(results, entrants, modes, args.first, seeds, not args.no_swap, time.time()-start, not args.no_powers)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = out/f'class_sweep_{stamp}.txt'
    path.write_text(text+'\n', encoding='utf-8')
    path.with_suffix('.json').write_text(json.dumps(dict(entrants=entrants, modes=modes, first=args.first, seeds=seeds,
                                                         swap=not args.no_swap, powers=not args.no_powers,
                                                         matches=results)), encoding='utf-8')
    print(text)
    print(f'\nSaved to {path}')
    return path


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
