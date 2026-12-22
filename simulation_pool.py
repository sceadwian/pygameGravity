"""v1.6.0: the simulation pool, records of matches nobody watched (career background matches, tournament matches
simulated without drawing, and simulation_batch.py).

It is one file next to the character history, telemetry_runs/simulation_pool.sqlite3, so the history of watched
matches is never touched by it. Like the history it holds one row per fighter per round, with the same fields plus
two columns: the engine mark (engine_mark.py) and where the match came from. There are no frame-by-frame files.
Deleting the file only empties the pool.
"""
from datetime import datetime, timezone
from pathlib import Path
import uuid
from career_stats import COLUMNS, database, world_rows
from engine_mark import engine_of

POOL_NAME = 'simulation_pool.sqlite3'
CAREER, TOURNAMENT, BATCH = 'career', 'tournament', 'batch'
KEEP_WAITING = 5000      # rows kept for another try when the file cannot be written


def pool_path(history_path):
    return Path(history_path).with_name(POOL_NAME)


def run_name():
    """Like a recording's file name, so every list sorts by time."""
    return f'{datetime.now(timezone.utc):%Y%m%dT%H%M%S}_{uuid.uuid4().hex[:8]}.sim'


def rows_of(world, source, run=None):
    """The finished round as pool rows (lists, so a worker process can send them as JSON)."""
    from version import VERSION
    engine = engine_of(world)
    return [list(row)+[engine, source] for row in world_rows(run or run_name(), world, VERSION, set())]


def save(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with database(path) as db:
        db.execute(f'CREATE TABLE IF NOT EXISTS observations ({COLUMNS}, engine TEXT, source TEXT, '
                   'PRIMARY KEY(run, character_id))')
        db.execute('CREATE INDEX IF NOT EXISTS by_engine ON observations(engine, run)')
        db.executemany('INSERT OR REPLACE INTO observations VALUES ('+','.join('?'*20)+')', rows)


def count(path, engine=None):
    """(rounds, records) in the pool, for one engine mark or all of them."""
    if not Path(path).exists(): return 0, 0
    with database(path) as db:
        return db.execute('SELECT COUNT(DISTINCT run), COUNT(*) FROM observations'+(' WHERE engine=?' if engine else ''),
                          (engine,) if engine else ()).fetchone()


class PoolWriter:
    """Saves rows as they arrive. Rows that cannot be saved wait for the next try; `error` says why."""
    def __init__(self, path, enabled=True):
        self.path, self.enabled = Path(path), enabled
        self.waiting, self.error = [], ''

    def add(self, rows):
        if not self.enabled or not rows: return
        self.waiting = (self.waiting+list(rows))[-KEEP_WAITING:]
        try:
            save(self.path, self.waiting)
            self.waiting, self.error = [], ''
        except Exception as exc:      # a record problem must never stop a match
            self.error = f'{type(exc).__name__}: {exc}'
            print('Simulation pool not saved:', self.error)
