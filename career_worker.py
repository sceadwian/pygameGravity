"""Career mode (v0.50): play one match headless in its own process and write its result.

Run by career_runner: python career_worker.py JOB.json OUT.json
JOB holds format, mode, seed, arena and both teams (presets); OUT gets career.result_of(...) as JSON.
v1.6: with "pool" in the job, the result also carries 'pool': a record per fighter per round for the simulation
pool. The game saves them (one writer), so a worker never opens a database.
A separate script, so the game window is never re-opened by a worker (Windows starts processes fresh).
"""
import json
import os
import sys

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')


def play(job):
    from simulation import World, Settings
    from match_series import Series
    import career
    from simulation_pool import rows_of, CAREER
    records = []
    series = Series(job['format'], job['seed'], job['arena'], job['teams'], job['mode'])
    while True:
        seed, teams, draft_seed = series.world_args()
        world = World(seed, Settings(), series.map_index, teams, draft_seed=draft_seed, mode=series.mode)
        world.series = series.info()
        while not world.round_over: world.step()
        series.record(world)
        if job.get('pool'): records += rows_of(world, CAREER)
        if series.over():
            result = career.result_of(world, series)
            return dict(result, pool=records) if job.get('pool') else result


def main(argv):
    job_path, out_path = argv[1], argv[2]
    with open(job_path, encoding='utf-8') as file: job = json.load(file)
    result = play(job)
    temp = out_path+'.tmp'
    with open(temp, 'w', encoding='utf-8') as file: json.dump(result, file)
    os.replace(temp, out_path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
