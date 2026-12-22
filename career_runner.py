"""Career mode (v0.50): play fixtures in background processes (career_worker.py) while the game runs.

poll() is called once a frame: it starts waiting jobs (up to WORKERS at once), collects finished ones and
returns their results. A worker that fails, or runs longer than LIMIT, is tried once more; then its key goes to
`failed` (the reason to `errors`) and stays there until the job is added again. Job files live in a temporary
folder of their own, removed when the runner stops.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WORKER = Path(__file__).with_name('career_worker.py')
WORKERS = max(1, min(8, (os.cpu_count() or 2)-1))
TRIES = 2
LIMIT = 600      # v1.14.1: seconds before a worker counts as stuck (a match takes about a minute)


class Runner:
    def __init__(self, workers=WORKERS, command=None, limit=LIMIT):
        self.workers, self.limit = workers, limit
        self.command = command or [sys.executable, str(WORKER)]
        self.waiting = []        # (key, job, tries)
        self.running = {}        # key -> (process, job, tries, out path, start time)
        self.folder = None
        self.failed = []         # keys that failed every try ...
        self.errors = {}         # ... and why: key -> the last line the worker printed

    def busy(self, key=None):
        if key is None: return bool(self.waiting or self.running)
        return key in self.running or any(k == key for k, _, _ in self.waiting)

    def count(self):
        return len(self.waiting)+len(self.running)

    def add(self, key, job):
        if self.busy(key): return
        if key in self.failed: self.failed.remove(key)
        self.waiting.append((key, job, 0))

    def _start(self, key, job, tries):
        if self.folder is None: self.folder = Path(tempfile.mkdtemp(prefix='gravity_career_'))
        name = str(key).replace('/', '_')
        job_path, out_path = self.folder/f'{name}.job.json', self.folder/f'{name}.out.json'
        if out_path.exists(): out_path.unlink()
        job_path.write_text(json.dumps(job), encoding='utf-8')
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        with out_path.with_suffix('.err').open('wb') as errors:
            process = subprocess.Popen(self.command+[str(job_path), str(out_path)], cwd=str(WORKER.parent),
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errors,
                                       creationflags=flags)
        self.running[key] = (process, job, tries, out_path, time.monotonic())

    @staticmethod
    def _reason(process, out_path):
        """Why a worker failed: the last line it printed, else its exit code."""
        try:
            lines = out_path.with_suffix('.err').read_text(encoding='utf-8', errors='replace').strip().splitlines()
        except OSError:
            lines = []
        return lines[-1] if lines else f'exit code {process.returncode}, no result'

    def poll(self):
        """Start what fits, collect what finished: a list of (key, result)."""
        done = []
        for key, (process, job, tries, out_path, started) in list(self.running.items()):
            stuck = process.poll() is None and time.monotonic()-started > self.limit
            if stuck:
                process.kill()
                process.wait(timeout=5)
            if process.poll() is None: continue
            del self.running[key]
            result = None
            if not stuck and process.returncode == 0 and out_path.exists():
                try:
                    result = json.loads(out_path.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    result = None
            if result is not None: done.append((key, result))
            elif tries+1 < TRIES: self.waiting.append((key, job, tries+1))
            else:
                self.failed.append(key)
                self.errors[key] = f'no result after {self.limit:.0f} s' if stuck else self._reason(process, out_path)
        while self.waiting and len(self.running) < self.workers:
            key, job, tries = self.waiting.pop(0)
            self._start(key, job, tries)
        return done

    def stop(self):
        """Stop every worker and remove the job folder (called when a career closes or the game quits)."""
        for process, *_ in self.running.values():
            if process.poll() is None: process.kill()
        for process, *_ in self.running.values():
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        self.running, self.waiting, self.failed, self.errors = {}, [], [], {}
        if self.folder is not None: shutil.rmtree(self.folder, ignore_errors=True)
        self.folder = None
