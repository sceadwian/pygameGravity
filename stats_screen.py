"""Statistics screens (v0.24, UI makeover part U4).

Career history and team history as tabs: sortable tables with a bar in every number cell,
filter chips (partial rounds, human-involved runs, engine version, arena) and small charts
(player profile against the average, trend columns, time per intention, team form). The old
text report is kept as the last tab, so nothing from the earlier screen is lost.

All numbers come from telemetry_trends.metrics() over the saved observations; this module only
groups and draws them.
"""
import sqlite3
from collections import Counter, defaultdict
import pygame as pg
import theme as T
from portrait_manager import draw_portrait, fit_label, portrait_label
from telemetry_trends import (ANY, BOTH, CURRENT, SIMULATED, WATCHED, compilation_report, group_by, hidden_records,
                              metrics, read_records, select)
from teams import team_report
from career_stats import group_matches
from fighter_classes import SHORT as CLASS_SHORT, COLORS as CLASS_COLORS

CONTENT = pg.Rect(56, 206, 1328, 554)
ROW_H = 26
REPORT_LINES = 28

CAREER_TABS = (('players', 'Players'), ('classes', 'Classes'), ('arenas', 'Arenas'), ('versions', 'Versions'),
               ('trend', 'Trend'), ('report', 'Full report'))
TEAM_TABS = (('overview', 'Overview'), ('matches', 'Matches'), ('players', 'Players'), ('revisions', 'Revisions'),
             ('arenas', 'Arenas'), ('report', 'Full report'))

# (key, heading, width, format). Every column is a rate or a count; bars are scaled to the column's top value.
GROUP_COLUMNS = (('runs', 'Runs', 62, '{:.0f}'), ('minutes', 'Min', 68, '{:.1f}'), ('shots_min', 'Shots/m', 84, '{:.1f}'),
                 ('hit_rate', 'Hit%', 70, '{:.1f}'), ('damage_min', 'Dmg/m', 80, '{:.0f}'),
                 ('kills_min', 'K/m', 70, '{:.2f}'), ('death_rate', 'Death%', 78, '{:.0f}'))
CLASS_COLUMNS = (('observations', 'Obs', 70, '{:.0f}'), ('minutes', 'Min', 70, '{:.0f}'), ('damage_min', 'Dmg/m', 92, '{:.0f}'),
                 ('taken_min', 'Taken/m', 96, '{:.0f}'), ('kills_min', 'K/m', 80, '{:.2f}'), ('death_rate', 'Death%', 90, '{:.0f}'),
                 ('heal_min', 'Heal/m', 90, '{:.0f}'), ('self_min', 'Self/m', 86, '{:.0f}'), ('block_min', 'Block/m', 96, '{:.0f}'),
                 ('saves_run', 'Saves', 80, '{:.2f}'))
TREND_METRICS = (('damage_min', 'Dmg/m', '{:.0f}'), ('hit_rate', 'Hit%', '{:.1f}'), ('kills_min', 'K/m', '{:.2f}'),
                 ('death_rate', 'Death%', '{:.0f}'), ('shots_min', 'Shots/m', '{:.1f}'))
PROFILE = (('hit_rate', 'Hit%', '{:.1f}'), ('damage_min', 'Dmg/m', '{:.0f}'), ('kills_min', 'K/m', '{:.2f}'),
           ('shots_min', 'Shots/m', '{:.1f}'), ('death_rate', 'Death%', '{:.0f}'))
RATINGS = ('aim', 'grip', 'launch', 'mobility', 'handling', 'judgment', 'aggression', 'durability')
INTENTION_COLORS = ((96, 160, 255), (255, 140, 99), (166, 226, 74), (226, 100, 236), (250, 210, 80),
                    (38, 186, 160), (255, 108, 164), (190, 220, 255))
OUTCOME_COLORS = {'WIN': T.GOOD, 'DRAW': T.MUTED, 'LOSS': T.DANGER, 'UNFINISHED': T.FAINT}
DEFAULT_SORT = {'players': ('damage_min', True), 'classes': ('label', False), 'arenas': ('label', False),
                'versions': ('version', False), 'revisions': ('label', False)}


def version_key(value):
    return tuple(int(p) if p.isdigit() else -1 for p in str(value).split('.'))


def fmt(value, pattern):
    return '--' if value is None else pattern.format(value)


def run_time(run):
    """'20261202T083445_303014d9.jsonl' -> '2026-12-02 08:34' (UTC, as saved)."""
    s = str(run)
    if len(s) >= 13 and s[8] == 'T':
        return f'{s[:4]}-{s[4:6]}-{s[6:8]} {s[9:11]}:{s[11:13]}'
    return s[:16]


def team_matches(rows):
    """One entry per match (oldest first) from a team's observations. v0.36: the rounds of a
    three-round match make one match, decided on survivor points."""
    matches = []
    for m in group_matches(rows):
        ctx = m['context']
        matches.append(dict(run=m['run'], outcome=m['outcome'], opponent=ctx.get('opponent_name', 'Random draft'),
                            arena=m['arena'], seed=m['seed'], revision=ctx.get('team_revision'), version=m['version'],
                            rounds=m['rounds'], points=m['points'],
                            classes=''.join(CLASS_SHORT.get(c, '?') for c in ctx.get('team_classes', ['Assault']*5))))
    return matches


def class_rows(rows):
    """Per-class table rows: base metrics for every record, class telemetry from v0.20+ records."""
    out = []
    for cls, data in group_by(rows, lambda r: r['context'].get('fighter_class', 'Assault')):
        values = metrics(data)
        measured = [r for r in data if 'damage_taken' in r['context']]
        seconds = sum(r['seconds'] for r in measured)
        def per_min(key): return 60*sum(r['context'].get(key, 0) for r in measured)/seconds if seconds else None
        values.update(taken_min=per_min('damage_taken'), heal_min=per_min('healing_done'), self_min=per_min('healing_self'),
                      block_min=per_min('damage_blocked'),
                      saves_run=sum(r['context'].get('heal_saves', 0) for r in measured)/len(measured) if measured else None)
        intentions = defaultdict(float)
        kills = defaultdict(int)
        for r in measured:
            for name, t in r['context'].get('intention_time', {}).items(): intentions[name] += t
            for victim, n in r['context'].get('kills_by_class', {}).items(): kills[victim] += n
        out.append(dict(key=cls, label=cls, color=CLASS_COLORS.get(cls, T.INK), values=values, measured=len(measured),
                        intentions=dict(intentions), kills={k: v/len(measured) for k, v in kills.items()} if measured else {}))
    return out


SOURCES = (BOTH, WATCHED, SIMULATED)


class StatsScreen:
    def __init__(self, path):
        self.path = path
        self.team = None
        self.partial = self.manual = False
        self.version = self.arena = None
        self.engine, self.source = CURRENT, BOTH      # v1.6: this engine's records; watched and simulated matches
        self.records, self.hidden = [], 0
        self.tab = 'players'
        self.scroll = 0
        self.error, self._lines = '', []
        self.rows = []
        self.tables = {}
        self.total = None
        self.sort = {}
        self.selected = None
        self.trend_metric = 'damage_min'
        self.versions, self.arenas = [], []
        self.filters = {'partial': pg.Rect(56, 118, 204, 30), 'manual': pg.Rect(270, 118, 222, 30),
                        'version': pg.Rect(502, 118, 196, 30), 'arena': pg.Rect(708, 118, 236, 30),
                        'source': pg.Rect(954, 118, 176, 30), 'engine': pg.Rect(1140, 118, 136, 30),
                        'refresh': pg.Rect(1286, 118, 98, 30)}
        self.back = pg.Rect(56, 775, 205, 42)

    # --- state ---------------------------------------------------------------
    def tabs(self):
        return TEAM_TABS if self.team else CAREER_TABS

    def tab_rects(self):
        return {key: pg.Rect(56+i*160, 160, 150, 34) for i, (key, _) in enumerate(self.tabs())}

    def open(self, team=None):
        self.team = team
        self.tab = 'overview' if team else 'players'
        self.version = self.arena = None
        self.selected = None
        self.refresh()

    def refresh(self):
        """Read the files again (v1.6: the other filters only choose from the records already read)."""
        error = ''
        try:
            self.records = read_records(self.path, self.engine, self.source)
            self.hidden = hidden_records(self.path, self.source) if self.engine == CURRENT else 0
        except (OSError, sqlite3.Error) as exc:
            self.records, self.hidden, error = [], 0, f'History could not be read: {exc}'
        self.apply(error)

    def apply(self, error=''):
        self.scroll = 0
        everything = self.records
        if self.team: everything = [r for r in everything if r['context'].get('team_id') == self.team['id']]
        self.versions = sorted({r['version'] for r in everything}, key=version_key)
        self.arenas = sorted({r['arena'] for r in everything})
        if self.version not in self.versions: self.version = None
        if self.arena not in self.arenas: self.arena = None
        self.rows = select(everything, self.version, self.arena, self.partial, self.manual)
        self.error, self._lines = error, None
        self.build()

    @property
    def lines(self):
        """The text report, written when it is first needed (v1.6: a big pool takes a few seconds)."""
        if self._lines is None:
            if self.error: report = self.error
            elif self.team:
                report = team_report(self.path, self.team, self.partial, self.manual, self.version, self.arena,
                                     self.engine, self.source, self.rows)
            else:
                report = compilation_report(self.path, self.version, self.arena, self.partial, self.manual,
                                            engine=self.engine, source=self.source, rows=self.rows)
            self._lines = report.splitlines()
        return self._lines

    def build(self):
        rows = self.rows
        self.total = metrics(rows) if rows else None
        players = []
        for cid, data in group_by(rows, lambda r: r['character_id']):
            values = metrics(data)
            players.append(dict(key=cid, label=data[-1]['name'], color=T.INK, values=values,
                                few=values['runs'] < 5, data=data,
                                classes=Counter(r['context'].get('fighter_class', 'Assault') for r in data)))
        groups = lambda key: [dict(key=k, label=k, color=T.INK, values=metrics(d)) for k, d in group_by(rows, key)]
        versions = groups(lambda r: r['version'])
        for v in versions: v['values']['version'] = version_key(v['key'])
        self.tables = dict(players=players, classes=class_rows(rows), arenas=groups(lambda r: r['arena']),
                           versions=versions, matches=team_matches(rows) if self.team else [],
                           revisions=groups(lambda r: f'Revision {r["context"].get("team_revision")}'))
        if self.selected not in {p['key'] for p in players}:
            ordered = self.sorted_rows('players')
            self.selected = ordered[0]['key'] if ordered else None

    def sorted_rows(self, tab):
        rows = self.tables.get(tab, [])
        key, desc = self.sort.get(tab, DEFAULT_SORT.get(tab, ('label', False)))
        if key == 'label': return sorted(rows, key=lambda r: r['label'].casefold(), reverse=desc)
        known = [r for r in rows if r['values'].get(key) is not None]
        return sorted(known, key=lambda r: r['values'][key], reverse=desc)+[r for r in rows if r['values'].get(key) is None]

    # --- layout --------------------------------------------------------------
    def table_rect(self):
        if self.tab == 'classes':
            return pg.Rect(CONTENT.x, CONTENT.y, CONTENT.w, 52+ROW_H*max(1, len(self.tables.get('classes', []))))
        return pg.Rect(CONTENT.x, CONTENT.y, 900, CONTENT.h)

    def columns(self):
        return CLASS_COLUMNS if self.tab == 'classes' else GROUP_COLUMNS

    def column_x(self, rect, columns):
        x = rect.right-16-sum(c[2] for c in columns)
        xs = []
        for c in columns:
            xs.append(x)
            x += c[2]
        return xs

    def header_rects(self):
        rect, columns = self.table_rect(), self.columns()
        heads = {'label': pg.Rect(rect.x+12, rect.y+10, 200, 24)}
        for (key, _, w, _), x in zip(columns, self.column_x(rect, columns)):
            heads[key] = pg.Rect(x, rect.y+10, w, 24)
        return heads

    def visible_rows(self):
        if self.tab == 'matches': return (CONTENT.h-52)//ROW_H
        return (self.table_rect().h-52)//ROW_H

    def row_count(self):
        if self.tab == 'report': return len(self.lines)
        return len(self.tables.get(self.tab, []))

    def page_size(self):
        return REPORT_LINES if self.tab == 'report' else self.visible_rows()

    def trend_chips(self):
        return {key: pg.Rect(CONTENT.right-16-(len(TREND_METRICS)-i)*92, CONTENT.y+10, 84, 26)
                for i, (key, _, _) in enumerate(TREND_METRICS)}

    # --- input ---------------------------------------------------------------
    def scroll_by(self, amount):
        self.scroll = max(0, min(max(0, self.row_count()-self.page_size()), self.scroll+amount))

    def handle(self, event, mouse=None):
        """Returns 'back' when the screen should close."""
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE: return 'back'
            if event.key in (pg.K_DOWN, pg.K_UP, pg.K_PAGEDOWN, pg.K_PAGEUP):
                page = self.page_size()
                self.scroll_by({pg.K_DOWN: 1, pg.K_UP: -1, pg.K_PAGEDOWN: page-1, pg.K_PAGEUP: 1-page}[event.key])
        if event.type == pg.MOUSEWHEEL:
            self.scroll_by(-event.y*3)
        if mouse is None or event.type != pg.MOUSEBUTTONDOWN or event.button not in (1, 3): return None
        step = 1 if event.button == 1 else -1
        if self.back.collidepoint(mouse): return 'back'
        for name, rect in self.filters.items():
            if not rect.collidepoint(mouse): continue
            if name in ('partial', 'manual'): setattr(self, name, not getattr(self, name))
            elif name in ('version', 'arena'):
                options = [None]+(self.versions if name == 'version' else self.arenas)
                current = getattr(self, name)
                i = options.index(current) if current in options else 0
                setattr(self, name, options[(i+step) % len(options)])
            elif name == 'source': self.source = SOURCES[(SOURCES.index(self.source)+step) % len(SOURCES)]
            elif name == 'engine': self.engine = ANY if self.engine == CURRENT else CURRENT
            if name in ('source', 'engine', 'refresh'): self.refresh()
            else: self.apply()
            return None
        for key, rect in self.tab_rects().items():
            if rect.collidepoint(mouse) and key != self.tab:
                self.tab, self.scroll = key, 0
                return None
        if self.tab == 'trend':
            for key, rect in self.trend_chips().items():
                if rect.collidepoint(mouse): self.trend_metric = key
            return None
        if self.tab in DEFAULT_SORT or self.tab in ('players', 'arenas', 'versions', 'revisions', 'classes'):
            for key, rect in self.header_rects().items():
                if rect.collidepoint(mouse):
                    current, desc = self.sort.get(self.tab, DEFAULT_SORT.get(self.tab, ('label', False)))
                    if key == 'label' and self.tab == 'versions': key = 'version'
                    self.sort[self.tab] = (key, not desc) if key == current else (key, key not in ('label', 'version'))
                    return None
            if self.tab == 'players':
                rect = self.table_rect()
                for i, row in enumerate(self.sorted_rows('players')[self.scroll:self.scroll+self.visible_rows()]):
                    if pg.Rect(rect.x+8, rect.y+44+i*ROW_H, rect.w-16, ROW_H-2).collidepoint(mouse):
                        self.selected = row['key']
        return None

    # --- drawing -------------------------------------------------------------
    def draw(self, canvas):
        text = canvas.text
        w = text('Team statistics  /  ' if self.team else 'Career statistics', (56, 64), 32, T.INK, 'head')
        if self.team: text(self.team['name'], (56+w, 64), 32, T.color_of(self.team.get('color')), 'head')
        if self.total:
            rounds = len({r['run'] for r in self.rows})
            text(f'{rounds} rounds  /  {self.total["observations"]} fighter records  /  {self.total["minutes"]:.0f} minutes alive',
                 (1384, 82), 13, T.MUTED, 'head', 'topright')
        chips = dict(partial=('Partial rounds: '+('ON' if self.partial else 'OFF'), self.partial),
                     manual=('Human-involved: '+('ON' if self.manual else 'OFF'), self.manual),
                     version=('Version: '+(self.version or 'All'), self.version is not None),
                     arena=('Arena: '+(self.arena or 'All'), self.arena is not None),
                     source=('Matches: '+dict(both='All').get(self.source, self.source.title()), self.source != BOTH),
                     engine=('Engine: '+self.engine.title(), self.engine == ANY))
        for name, (label, on) in chips.items():
            canvas.chip(self.filters[name], label, T.ACCENT if on else T.MUTED, filled=on, size=13)
        canvas.button(self.filters['refresh'], 'Refresh', size=13, align='center')
        if canvas.hover(self.filters['version']) or canvas.hover(self.filters['arena']):
            canvas.tooltip('Click: next  /  right-click: previous', (self.filters['version'].x, 88))
        if canvas.hover(self.filters['source']):
            canvas.tooltip('All, only the matches you watched, or only simulated ones', (self.filters['source'].x-60, 88))
        if canvas.hover(self.filters['engine']):
            canvas.tooltip('Current: only records played with the fighting rules as they are now', (self.filters['engine'].x-200, 88))
        for key, rect in self.tab_rects().items():
            canvas.button(rect, dict(self.tabs())[key], active=key == self.tab, size=14, align='center')
        getattr(self, 'draw_'+self.tab)(canvas)
        canvas.button(self.back, 'Back to teams' if self.team else 'Back to menu', size=16)
        hints = dict(players='Click a heading to sort, a player for details. Wheel scrolls.',
                     classes='v0.20+ records add damage taken, healing, blocks and intentions.',
                     arenas='Click a heading to sort; the chart follows the sorted column.',
                     versions='Engine changes between versions affect every number here.',
                     revisions='Lineup edits create revisions; results stay with the revision that played.',
                     trend='Oldest on the left. The dashed line is the whole selection. Hover a column for details.',
                     overview='Results count once per match; unfinished matches never count as draws or losses.',
                     matches='Newest first. Wheel scrolls.',
                     report='')
        if self.tab == 'report':
            hints['report'] = ('Wheel / arrows / PgUp / PgDn  |  '
                               f'Lines {self.scroll+1}-{min(self.scroll+REPORT_LINES, len(self.lines))} of {len(self.lines)}')
        text(hints[self.tab], (282, 787), 13, T.MUTED, 'head')

    def empty(self, canvas, rect):
        canvas.text('No matching records. Turn on Partial rounds or Human-involved, or change the other filters.',
                    (rect.x+20, rect.y+50), 14, T.MUTED, 'head')
        if self.hidden:      # v1.6
            canvas.text(f'{self.hidden} records from other engines are hidden. Click Engine: Current to see them.',
                        (rect.x+20, rect.y+74), 14, T.AMBER, 'head')

    def draw_table(self, canvas, tab, rect, title=None):
        canvas.panel(rect, radius=10)
        columns = self.columns()
        key, desc = self.sort.get(tab, DEFAULT_SORT.get(tab, ('label', False)))
        heads = self.header_rects()
        label_head = {'players': 'Player', 'classes': 'Class', 'arenas': 'Arena', 'versions': 'Engine version',
                      'revisions': 'Lineup revision'}[tab]
        sorted_key = 'label' if key == 'version' else key
        for name, rect_h in heads.items():
            hot = canvas.hover(rect_h)
            color = T.ACCENT if name == sorted_key else (T.INK if hot else T.MUTED)
            label = label_head if name == 'label' else next(c[1] for c in columns if c[0] == name)
            if name == 'label':
                w = canvas.text(label, (rect_h.x+4, rect_h.y+4), 13, color, 'head')
                ax = rect_h.x+4+w+6
            else:
                canvas.text(label, (rect_h.right-10, rect_h.y+4), 13, color, 'head', 'topright')
                ax = rect_h.right-6
            if name == sorted_key:
                y = rect_h.y+11
                pts = [(ax-4, y-2), (ax+4, y-2), (ax, y+3)] if desc else [(ax-4, y+3), (ax+4, y+3), (ax, y-2)]
                canvas.polygon(T.ACCENT, pts)
        canvas.line(T.BORDER, (rect.x+12, rect.y+38), (rect.right-12, rect.y+38))
        rows = self.sorted_rows(tab)
        if not rows: return self.empty(canvas, rect)
        tops = {c[0]: max((r['values'].get(c[0]) or 0 for r in rows), default=0) for c in columns}
        xs = self.column_x(rect, columns)
        shown = rows[self.scroll:self.scroll+self.visible_rows()] if tab != 'classes' else rows
        for i, row in enumerate(shown):
            y = rect.y+44+i*ROW_H
            line = pg.Rect(rect.x+8, y, rect.w-16, ROW_H-2)
            chosen = tab == 'players' and row['key'] == self.selected
            if chosen:
                canvas.rect(T.mix(T.SURFACE, T.ACCENT, .18), line, border_radius=5)
                canvas.rect(T.ACCENT, (line.x, line.y+4, 3, line.h-8), border_radius=1)
            elif tab == 'players' and canvas.hover(line):
                canvas.rect(T.HOVER, line, border_radius=5)
            elif i % 2:
                canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), line, border_radius=5)
            label = row['label'][:24]
            if tab == 'players':
                end = xs[0]-8
                cid = row['key']
                room = end-canvas.text_width(cid, 11, 'mono')-8
                portrait_label(canvas, cid, row['label'], rect.x+16, line.centery, 21, room, 14, row['color'])
                canvas.text(cid, (end, line.centery), 11, T.FAINT, 'mono', 'midright')
            else:
                canvas.text(label, (rect.x+16, y+4), 14, row['color'], 'head')
            if row.get('few'): canvas.text('*', (rect.x+6, y+4), 13, T.AMBER, 'head')
            for (ckey, _, cw, pattern), x in zip(columns, xs):
                value = row['values'].get(ckey)
                if value and tops[ckey] > 0:
                    strength = .30 if ckey == sorted_key else .14
                    canvas.rect(T.mix(T.SURFACE, T.ACCENT, strength), (x+4, y+3, max(2, (cw-8)*value/tops[ckey]), ROW_H-8),
                                border_radius=4)
                canvas.text(fmt(value, pattern), (x+cw-10, y+5), 14, T.INK if value is not None else T.FAINT, 'mono', 'topright')
        if tab != 'classes' and len(rows) > self.visible_rows():
            self.draw_scrollbar(canvas, rect, len(rows), self.visible_rows())

    def draw_scrollbar(self, canvas, rect, total, page):
        track = pg.Rect(rect.right-7, rect.y+44, 3, rect.h-56)
        canvas.rect(T.RAISED, track, border_radius=2)
        h = max(20, track.h*page/total)
        y = track.y+(track.h-h)*self.scroll/max(1, total-page)
        canvas.rect(T.BORDER_HI, (track.x, y, 3, h), border_radius=2)

    # --- tabs ------------------------------------------------------------------
    def draw_players(self, canvas):
        self.draw_table(canvas, 'players', self.table_rect())
        self.draw_profile(canvas, pg.Rect(CONTENT.x+916, CONTENT.y, CONTENT.w-916, CONTENT.h))

    def draw_profile(self, canvas, rect):
        canvas.panel(rect, title='Player profile', radius=10)
        row = next((p for p in self.tables.get('players', []) if p['key'] == self.selected), None)
        if row is None:
            canvas.text('Click a player in the table.', (rect.x+16, rect.y+44), 14, T.MUTED, 'head')
            return
        text = canvas.text
        x = rect.x+16
        draw_portrait(canvas, row['key'], pg.Rect(x, rect.y+29, 34, 34), 6)
        room = rect.right-x-68-canvas.text_width(row['key'], 12)
        w = text(fit_label(canvas, row['label'], 22, room), (x+42, rect.y+34), 22, T.INK, 'head')
        text(row['key'], (x+w+52, rect.y+42), 12, T.FAINT)
        cx = x
        for cls, n in sorted(row['classes'].items(), key=lambda kv: -kv[1]):
            chip = pg.Rect(cx, rect.y+66, 96, 22)
            canvas.chip(chip, f'{cls} {n}', CLASS_COLORS.get(cls, T.INK), size=11)
            cx += 104
        # Rates against the average of everyone in the current filter (white tick).
        text('AGAINST THE AVERAGE', (x, rect.y+102), 11, T.MUTED, 'head')
        players = self.tables['players']
        for i, (key, label, pattern) in enumerate(PROFILE):
            y = rect.y+122+i*26
            top = max((p['values'].get(key) or 0 for p in players), default=0) or 1
            value, average = row['values'].get(key), self.total.get(key) if self.total else None
            text(label, (x, y+2), 13, T.MUTED, 'head')
            bar = pg.Rect(x+78, y+6, rect.w-180, 8)
            better = value is not None and average is not None and ((value <= average) if key == 'death_rate' else (value >= average))
            canvas.bar(bar, (value or 0)/top, T.GOOD if better else T.mix(T.DANGER, T.INK, .2), T.RAISED)
            if average is not None:
                ax = bar.x+bar.w*min(1, average/top)
                canvas.rect(T.INK, (ax-1, bar.y-4, 2, bar.h+8))
            text(fmt(value, pattern), (rect.right-16, y+1), 14, T.INK, 'mono', 'topright')
        text('white tick = average  /  green = better than average', (x, rect.y+252), 11, T.FAINT, 'head')
        # Latest rating snapshot (1-99 potentials).
        text('RATINGS  /  latest snapshot', (x, rect.y+278), 11, T.MUTED, 'head')
        ratings = row['data'][-1]['attributes']
        half = (rect.w-40)//2
        for i, name in enumerate(RATINGS):
            cx, y = x+(i % 2)*(half+8), rect.y+298+(i//2)*24
            value = ratings.get(name)
            text(name.title(), (cx, y), 12, T.MUTED, 'head')
            canvas.bar((cx+76, y+5, half-112, 6), (value or 0)/99, T.mix(T.ACCENT, T.INK, .15), T.RAISED)
            text(fmt(value, '{:.0f}'), (cx+half-6, y-1), 13, T.INK, 'mono', 'topright')
        # Latest matches: damage per match, green when the fighter survived, kill dots on top.
        recent = row['data'][-14:]
        text(f'LATEST {len(recent)} MATCHES  /  damage, kills', (x, rect.y+400), 11, T.MUTED, 'head')
        chart = pg.Rect(x, rect.y+420, rect.w-32, 100)
        canvas.line(T.BORDER, (chart.x, chart.bottom), (chart.right, chart.bottom))
        top = max((r['damage'] for r in recent), default=0) or 1
        step = chart.w/max(14, len(recent))
        for i, r in enumerate(recent):
            h = max(2, (chart.h-18)*r['damage']/top)
            bx = chart.x+i*step+3
            color = T.mix(T.GOOD, T.SURFACE, .25) if not r['died'] else T.mix(T.DANGER, T.SURFACE, .35)
            canvas.rect(color, (bx, chart.bottom-h, step-6, h), border_radius=3)
            for k in range(min(r['kills'], 4)):
                canvas.circle(T.AMBER, (bx+(step-6)/2, chart.bottom-h-6-k*7), 2.5)
            if canvas.hover((bx, chart.y, step-6, chart.h)):
                canvas.tooltip(f'{run_time(r["run"])}  {r["arena"]}  /  {r["damage"]:.0f} dmg, {r["kills"]} K, '
                               + ('died' if r['died'] else 'survived'), (bx, chart.y-30))

    def draw_classes(self, canvas):
        rect = self.table_rect()
        self.draw_table(canvas, 'classes', rect)
        panel = pg.Rect(CONTENT.x, rect.bottom+14, CONTENT.w, CONTENT.bottom-rect.bottom-14)
        canvas.panel(panel, title='Time per intention  /  share of alive time, v0.20+ records', radius=10)
        rows = [r for r in self.sorted_rows('classes') if r['intentions']]
        if not rows:
            canvas.text('No v0.20 class telemetry in these records yet.', (panel.x+16, panel.y+40), 14, T.MUTED, 'head')
            return
        names = Counter()
        for r in rows:
            for k, v in r['intentions'].items(): names[k] += v/sum(r['intentions'].values())
        legend = [k for k, _ in names.most_common(len(INTENTION_COLORS))]
        color = {k: INTENTION_COLORS[i] for i, k in enumerate(legend)}
        lx = panel.x+16
        for k in legend+['Other']:
            canvas.rect(color.get(k, T.FAINT), (lx, panel.y+38, 10, 10), border_radius=2)
            lx += 18+canvas.text(k, (lx+14, panel.y+35), 12, T.MUTED, 'head')+6
        for i, r in enumerate(rows):
            y = panel.y+64+i*40
            canvas.text(r['label'], (panel.x+16, y+4), 14, r['color'], 'head')
            bar = pg.Rect(panel.x+110, y, panel.w-420, 24)
            whole = sum(r['intentions'].values())
            parts = sorted(((k if k in color else 'Other', v) for k, v in r['intentions'].items()),
                           key=lambda kv: legend.index(kv[0]) if kv[0] in legend else 99)
            merged = defaultdict(float)
            for k, v in parts: merged[k] += v
            x = bar.x
            for k, v in merged.items():
                w = bar.w*v/whole
                canvas.rect(color.get(k, T.FAINT), (x, bar.y, max(1, w-1), bar.h))
                if w > 46: canvas.text(f'{100*v/whole:.0f}%', (x+w/2, bar.centery), 11, T.DARK_INK, 'head', 'center')
                if canvas.hover((x, bar.y, w, bar.h)): canvas.tooltip(f'{r["label"]}: {k} {100*v/whole:.0f}%', (x, bar.y-30))
                x += w
            kills = ', '.join(f'{CLASS_SHORT.get(k, k[:1])} {v:.2f}' for k, v in sorted(r['kills'].items())) or 'none'
            canvas.text('kills per match on ' + kills, (bar.right+16, y+5), 12, T.MUTED, 'head')

    def draw_groups(self, canvas, tab):
        self.draw_table(canvas, tab, self.table_rect())
        rect = pg.Rect(CONTENT.x+916, CONTENT.y, CONTENT.w-916, CONTENT.h)
        key, _ = self.sort.get(tab, DEFAULT_SORT.get(tab, ('label', False)))
        column = next((c for c in GROUP_COLUMNS if c[0] == key), GROUP_COLUMNS[4])
        canvas.panel(rect, title=f'Compare  /  {column[1]}', radius=10)
        rows = [r for r in self.sorted_rows(tab) if r['values'].get(column[0]) is not None][:16]
        top = max((r['values'][column[0]] for r in rows), default=0) or 1
        average = self.total.get(column[0]) if self.total else None
        for i, r in enumerate(rows):
            y = rect.y+40+i*30
            value = r['values'][column[0]]
            canvas.text(r['label'][:15], (rect.x+16, y+3), 13, T.INK, 'head')
            bar = pg.Rect(rect.x+136, y+6, rect.w-220, 10)
            canvas.bar(bar, value/top, T.mix(T.ACCENT, T.INK, .1), T.RAISED)
            if average is not None and column[0] not in ('runs', 'minutes'):
                canvas.rect(T.INK, (bar.x+bar.w*min(1, average/top)-1, bar.y-4, 2, bar.h+8))
            canvas.text(fmt(value, column[3]), (rect.right-16, y+2), 13, T.INK, 'mono', 'topright')
        if average is not None and column[0] not in ('runs', 'minutes'):
            canvas.text('white tick = average of all selected records', (rect.x+16, rect.bottom-26), 11, T.FAINT, 'head')

    def draw_arenas(self, canvas): self.draw_groups(canvas, 'arenas')
    def draw_versions(self, canvas): self.draw_groups(canvas, 'versions')
    def draw_revisions(self, canvas): self.draw_groups(canvas, 'revisions')

    def trend_size(self):
        """Matches per column: about 20 columns whatever the history length."""
        return max(1, -(-len({r['run'] for r in self.rows})//20))

    def trend_blocks(self):
        runs, size = sorted({r['run'] for r in self.rows}), self.trend_size()
        blocks = []
        for i in range(0, len(runs), size):
            subset = set(runs[i:i+size])
            name = str(i+1) if size == 1 else f'{i+1}-{min(i+size, len(runs))}'
            blocks.append((name, metrics([r for r in self.rows if r['run'] in subset])))
        return blocks

    def draw_trend(self, canvas):
        rect = CONTENT
        key, label, pattern = next(m for m in TREND_METRICS if m[0] == self.trend_metric)
        size = self.trend_size()
        canvas.panel(rect, title=f'Trend  /  {label} per '+('round' if size == 1 else f'{size} rounds'), radius=10)
        for k, chip in self.trend_chips().items():
            canvas.chip(chip, dict((m[0], m[1]) for m in TREND_METRICS)[k], T.ACCENT if k == key else T.MUTED,
                        filled=k == key, size=12)
        blocks = self.trend_blocks()
        if not blocks: return self.empty(canvas, rect)
        chart = pg.Rect(rect.x+60, rect.y+70, rect.w-90, rect.h-130)
        values = [m.get(key) for _, m in blocks]
        top = max((v for v in values if v is not None), default=0) or 1
        for f in (0, .25, .5, .75, 1):
            y = chart.bottom-chart.h*f
            canvas.line(T.mix(T.SURFACE, T.BORDER, .6), (chart.x, y), (chart.right, y))
            canvas.text(fmt(top*f, pattern), (chart.x-8, y-7), 11, T.FAINT, 'mono', 'topright')
        step = chart.w/len(blocks)
        width = min(64, step-10)
        for i, ((name, m), v) in enumerate(zip(blocks, values)):
            cx = chart.x+step*i+step/2
            if v is not None:
                h = max(2, chart.h*v/top)
                bar = pg.Rect(cx-width/2, chart.bottom-h, width, h)
                canvas.rect(T.mix(T.ACCENT_SOFT, T.ACCENT, .55), bar, border_radius=4)
                canvas.rect(T.ACCENT, (bar.x, bar.y, bar.w, 3), border_radius=2)
                if width >= 30: canvas.text(fmt(v, pattern), (cx, bar.y-16), 11, T.INK, 'mono', 'midtop')
                if canvas.hover(bar): canvas.tooltip(f'Matches {name}: {label} {fmt(v, pattern)}, {m["observations"]} records', (bar.x, bar.y-34))
            canvas.text(name, (cx, chart.bottom+8), 11, T.MUTED, 'mono', 'midtop')
        average = self.total.get(key) if self.total else None
        if average is not None:
            y = chart.bottom-chart.h*average/top
            for x in range(chart.x, chart.right, 14):
                canvas.line(T.AMBER, (x, y), (min(x+7, chart.right), y))
            canvas.text(f'all {fmt(average, pattern)}', (chart.right, y-18), 11, T.AMBER, 'mono', 'topright')

    # --- team ----------------------------------------------------------------
    def draw_overview(self, canvas):
        matches = self.tables.get('matches', [])
        done = [m for m in matches if m['outcome'] != 'UNFINISHED']
        count = Counter(m['outcome'] for m in matches)
        left = pg.Rect(CONTENT.x, CONTENT.y, 820, CONTENT.h)
        canvas.panel(left, title='Record', radius=10)
        tiles = (('Played', len(done), T.INK), ('Wins', count['WIN'], T.GOOD), ('Draws', count['DRAW'], T.MUTED),
                 ('Losses', count['LOSS'], T.DANGER),
                 ('Win rate', f'{100*count["WIN"]/len(done):.0f}%' if done else '--', T.ACCENT),
                 ('Unfinished', count['UNFINISHED'], T.FAINT))
        for i, (label, value, color) in enumerate(tiles):
            tile = pg.Rect(left.x+16+i*132, left.y+36, 122, 72)
            canvas.rect(T.RAISED, tile, border_radius=8)
            canvas.text(label.upper(), (tile.x+12, tile.y+10), 11, T.MUTED, 'head')
            canvas.text(str(value), (tile.x+12, tile.y+30), 28, color, 'head')
        bar = pg.Rect(left.x+16, left.y+124, left.w-32, 14)
        canvas.rect(T.RAISED, bar, border_radius=7)
        if done:
            x = bar.x
            for outcome in ('WIN', 'DRAW', 'LOSS'):
                w = bar.w*count[outcome]/len(done)
                if w: canvas.rect(OUTCOME_COLORS[outcome], (x, bar.y, w, bar.h), border_radius=7)
                x += w
        canvas.text('FORM  /  latest 20 matches, newest on the right', (left.x+16, left.y+156), 11, T.MUTED, 'head')
        for i, m in enumerate(matches[-20:]):
            box = pg.Rect(left.x+16+i*39, left.y+176, 33, 33)
            color = OUTCOME_COLORS[m['outcome']]
            canvas.rect(T.mix(T.SURFACE, color, .30), box, border_radius=6)
            canvas.rect(color, box, 1, border_radius=6)
            canvas.text(m['outcome'][0], box.center, 14, color, 'head', 'center')
            if canvas.hover(box):
                canvas.tooltip(f'{run_time(m["run"])}  vs {m["opponent"]}  /  {m["arena"]}  /  {m["outcome"].title()}', (box.x, box.y-32))
        if not matches:
            canvas.text('No team history yet. Assign this preset and play a match.', (left.x+16, left.y+186), 14, T.MUTED, 'head')
        canvas.text('COMBAT PER MINUTE ALIVE', (left.x+16, left.y+232), 11, T.MUTED, 'head')
        m = self.total or {}
        rounds = len({r['run'] for r in self.rows})
        deaths = sum(r['died'] for r in self.rows)/rounds if rounds else None   # v0.36: per round, not match
        stats = (('Shots/m', m.get('shots_min'), '{:.1f}'), ('Hit%', m.get('hit_rate'), '{:.1f}'),
                 ('Dmg/m', m.get('damage_min'), '{:.0f}'), ('K/m', m.get('kills_min'), '{:.2f}'),
                 ('Deaths/round', deaths, '{:.2f}'))
        for i, (label, value, pattern) in enumerate(stats):
            tile = pg.Rect(left.x+16+i*158, left.y+252, 148, 64)
            canvas.rect(T.RAISED, tile, border_radius=8)
            canvas.text(label.upper(), (tile.x+12, tile.y+9), 11, T.MUTED, 'head')
            canvas.text(fmt(value, pattern), (tile.x+12, tile.y+28), 22, T.INK, 'mono')
        # Best players while on this team, by damage per minute.
        canvas.text('TOP PLAYERS FOR THIS TEAM  /  damage per minute alive', (left.x+16, left.y+336), 11, T.MUTED, 'head')
        players = sorted(self.tables.get('players', []), key=lambda p: -(p['values'].get('damage_min') or 0))[:6]
        top = max((p['values'].get('damage_min') or 0 for p in players), default=0) or 1
        for i, p in enumerate(players):
            y = left.y+358+i*30
            portrait_label(canvas, p['key'], p['label'], left.x+16, y+11, 24, left.x+192, 14, T.INK)
            canvas.bar((left.x+200, y+7, left.w-380, 9), (p['values'].get('damage_min') or 0)/top, T.color_of(self.team.get('color')), T.RAISED)
            canvas.text(fmt(p['values'].get('damage_min'), '{:.0f}'), (left.right-116, y+1), 13, T.INK, 'mono', 'topright')
            canvas.text(f'{p["values"]["runs"]} rounds', (left.right-16, y+2), 12, T.MUTED, 'head', 'topright')
        # Results by opponent.
        right = pg.Rect(CONTENT.x+836, CONTENT.y, CONTENT.w-836, CONTENT.h)
        canvas.panel(right, title='By opponent', radius=10)
        opponents = defaultdict(Counter)
        for mt in done: opponents[mt['opponent']][mt['outcome']] += 1
        for i, h in enumerate(('P', 'W', 'D', 'L')):
            canvas.text(h, (right.right-150+i*38, right.y+36), 12, T.MUTED, 'head', 'topright')
        for i, (name, c) in enumerate(sorted(opponents.items(), key=lambda kv: (-sum(kv[1].values()), kv[0]))[:16]):
            y = right.y+60+i*28
            if i % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), (right.x+8, y-3, right.w-16, 24), border_radius=5)
            canvas.text(name[:20], (right.x+16, y), 14, T.INK, 'head')
            for j, (value, color) in enumerate(((sum(c.values()), T.INK), (c['WIN'], T.GOOD), (c['DRAW'], T.MUTED),
                                                 (c['LOSS'], T.DANGER))):
                canvas.text(str(value), (right.right-150+j*38, y), 14, color, 'mono', 'topright')

    def draw_matches(self, canvas):
        rect = CONTENT
        canvas.panel(rect, radius=10)
        heads = (('When (UTC)', 16), ('Result', 196), ('Opponent', 350), ('Arena', 580), ('Seed', 760), ('Rev', 840),
                 ('Classes', 900), ('Version', 1020))
        for label, x in heads: canvas.text(label, (rect.x+x, rect.y+14), 13, T.MUTED, 'head')
        canvas.line(T.BORDER, (rect.x+12, rect.y+38), (rect.right-12, rect.y+38))
        matches = list(reversed(self.tables.get('matches', [])))
        if not matches: return self.empty(canvas, rect)
        for i, m in enumerate(matches[self.scroll:self.scroll+self.visible_rows()]):
            y = rect.y+44+i*ROW_H
            if i % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), (rect.x+8, y, rect.w-16, ROW_H-2), border_radius=5)
            canvas.text(run_time(m['run']), (rect.x+16, y+5), 13, T.INK, 'mono')
            canvas.chip((rect.x+196, y+2, 100, ROW_H-6), m['outcome'].title(), OUTCOME_COLORS[m['outcome']], size=11)
            if m.get('points'): canvas.text(f'{m["points"][0]}:{m["points"][1]}', (rect.x+304, y+5), 12, T.MUTED, 'mono')
            elif m.get('rounds', 1) > 1: canvas.text(f'{m["rounds"]} rnd', (rect.x+304, y+5), 12, T.FAINT, 'mono')
            canvas.text(m['opponent'][:22], (rect.x+350, y+4), 14, T.INK, 'head')
            canvas.text(m['arena'], (rect.x+580, y+4), 14, T.INK, 'head')
            canvas.text(str(m['seed']), (rect.x+760, y+5), 13, T.MUTED, 'mono')
            canvas.text(str(m['revision']), (rect.x+840, y+5), 13, T.MUTED, 'mono')
            cx = rect.x+900
            for letter in m['classes']:
                cls = next((k for k, v in CLASS_SHORT.items() if v == letter), 'Assault')
                canvas.text(letter, (cx, y+4), 14, CLASS_COLORS.get(cls, T.INK), 'head')
                cx += 16
            canvas.text(m['version'], (rect.x+1020, y+5), 13, T.MUTED, 'mono')
        if len(matches) > self.visible_rows():
            self.draw_scrollbar(canvas, rect, len(matches), self.visible_rows())

    def draw_report(self, canvas):
        canvas.panel(CONTENT, radius=10)
        canvas.set_clip(CONTENT.inflate(-20, -10))
        for i, value in enumerate(self.lines[self.scroll:self.scroll+REPORT_LINES]):
            canvas.text(value, (CONTENT.x+16, CONTENT.y+10+i*19), 14, T.INK if value else T.MUTED)
        canvas.set_clip(None)
        if len(self.lines) > REPORT_LINES: self.draw_scrollbar(canvas, CONTENT, len(self.lines), REPORT_LINES)
