"""v0.31 (Stage 3d): role telemetry (time on task, escort distance, crossfire), team-call telemetry,
the report tables, and the headless role sweep (which must not touch saved data)."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import contextlib
import io
import json
from pathlib import Path
import random
import tempfile
import unittest
import pygame as pg
from characters import load_roster
from simulation import World
from telemetry import Recorder
from telemetry_reader import read_run
from telemetry_trends import compilation_report
import roles as R
import team_call as C
import tactical_metrics as M
import role_sweep

CLASSES = ['Assault', 'Assault', 'Assault', 'Healer', 'Tank']
ROLES = ['Advance', 'Flank', 'Escort', 'Support', 'Hold']
HERE = Path(__file__).resolve().parent


def matchup(seed, roles_a=None):
    ids = [c.character_id for c in random.Random(seed).sample(load_roster(extra_path=False), 10)]
    a = dict(id='A', name='A', members=ids[:5], classes=CLASSES, revision=1)
    b = dict(id='B', name='B', members=ids[5:], classes=CLASSES, revision=1)
    if roles_a: a['roles'] = roles_a
    return [a, b]


class OnTaskTests(unittest.TestCase):
    def setUp(self):
        self.w = World(5, map_index=2, teams=matchup(5, ROLES))
        self.adv, self.flank, self.escort, self.support, self.hold = self.w.fighters[:5]

    def test_hold_advance_and_flank(self):
        w = self.w
        self.hold.pos = R.home_spot(w, 0, self.hold.home.y)
        self.assertTrue(M.on_task(w, self.hold, 'Hold'))
        self.hold.pos = pg.Vector2(w.width*.9, self.hold.home.y)
        self.assertFalse(M.on_task(w, self.hold, 'Hold'))
        self.adv.pos = pg.Vector2(w.width*.65, w.height/2)
        self.assertTrue(M.on_task(w, self.adv, 'Advance'))
        self.adv.pos = pg.Vector2(w.width*.45, w.height/2)
        self.assertFalse(M.on_task(w, self.adv, 'Advance'))
        C.set_call(w, 0, 'Fall back', 'test')                 # the line drops to the middle
        self.assertTrue(M.on_task(w, self.adv, 'Advance'))
        C.set_call(w, 0, 'Hold', 'test')
        x0, y0, x1, y1 = R.lane_rect(w, self.flank)
        self.flank.pos = pg.Vector2((x0+x1)/2, (y0+y1)/2)
        self.assertTrue(M.on_task(w, self.flank, 'Flank'))
        self.flank.pos = pg.Vector2(w.width/2, w.height/2)
        self.assertFalse(M.on_task(w, self.flank, 'Flank'))

    def test_escort_and_support(self):
        w = self.w
        self.assertIs(self.escort.partner, self.support)        # the Escort guards the Healer
        self.escort.pos = self.support.pos+pg.Vector2(60, 0)
        self.assertTrue(M.on_task(w, self.escort, 'Escort'))
        self.escort.pos = self.support.pos+pg.Vector2(700, 0)
        self.assertFalse(M.on_task(w, self.escort, 'Escort'))
        for f in (self.adv, self.flank, self.escort, self.hold): f.pos = pg.Vector2(w.width*.6, f.pos.y)
        self.support.isolated = False
        self.support.pos = pg.Vector2(w.width*.3, w.height/2)
        self.assertTrue(M.on_task(w, self.support, 'Support'))
        self.support.isolated = True                            # behind, but no ally in reach
        self.assertFalse(M.on_task(w, self.support, 'Support'))
        self.support.isolated = False
        self.support.pos = pg.Vector2(w.width*.8, w.height/2)   # ahead of the front
        self.assertFalse(M.on_task(w, self.support, 'Support'))


class CrossfireTests(unittest.TestCase):
    def test_angle_between_two_lines_onto_one_target(self):
        w = World(3, map_index=1)
        a, b, enemy = w.fighters[0], w.fighters[1], w.fighters[5]
        enemy.pos, a.pos, b.pos = pg.Vector2(500, 350), pg.Vector2(300, 350), pg.Vector2(500, 150)
        a.shot_target, a.shot_time = enemy, w.time
        self.assertIsNone(M.crossfire_angle(w, a))               # nobody else on that enemy
        b.shot_target, b.shot_time = enemy, w.time
        self.assertAlmostEqual(M.crossfire_angle(w, a), 90)
        b.shot_time = w.time-1                                   # b stopped firing a second ago
        self.assertIsNone(M.crossfire_angle(w, a))

    def test_match_fills_role_and_call_numbers_without_changing_play(self):
        teams = matchup(8, ROLES)
        w, plain = World(8, map_index=3, teams=teams), World(8, map_index=3, teams=matchup(8, ROLES))
        for _ in range(120*20):
            w.step()
        t = {f.role: f.tactical for f in w.fighters[:5]}
        self.assertGreater(t['Hold']['role_seconds'], 5)
        self.assertGreater(t['Hold']['on_task_seconds'], 0)
        self.assertGreater(t['Escort']['escort_samples'], 0)
        self.assertTrue(all(f.tactical['role_seconds'] == 0 for f in w.fighters[5:]))   # Team B is all Free
        self.assertTrue(any(f.tactical['crossfire_samples'] for f in w.fighters))
        self.assertAlmostEqual(sum(w.call_seconds[0].values()), w.time, delta=.05)
        self.assertEqual(w.call_mode, [C.AUTO, C.OFF])
        # The same match without looking at the numbers ends up in exactly the same place.
        for _ in range(120*20): plain.step()
        self.assertEqual([f.pos for f in w.fighters], [f.pos for f in plain.fighters])

    def test_losses_are_counted_under_the_current_call(self):
        w = World(4, map_index=1, teams=matchup(4, ROLES))
        C.set_call(w, 0, 'Fall back', 'test')
        w.damage_fighter(w.fighters[0], w.fighters[5], 10_000)
        self.assertEqual(w.call_losses[0], {'Push': 0, 'Hold': 0, 'Fall back': 1})


class RecordTests(unittest.TestCase):
    def test_log_and_history_carry_roles_and_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            logger = Recorder(directory)
            w = World(6, map_index=2, teams=matchup(6, ROLES))
            logger.start(w)
            for _ in range(120*3): w.step(); logger.record(w)
            C.set_call(w, 0, 'Push', '2 up, healthier')
            for _ in range(120*3): w.step(); logger.record(w)
            logger.close()
            records, bad = read_run(logger.path)
            self.assertEqual(bad, 0)
            self.assertEqual(records[0]['roles'][:5], ROLES)
            self.assertEqual(records[0]['call_mode'], [C.AUTO, C.OFF])
            calls = [r for r in records if r['type'] == 'call']
            self.assertEqual([(c['team'], c['call'], c['reason']) for c in calls], [(0, 'Push', '2 up, healthier')])
            snap = next(r for r in records if r['type'] == 'snapshot')
            self.assertEqual(snap['fighters'][4]['role'], 'Hold')
            text = compilation_report(Path(directory)/'character_history.sqlite3', include_partial=True)
            self.assertIn('BY ROLE', text)
            self.assertRegex(text, r'\nHold +1 ')
            self.assertIn('Team-matches: 1 on Auto, 1 with the call Off.', text)
            self.assertIn('Call changes per match: 1.0', text)

    def test_older_records_say_not_measured(self):
        rows = [dict(run='r', seconds=60, kills=1, damage=10, died=0, context=dict(team=0, tactical={}))]
        self.assertIn('available from v0.31.0', M.role_table(rows)[1])
        self.assertIn('available from v0.31.0', M.call_table(rows)[1])


class SweepTests(unittest.TestCase):
    def test_setups_and_jobs(self):
        self.assertEqual(len(role_sweep.SETUPS), 9)
        self.assertEqual(role_sweep.SETUPS['only_flank'][1], ['Free', 'Flank', 'Free', 'Free', 'Free'])
        self.assertEqual(len(role_sweep.jobs(['roles_auto', 'free_vs_free'], 1000, 3, True)), 12)
        self.assertEqual(len(role_sweep.jobs(['roles_auto'], 1000, 3, False)), 3)

    def test_sweep_writes_only_its_own_report(self):
        watched = [HERE/'team_presets.json', HERE/'tournament.json', HERE/'telemetry_runs'/'character_history.sqlite3']
        before = [(p.stat().st_mtime, p.stat().st_size) if p.exists() else None for p in watched]
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            path = role_sweep.main(['--seeds', '1', '--first', '1001', '--setups', 'only_hold',
                                    '--workers', '1', '--out', directory])
            text = path.read_text(encoding='utf-8')
            data = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
            self.assertEqual(sorted(p.suffix for p in Path(directory).iterdir()), ['.json', '.txt'])
        self.assertIn('only_hold', text)
        self.assertIn('Hold ', text)
        self.assertEqual([m['swapped'] for m in data['matches']], [False, True])
        self.assertEqual([(p.stat().st_mtime, p.stat().st_size) if p.exists() else None for p in watched], before)


if __name__ == '__main__': unittest.main()
