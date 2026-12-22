"""v1.6.0: career matches save their records, every record carries the engine mark, and the simulation pool."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import contextlib
import io
import json
import random
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import pygame as pg
import career_worker
import engine_mark
import simulation_batch
import simulation_pool as P
from career_stats import CareerStore, career_report
from career_ui import CareerScreen
from characters import load_roster
from paint import Painter
from simulation import Settings, World
from stats_screen import StatsScreen
from telemetry import Recorder
from telemetry_trends import (ANY, SIMULATED, WATCHED, basic_records, compilation_report, hidden_records,
                              load_observations)

HERE = Path(__file__).resolve().parent


def click(rect, button=1):
    return pg.event.Event(pg.MOUSEBUTTONDOWN, button=button, pos=pg.Rect(rect).center)


def finished(seed=5, teams=None, ticks=240, **kw):
    world = World(seed, teams=teams, **kw)
    for _ in range(ticks): world.step()
    world.round_over = True
    return world


class Folder(unittest.TestCase):
    def setUp(self):
        pg.init()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder/'character_history.sqlite3'
        self.pool = P.pool_path(self.path)

    def old_record(self):
        """One watched round as v0.27 saved it: no engine mark."""
        CareerStore(self.path).update('20261203T000000_old.jsonl', finished(9), '0.27.0', set())
        db = sqlite3.connect(self.path)
        for run, cid, settings in db.execute("SELECT run, character_id, settings FROM observations WHERE version='0.27.0'").fetchall():
            context = json.loads(settings)
            del context['engine']
            db.execute('UPDATE observations SET settings=? WHERE run=? AND character_id=?', (json.dumps(context), run, cid))
        db.commit()
        db.close()


class SavingTests(Folder):
    def clubs(self):
        """Two teams as Career.preset makes them: no 'revision'."""
        ids = [c.character_id for c in load_roster()]
        classes = ['Tank', 'Healer', 'Assault', 'Assault', 'Sniper']
        return [dict(id=f'club-{i}', name=f'Club {i}', members=ids[i*5:i*5+5], classes=classes) for i in (0, 1)]

    def test_watched_career_match_is_saved(self):
        recorder = Recorder(self.folder)
        world = World(4, teams=self.clubs())
        recorder.start(world)
        for _ in range(200):
            world.step()
            recorder.record(world)
        world.round_over = True
        recorder.close()
        self.assertEqual(recorder.error, '')
        rows = load_observations(self.path)
        self.assertEqual(len(rows), 10)
        self.assertEqual({r['context']['team_name'] for r in rows}, {'Club 0', 'Club 1'})
        self.assertEqual({r['context']['team_revision'] for r in rows}, {None})

    def test_failed_save_is_reported_and_the_next_round_tries_again(self):
        recorder = Recorder(self.folder)
        with contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(CareerStore, 'update', side_effect=KeyError('revision')):
                recorder.start(finished())
                recorder.close()
        self.assertIn('KeyError', recorder.error)
        recorder.start(finished(6))
        recorder.close()
        self.assertEqual(recorder.error, '')
        self.assertEqual(len(load_observations(self.path)), 10)

    def test_main_shows_the_problem(self):
        source = (HERE/'main.py').read_text(encoding='utf-8')
        self.assertIn('telemetry.error or pool.error', source)
        self.assertIn('    draw_save_error(canvas)\n', source)
        self.assertIn('menu.career.on_pool = pool.add', source)


class EngineMarkTests(Folder):
    def copy(self):
        for name in engine_mark.FILES: shutil.copy(HERE/name, self.folder/name)

    def test_mark_follows_the_fighting_code_only(self):
        self.copy()
        self.assertEqual(engine_mark.mark_of(self.folder), engine_mark.current())
        path = self.folder/'powers.py'
        source = path.read_text(encoding='utf-8')
        path.write_bytes(('# a note\n\n'+source).replace('\n', '\r\n').encode('utf-8'))
        self.assertEqual(engine_mark.mark_of(self.folder), engine_mark.current())      # comment, blank, line endings
        path.write_text(source+'\nEXTRA = 1\n', encoding='utf-8')
        self.assertNotEqual(engine_mark.mark_of(self.folder), engine_mark.current())

    def test_every_number_counts(self):
        self.copy()
        path = self.folder/'fighter_classes.py'
        source = path.read_text(encoding='utf-8')
        self.assertIn('HEAL_RANGE = ', source)
        path.write_text(source.replace('HEAL_RANGE = ', 'HEAL_RANGE = 1+', 1), encoding='utf-8')
        self.assertNotEqual(engine_mark.mark_of(self.folder), engine_mark.current())

    def test_code_only(self):
        self.assertEqual(engine_mark.code_only('"""doc"""\nA = "#1"  # one\n\ndef f():\n    """Two\n    lines."""\n    return 1\n'),
                         'A = "#1"\ndef f():\n    return 1')

    def test_files_cover_what_the_simulation_imports(self):
        """A new module the fighting code imports must be listed (or left out here on purpose)."""
        import ast
        known = set(engine_mark.FILES) | {'tactical_metrics.py', 'teams.py', 'theme.py'}      # measuring, drafting, colours
        for name in engine_mark.FILES:
            for node in ast.walk(ast.parse((HERE/name).read_text(encoding='utf-8'))):
                found = ([a.name for a in node.names] if isinstance(node, ast.Import) else
                         [node.module] if isinstance(node, ast.ImportFrom) else [])
                for module in found:
                    if (HERE/f'{module}.py').exists(): self.assertIn(f'{module}.py', known, f'{name} imports {module}')

    def test_moved_sliders_are_not_the_standard_engine(self):
        self.assertEqual(engine_mark.engine_of(World(1)), engine_mark.current())
        for world in (World(1, Settings(grip=.5)), World(1, powers=False), World(1, personality=False)):
            self.assertTrue(engine_mark.engine_of(world).endswith(engine_mark.CUSTOM))

    def test_old_records_are_kept_but_hidden(self):
        self.old_record()
        CareerStore(self.path).update('20261218T000000_new.jsonl', finished(), '1.6.0', set())
        self.assertEqual({r['version'] for r in load_observations(self.path)}, {'1.6.0'})
        self.assertEqual({r['version'] for r in load_observations(self.path, engine=ANY)}, {'0.27.0', '1.6.0'})
        self.assertEqual(hidden_records(self.path), 10)


class PoolTests(Folder):
    def setUp(self):
        super().setUp()
        CareerStore(self.path).update('20261218T000000_seen.jsonl', finished(), '1.6.0', set())
        P.save(self.pool, P.rows_of(finished(8), P.BATCH))

    def test_sources(self):
        self.assertEqual([len(load_observations(self.path, source=s)) for s in ('both', WATCHED, SIMULATED)], [20, 10, 10])
        self.assertEqual({r['source'] for r in load_observations(self.path)}, {None, P.BATCH})
        self.assertEqual(P.count(self.pool), (1, 10))
        self.assertEqual(P.count(self.pool, 'another'), (0, 0))
        self.assertEqual(len(basic_records(self.path)), 20)
        self.assertIn('Matches: simulated', compilation_report(self.path, source=SIMULATED))
        self.assertIn('Matches: watched and simulated', career_report(self.path))

    def test_pool_from_another_engine_is_hidden(self):
        with mock.patch('simulation_pool.engine_of', return_value='older'):
            P.save(self.pool, P.rows_of(finished(10), P.BATCH))
        self.assertEqual(len(load_observations(self.path, source=SIMULATED)), 10)
        self.assertEqual(hidden_records(self.path), 10)

    def test_only_the_newest_pool_records_are_read(self):
        P.save(self.pool, P.rows_of(finished(11), P.BATCH, run='20991231T000000_late.sim'))
        with mock.patch('telemetry_trends.POOL_LIMIT', 10):
            self.assertEqual({r['run'] for r in load_observations(self.path, source=SIMULATED)}, {'20991231T000000_late.sim'})

    def test_writer_keeps_rows_until_they_can_be_saved(self):
        writer = P.PoolWriter(self.folder/'other.sqlite3')
        rows = P.rows_of(finished(12), P.CAREER)
        with contextlib.redirect_stdout(io.StringIO()):
            with mock.patch('simulation_pool.save', side_effect=sqlite3.OperationalError('locked')): writer.add(rows)
        self.assertIn('locked', writer.error)
        writer.add(P.rows_of(finished(13), P.CAREER))
        self.assertEqual((writer.error, P.count(writer.path)), ('', (2, 20)))
        off = P.PoolWriter(self.folder/'off.sqlite3', enabled=False)
        off.add(rows)
        self.assertFalse(off.path.exists())

    def test_statistics_screen_choices(self):
        self.old_record()
        s = StatsScreen(self.path)
        s.open()
        self.assertEqual((len(s.rows), s.hidden, s.versions), (20, 10, sorted({r['version'] for r in s.rows}, key=lambda v: [int(n) for n in v.split('.')])))
        s.handle(click(s.filters['source']), s.filters['source'].center)
        self.assertEqual((s.source, len(s.rows)), (WATCHED, 10))
        s.handle(click(s.filters['source']), s.filters['source'].center)
        self.assertEqual((s.source, len(s.rows)), (SIMULATED, 10))
        s.handle(click(s.filters['source']), s.filters['source'].center)
        s.handle(click(s.filters['engine']), s.filters['engine'].center)
        self.assertEqual((s.engine, len(s.rows), s.hidden), (ANY, 30, 0))
        self.assertIn('ALL engines', '\n'.join(s.lines))
        s.version = '0.27.0'
        s.handle(click(s.filters['engine']), s.filters['engine'].center)      # back: that version has no current records
        self.assertIsNone(s.version)
        rects = list(s.filters.values())
        self.assertTrue(all(not a.colliderect(b) for i, a in enumerate(rects) for b in rects[i+1:]))
        s.draw(Painter(pg.Surface((1440, 860)), mouse=s.filters['source'].center))

    def test_empty_screen_names_the_hidden_records(self):
        folder = self.folder/'sub'
        folder.mkdir()
        self.path = folder/'character_history.sqlite3'
        self.old_record()
        s = StatsScreen(self.path)
        s.open()
        self.assertEqual((s.rows, s.hidden), ([], 10))
        self.assertIn('10 records from other engines are hidden', '\n'.join(s.lines))
        s.draw(Painter(pg.Surface((1440, 860))))


class CareerPoolTests(Folder):
    def job(self, fmt='single'):
        ids = [c.character_id for c in load_roster()]
        classes = ['Tank', 'Healer', 'Assault', 'Assault', 'Assault']
        teams = [dict(id=f'club-{i}', name=f'Club {i}', members=ids[i*5:i*5+5], classes=classes) for i in (0, 1)]
        return dict(format=fmt, mode='elimination', seed=5, arena=0, teams=teams)

    def test_worker_returns_records_only_when_asked(self):
        plain = career_worker.play(self.job())
        self.assertNotIn('pool', plain)
        full = career_worker.play(dict(self.job(), pool=True))
        rows = full.pop('pool')
        self.assertEqual(full, plain)                        # recording changes nothing in the match
        self.assertEqual(len(rows), 10)
        P.save(self.pool, json.loads(json.dumps(rows)))      # through JSON, as from the worker process
        saved = load_observations(self.path)
        self.assertEqual((len(saved), {r['source'] for r in saved}), (10, {P.CAREER}))
        self.assertEqual(sum(r['kills'] for r in saved), sum(plain['kills']))

    def test_career_screen_passes_the_records_on(self):
        class FakeRunner:
            failed = []
            def __init__(self): self.results = []
            def poll(self):
                out, self.results = self.results, []
                return out
            def busy(self, key=None): return True
            def add(self, key, job): pass
            def stop(self): pass
        screen = CareerScreen.__new__(CareerScreen)
        screen.runner, screen.on_pool, saved = FakeRunner(), None, []
        screen.c = mock.Mock(control=None, matchday=1, data=dict(id='abcdefgh1', season=1), fixtures=[dict(matchday=1)])
        screen.c.record.return_value = True
        screen.save = lambda: None
        result = dict(winner=0, pool=[['row']])
        screen.on_pool = saved.extend
        screen.runner.results = [('abcdefgh-s1-0', result)]
        screen.tick()
        self.assertEqual(saved, [['row']])
        screen.c.record.assert_called_once_with(0, dict(winner=0))      # nothing extra goes into the saved career


class BatchTests(Folder):
    def test_everybody_is_dealt_before_anyone_plays_again(self):
        ids = [f'P{i}' for i in range(43)]
        deal = simulation_batch.jobs(ids, random.Random(1))
        matches = [next(deal) for _ in range(43)]      # 430 places: ten each
        counts = {i: sum(i in m[0] for m in matches) for i in ids}
        self.assertTrue(all(len(set(m[0])) == 10 for m in matches))
        self.assertEqual(set(counts.values()), {10})
        self.assertEqual({m[2] for m in matches}, {'elimination', 'core'})
        self.assertNotIn(4, {m[3] for m in matches})

    def test_batch_fills_the_pool(self):
        said = []
        self.assertEqual(simulation_batch.run(self.pool, matches=2, workers=2, seed=4, say=said.append), 2)
        rows = load_observations(self.path)
        self.assertEqual((len(rows), {r['source'] for r in rows}), (20, {P.BATCH}))
        self.assertTrue(all(r['context']['engine'] == engine_mark.current() for r in rows))
        self.assertFalse(self.path.exists())                 # the history of watched matches is not created
        self.assertIn('2 matches added', said[-1])


if __name__ == '__main__': unittest.main()
