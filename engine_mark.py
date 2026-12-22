"""v1.6.0: a short mark for the fighting engine, so statistics only mix matches fought under the same rules.

The mark is a hash of the files that decide how a fight goes (FILES). Comments, docstrings, blank lines and line
endings are left out, so a comment or a screen change keeps the mark; any change to the fighting code or its numbers
makes a new one. Every saved record carries the mark it was played with (engine_of). Records saved before v1.6.0
have none and count as an older engine.

A match played with moved sliders (launch power, grip, bounce, traffic), rifles off, or without class powers or
personality is not the standard engine: its mark ends in CUSTOM.
"""
import ast
from dataclasses import asdict
from functools import lru_cache
import hashlib
import io
from pathlib import Path
import tokenize

HERE = Path(__file__).resolve().parent
FILES = ('abilities.py', 'arena_maps.py', 'characters.py', 'core_mode.py', 'fighter_classes.py', 'focus.py', 'grenades.py', 'melee.py',
         'navigation.py', 'personality.py', 'powers.py', 'rifle.py', 'roles.py', 'shock.py', 'simulation.py', 'sling.py',
         'tactics.py', 'team_call.py', 'terrain.py')
CUSTOM = '+custom'


def code_only(source):
    """The source without comments, docstrings, blank lines and trailing spaces."""
    lines = source.replace('\r\n', '\n').split('\n')
    for token in tokenize.generate_tokens(io.StringIO('\n'.join(lines)).readline):
        if token.type == tokenize.COMMENT:
            row, col = token.start
            lines[row-1] = lines[row-1][:col]
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) or not node.body: continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
            # A docstring that shares its line with code ('def f(): "text"') stays: only whole lines are dropped.
            if not lines[first.lineno-1][:first.col_offset].strip():
                for row in range(first.lineno-1, first.end_lineno): lines[row] = ''
    return '\n'.join(line.rstrip() for line in lines if line.strip())


def mark_of(folder=HERE, files=FILES):
    digest = hashlib.sha256()
    for name in files:
        digest.update(f'{name}\n{code_only((Path(folder)/name).read_text(encoding="utf-8"))}\n'.encode('utf-8'))
    return digest.hexdigest()[:12]


@lru_cache(maxsize=1)
def current():
    """The mark of the engine this process runs (worked out once)."""
    return mark_of()


def engine_of(world):
    """The mark to store with a match: the engine, plus CUSTOM when the match did not use its standard settings."""
    from simulation import Settings
    standard = asdict(world.settings) == asdict(Settings()) and world.powers and world.personality
    return current()+('' if standard else CUSTOM)
