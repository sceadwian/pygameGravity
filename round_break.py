"""The break between rounds of a three-round match (v0.34, Stage 5b).

Shows the round just played, the survivor points so far and both squads. Click a starter and then a
substitute of the same team (or the other way round) to swap them for the next round. Tactics stay
on the top-bar pills and the G page. Drawing and clicks only: the series does the bookkeeping."""
import pygame as pg
import theme as T
from portrait_manager import portrait_label
from fighter_classes import SHORT as CLASS_SHORT, COLORS as CLASS_COLORS
from match_series import substitute
from roles import preset_roles, COLORS as ROLE_COLORS
from teams import preset_bench, preset_classes

W, H = 940, 620                    # v1.2: room for a bench of five
BENCH_ROWS = 5


class RoundBreak:
    def __init__(self, names):
        self.names = names      # competitor id -> display name (bench players are not in the world)
        self.pick = None        # (side, 'starter' | 'bench', index) waiting for its swap partner
        self.message = ''
        self.rects = {}

    def reset(self):
        self.pick, self.message = None, ''

    def layout(self, arena):
        box = pg.Rect(0, 0, min(W, arena.w-20), min(H, arena.h-20))
        box.center = arena.center
        r = {'box': box}
        half = (box.w-60)//2
        for side in (0, 1):
            x = box.x+24+side*(half+12)
            r[('col', side)] = pg.Rect(x, box.y+150, half, 330)
            for i in range(5): r[('starter', side, i)] = pg.Rect(x, box.y+198+i*30, half, 28)
            for i in range(BENCH_ROWS): r[('bench', side, i)] = pg.Rect(x, box.y+372+i*30, half, 28)
        r['next'] = pg.Rect(box.x+24, box.bottom-52, 220, 36)
        r['stats'] = pg.Rect(box.x+256, box.bottom-52, 160, 36)
        r['report'] = pg.Rect(box.x+428, box.bottom-52, 120, 36)
        r['hide'] = pg.Rect(box.x+560, box.bottom-52, 110, 36)
        self.rects = r
        return r

    # --- input ------------------------------------------------------------------
    def click(self, series, mouse):
        """Returns 'next', 'stats', 'report', 'hide' or None (a pick or swap, or nothing)."""
        r = self.rects
        for name in ('next', 'stats', 'report', 'hide'):
            if r[name].collidepoint(mouse): return name
        for side in (0, 1):
            team = series.teams[side]
            for kind, count in (('starter', 5), ('bench', BENCH_ROWS)):
                for i in range(count):
                    if not r[(kind, side, i)].collidepoint(mouse): continue
                    if team is None:
                        self.message = 'A random side has no bench.'
                        return None
                    if kind == 'bench' and i >= len(preset_bench(team)[0]): return None
                    self.choose(series, (side, kind, i))
                    return None
        return None

    def choose(self, series, pick):
        if self.pick == pick:
            self.pick = None
            return
        if self.pick and self.pick[0] == pick[0] and self.pick[1] != pick[1]:
            side = pick[0]
            slot = pick[2] if pick[1] == 'starter' else self.pick[2]
            bench_index = pick[2] if pick[1] == 'bench' else self.pick[2]
            team = series.teams[side]
            out, sub = team['members'][slot], preset_bench(team)[0][bench_index]
            series.teams[side] = substitute(team, slot, bench_index)
            self.pick = None
            self.message = f'{self.names.get(out, out)} off, {self.names.get(sub, sub)} on for round {len(series.rounds)+1}.'
            return
        self.pick = pick
        self.message = ('Now click a substitute to bring on.' if pick[1] == 'starter'
                        else 'Now click the starter to take off.')

    # --- drawing ----------------------------------------------------------------
    def draw(self, canvas, series, presets):
        """Call layout(arena) first (main does it every frame)."""
        r = self.rects
        box = r['box']
        last = series.rounds[-1]
        win = T.TEAMS[last['winner']] if last['winner'] is not None else T.INK
        names = [(p['name'] if p else 'Random draft') for p in presets]
        canvas.panel(box, color=T.BG_TOP, border=T.mix(T.BORDER_HI, win, .6), radius=14)
        canvas.rect(win, (box.x+40, box.y+1, box.w-80, 3), border_radius=1)
        text = canvas.text
        cx = box.centerx
        text(f'ROUND {last["round"]} OF {series.total}', (cx, box.y+12), 11, T.MUTED, 'head', 'center')
        if last['winner'] is None:
            title = 'ROUND DRAWN  /  0 : 0'
        else:
            title = f'{names[last["winner"]].upper()} WIN THE ROUND  /  +{max(last["points"])}'
        text(title, (cx, box.y+38), 26, win, 'head', 'center')
        result = last['result']
        how = ('Took the Core' if 'TAKES THE CORE' in result else 'Core time at the limit' if 'CORE TIME' in result else
               'Core level at the limit' if 'CORE LEVEL' in result else 'Time limit' if 'TIME' in result else
               'Double elimination' if 'DOUBLE' in result else 'Elimination')
        if series.mode == 'core':
            core = last.get('core', (0, 0))
            how += f'  /  Core {core[0]:.1f} : {core[1]:.1f} s'
        text(how+f'  /  {last["time"]:.0f} s  /  every round starts at full health',
             (cx, box.y+64), 12, T.MUTED, 'head', 'center')
        # Survivor points so far, and one chip per round.
        a, b = series.points()
        text(names[0][:22], (cx-70, box.y+98), 16, T.TEAMS[0], 'head', 'midright')
        text(f'{a} : {b}', (cx, box.y+98), 30, T.INK, 'head', 'center')
        text(names[1][:22], (cx+70, box.y+98), 16, T.TEAMS[1], 'head', 'midleft')
        x = cx-3*64//2
        for k in range(series.total):
            chip = pg.Rect(x+k*64, box.y+120, 58, 20)
            if k < len(series.rounds):
                rd = series.rounds[k]
                color = T.TEAMS[rd['winner']] if rd['winner'] is not None else T.MUTED
                canvas.chip(chip, f'{rd["points"][0]}:{rd["points"][1]}', color, size=10)
            else:
                canvas.chip(chip, f'R{k+1}', T.FAINT, size=10)
        for side in (0, 1):
            self.draw_side(canvas, series, side, last, names[side])
        canvas.button(r['next'], f'Enter  Start round {len(series.rounds)+1}', 'primary', size=14, align='center')
        canvas.button(r['stats'], 'S  Fighter stats', size=13, align='center')
        canvas.button(r['report'], 'V  Report', size=13, align='center')
        canvas.button(r['hide'], 'H  Hide', 'ghost', size=13, align='center')
        hint = self.message or 'Substitutions: click a starter, then a substitute of the same team.'
        text(hint[:80], (box.right-24, box.bottom-68), 12, T.AMBER if self.message else T.MUTED, 'head', 'midright')

    def draw_side(self, canvas, series, side, last, name):
        r = self.rects
        text = canvas.text
        col = r[('col', side)]
        color = T.TEAMS[side]
        team = series.teams[side]
        text(name[:26].upper(), (col.x, col.y), 13, color, 'head')
        text('STARTERS  /  last round', (col.x, col.y+24), 10, T.MUTED, 'head')
        lines = {f['id']: f for f in last['fighters'][side]}
        if team is None:
            members = last['lineups'][side]
            classes = [lines[cid]['cls'] for cid in members]
            roles, bench, bench_classes = ['Free']*5, [], []
        else:
            members, classes, roles = team['members'], preset_classes(team), preset_roles(team)
            bench, bench_classes = preset_bench(team)
        for i, cid in enumerate(members):
            self.row(canvas, r[('starter', side, i)], color, f'{i+1}', cid, classes[i],
                     self.pick == (side, 'starter', i), lines.get(cid), roles[i])
        y = r[('bench', side, 0)].y-18
        text('BENCH' if team is not None else 'BENCH  /  a random side has none', (col.x, y), 10, T.MUTED, 'head')
        rows = max(3, min(BENCH_ROWS, len(bench)))        # v1.2: tournament benches keep three rows
        for i in range(rows):
            rect = r[('bench', side, i)]
            if i < len(bench):
                self.row(canvas, rect, color, f'S{i+1}', bench[i], bench_classes[i],
                         self.pick == (side, 'bench', i), lines.get(bench[i]), None)
            else:
                canvas.rect(T.BORDER, rect, 1, border_radius=6)
                text(f'S{i+1}  empty', (rect.x+12, rect.centery), 12, T.FAINT, 'head', 'midleft')

    def row(self, canvas, rect, color, tag, cid, cls, picked, line, role):
        text = canvas.text
        hot = canvas.hover(rect)
        canvas.rect(T.mix(T.RAISED, color, .22) if picked else (T.HOVER if hot else T.RAISED), rect, border_radius=6)
        canvas.rect(color if picked else T.BORDER, rect, 2 if picked else 1, border_radius=6)
        text(tag, (rect.x+10, rect.centery), 12, T.FAINT, 'head', 'midleft')
        portrait_label(canvas, cid, self.names.get(cid, cid), rect.x+32, rect.centery, 24, rect.x+158, 13, T.INK)
        text(CLASS_SHORT[cls], (rect.x+170, rect.centery), 12, CLASS_COLORS[cls], 'head', 'center')
        if role and role != 'Free':
            text(role, (rect.x+188, rect.centery), 10, ROLE_COLORS[role], 'head', 'midleft')
        if line:
            status = 'up' if line['alive'] else 'down'
            text(f'{line["kills"]}K  {line["damage"]:.0f}', (rect.right-56, rect.centery), 12, T.MUTED, 'mono', 'midright')
            text(status, (rect.right-10, rect.centery), 11, T.GOOD if line['alive'] else T.DANGER, 'head', 'midright')
        elif tag[0] != 'S':
            text('coming on', (rect.right-10, rect.centery), 11, T.ACCENT, 'head', 'midright')
