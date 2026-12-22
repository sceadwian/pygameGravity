"""v1.6.0: play matches with no window and add them to the simulation pool (telemetry_runs/simulation_pool.sqlite3).

For when the computer is idle: the career and team statistics then have plenty of records from the engine as it is now.
Every player of the roster (master and extras) is dealt out in turn, ten to a match, so everybody plays about equally
often. Teams are random fives with Mixed by fit classes (one Healer, one Tank, the rest their best attack class), the
builder's suggested roles and the team call on Auto. Elimination and Core take turns, as do the arenas (Expanse left
out, as in tournaments). Single rounds, standard settings.

It never touches the history of watched matches, saved teams, tournaments or careers. Each match is saved as soon as
it ends, so it can be stopped at any time.

    .venv\\Scripts\\python.exe simulation_batch.py                  # one hour
    .venv\\Scripts\\python.exe simulation_batch.py --minutes 480    # overnight
    .venv\\Scripts\\python.exe simulation_batch.py --matches 100
"""
import argparse
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
import os
from pathlib import Path
import random
import signal
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

from simulation_pool import BATCH, POOL_NAME, count, rows_of, save

POOL = Path(__file__).resolve().parent/'telemetry_runs'/POOL_NAME
WORKERS = max(1, min(4, (os.cpu_count() or 2)-1))      # more than four is hardly faster on a laptop


def quiet_worker():
    """Workers leave Ctrl+C to the main process and step aside for other programs."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    if sys.platform == 'win32':
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass(ctypes.c_void_p(kernel.GetCurrentProcess()), 0x4000)      # below normal


def jobs(ids, rng):
    """Endless matches: (ten player ids, seed, mode, arena). The whole roster is dealt before anyone plays again."""
    from management_sweep import ARENAS, MODES
    deck, n = [], 0
    while True:
        if len(deck) < 10:
            fresh = list(ids)
            rng.shuffle(fresh)
            # The few left from the last deal play first, filled up with others, so nobody meets themselves.
            fill = [i for i in fresh if i not in deck][:10-len(deck)]
            deck += fill+[i for i in fresh if i not in fill]
        ten, deck = deck[:10], deck[10:]
        yield ten, rng.randrange(1, 2**31), MODES[n % len(MODES)], ARENAS[n//len(MODES) % len(ARENAS)]
        n += 1


def play(job):
    """One match; its records for the pool."""
    from characters import load_roster
    from fighter_classes import mixed_classes
    from roles import auto_roles
    from simulation import World
    ten, seed, mode, arena = job
    people = {c.character_id: c for c in load_roster()}
    teams = []
    for name, ids in (('Pool left', ten[:5]), ('Pool right', ten[5:])):
        classes = mixed_classes([people[i] for i in ids])
        teams.append(dict(id=None, name=name, members=ids, classes=classes, roles=auto_roles(classes)))
    world = World(seed, map_index=arena, teams=teams, mode=mode)
    while not world.round_over: world.step()
    return rows_of(world, BATCH)


def run(path=POOL, minutes=60, matches=None, workers=WORKERS, seed=None, say=print):
    """Play until the time is up (or `matches` are done); returns how many matches were saved."""
    from characters import load_roster
    from engine_mark import current
    deal = jobs([c.character_id for c in load_roster()], random.Random(seed))
    started, done, sent, stopping = time.perf_counter(), 0, 0, False
    say(f'Engine {current()}. Pool before: {count(path, current())[0]} rounds with this engine. {workers} matches at a time.')
    say('Ctrl+C stops after the matches being played now; a second Ctrl+C stops at once.')
    with ProcessPoolExecutor(max_workers=workers, initializer=quiet_worker) as executor:
        playing = set()
        while True:
            try:
                while not stopping and len(playing) < workers and (matches is None or sent < matches) and (
                        matches is not None or time.perf_counter()-started < minutes*60):
                    playing.add(executor.submit(play, next(deal)))
                    sent += 1
                if not playing: break
                finished, playing = wait(playing, return_when=FIRST_COMPLETED)
            except KeyboardInterrupt:
                if stopping:
                    for process in list(executor._processes.values()): process.terminate()
                    raise
                stopping = True
                say(f'Stopping: waiting for {len(playing)} matches...')
                continue
            for match in finished:
                save(path, match.result())
                done += 1
                if done % 10 == 0 or done == matches:
                    spent = time.perf_counter()-started
                    say(f'{done} matches in {spent/60:.1f} min ({done/spent*3600:.0f} an hour)')
    rounds, records = count(path, current())
    say(f'Done: {done} matches added. The pool now has {rounds} rounds ({records} player records) with this engine.')
    return done


def main():
    parser = argparse.ArgumentParser(description='Play matches with no window and add them to the simulation pool.')
    parser.add_argument('--minutes', type=float, default=60)
    parser.add_argument('--matches', type=int, help='stop after this many matches instead of a time')
    parser.add_argument('--workers', type=int, default=WORKERS)
    args = parser.parse_args()
    try:
        run(minutes=args.minutes, matches=args.matches, workers=max(1, args.workers))
    except KeyboardInterrupt:
        print('Stopped. Finished matches are saved.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
