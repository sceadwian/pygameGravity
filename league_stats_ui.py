"""v0.66: the stats page shared by career and tournament screens: tabs of sortable tables (players, clubs or teams)
and a leaders board. The host gives it rows (set_data) and draws its own header; this draws the tabs and the panel.

players: dicts id, name, club, club_name, color (RGB), t (totals line), mine (bool)
clubs:   dicts id, name, color, t (club_line: totals plus played, won, drawn, lost), mine"""
import pygame as pg
import theme as T
from portrait_manager import fit_label, portrait_label, draw_portrait
from fighter_classes import CLASSES, SHORT as CLASS_SHORT, COLORS as CLASS_COLORS
import league_stats as LS

ROWS = 20
ROW_H = 26
TOP = 198
NUM_X = [490+58*i for i in range(16)]           # right edges of the number columns (v0.67: 16)
TAB_LABELS = {'squad': 'Your squad', 'players': 'Players', 'clubs': 'Clubs', 'teams': 'Teams', 'leaders': 'Leaders'}


class StatsView:
    def __init__(self, tabs, rect=(56, 140, 1328, 620), club_word='Club', profiles=False):
        self.tabs, self.rect, self.club_word, self.profiles = tabs, pg.Rect(rect), club_word, profiles
        self.tab = tabs[0]
        self.sorts = {'squad': ('damage', True), 'players': ('damage', True), 'clubs': ('damage', True),
                      'teams': ('damage', True)}
        self.page = 0
        self.club_filter = None
        self.class_filter = None
        self.players, self.clubs, self.note = [], [], ''
        self.tab_buttons = {k: pg.Rect(300+i*168, 104, 160, 30) for i, k in enumerate(tabs)}
        self.club_button = pg.Rect(self.rect.right-392, self.rect.y+7, 200, 24)
        self.class_button = pg.Rect(self.rect.right-186, self.rect.y+7, 170, 24)
        self.prev = pg.Rect(self.rect.x+16, self.rect.bottom-36, 90, 26)
        self.next = pg.Rect(self.rect.x+114, self.rect.bottom-36, 90, 26)

    def set_data(self, players, clubs, note=''):
        self.players, self.clubs, self.note = players, clubs, note
        if self.club_filter not in {c['id'] for c in clubs}: self.club_filter = None

    # --- rows -------------------------------------------------------------------
    def columns(self):
        return LS.CLUB_COLUMNS if self.tab in ('clubs', 'teams') else LS.PLAYER_COLUMNS

    def shown_players(self):
        rows = [r for r in self.players if r['mine']] if self.tab == 'squad' else list(self.players)
        if self.tab == 'players' and self.club_filter: rows = [r for r in rows if r['club'] == self.club_filter]
        if self.class_filter: rows = [r for r in rows if LS.main_cls(r['t']) == self.class_filter]
        return rows

    def rows(self):
        key, desc = self.sorts.get(self.tab, ('damage', True))
        if self.tab in ('clubs', 'teams'):
            return LS.sort_rows([dict(c, club_name=c['name']) for c in self.clubs], LS.CLUB_COLUMNS, key, desc)
        return LS.sort_rows(self.shown_players(), LS.PLAYER_COLUMNS, key, desc)

    def pages(self):
        return max(1, (len(self.rows())+ROWS-1)//ROWS)

    def row_rect(self, i):
        return pg.Rect(self.rect.x+8, TOP+i*ROW_H, self.rect.w-16, ROW_H-2)

    def header_rects(self):
        """{sort key: rect} of the clickable column labels."""
        out = {'name': pg.Rect(self.rect.x+16, 170, 170, 22)}
        if self.tab in ('squad', 'players'): out['club'] = pg.Rect(250, 170, 140, 22)
        for (key, *_), x in zip(self.columns(), NUM_X): out[key] = pg.Rect(x-54, 170, 56, 22)
        return out

    # --- input ------------------------------------------------------------------
    def wheel(self, dy):
        if self.tab != 'leaders': self.page = max(0, min(self.pages()-1, self.page-dy))

    def handle(self, mouse):
        """A click: returns ('profile', player id) for a player row when profiles are on, else None."""
        for k, rect in self.tab_buttons.items():
            if rect.collidepoint(mouse):
                self.tab, self.page = k, 0
                return None
        if self.tab == 'leaders':
            for rect, row in self.leader_rects():
                if rect.collidepoint(mouse) and self.profiles: return 'profile', row['id']
            return None
        if self.tab in ('squad', 'players') and self.class_button.collidepoint(mouse):
            order = [None]+list(CLASSES)
            self.class_filter = order[(order.index(self.class_filter)+1) % len(order)]
            self.page = 0
            return None
        if self.tab == 'players' and self.club_button.collidepoint(mouse):
            order = [None]+[c['id'] for c in sorted(self.clubs, key=lambda c: c['name'].casefold())]
            self.club_filter = order[(order.index(self.club_filter)+1) % len(order)]
            self.page = 0
            return None
        if self.prev.collidepoint(mouse): self.page = max(0, self.page-1)
        if self.next.collidepoint(mouse): self.page = min(self.pages()-1, self.page+1)
        for key, rect in self.header_rects().items():
            if rect.collidepoint(mouse):
                old, desc = self.sorts.get(self.tab, ('damage', True))
                self.sorts[self.tab] = (key, not desc if key == old else key not in ('name', 'club'))
                self.page = 0
                return None
        if self.profiles and self.tab in ('squad', 'players'):
            shown = self.rows()[self.page*ROWS:(self.page+1)*ROWS]
            for i, row in enumerate(shown):
                if self.row_rect(i).collidepoint(mouse): return 'profile', row['id']
        return None

    # --- drawing ----------------------------------------------------------------
    def draw(self, canvas):
        for k, rect in self.tab_buttons.items():
            canvas.button(rect, TAB_LABELS[k], active=k == self.tab, size=14, align='center')
        if self.tab == 'leaders': return self.draw_leaders(canvas)
        rows = self.rows()
        self.page = min(self.page, self.pages()-1)
        word = 'teams' if self.tab == 'teams' else 'clubs' if self.tab == 'clubs' else 'players'
        canvas.panel(self.rect, title=f'{TAB_LABELS[self.tab]}  ({len(rows)} {word})  /  click a column to sort'
                     + (f'  /  {self.note}' if self.note else ''))
        if self.tab in ('squad', 'players'):
            canvas.button(self.class_button, f'Class: {self.class_filter or "all"}', active=self.class_filter is not None,
                          size=12, align='center')
        if self.tab == 'players':
            name = next((c['name'] for c in self.clubs if c['id'] == self.club_filter), 'all')
            canvas.button(self.club_button, f'{self.club_word}: {name}'[:28], active=self.club_filter is not None,
                          size=12, align='center')
        key, desc = self.sorts.get(self.tab, ('damage', True))
        heads = self.header_rects()
        labels = {'name': 'Name' if self.tab in ('squad', 'players') else self.club_word, 'club': self.club_word}
        labels.update({c[0]: c[1] for c in self.columns()})
        for k, rect in heads.items():
            mark = (' v' if desc else ' ^') if k == key else ''
            left = k in ('name', 'club')
            canvas.text(labels[k]+mark, (rect.x+2 if left else rect.right, rect.centery), 11,
                        T.ACCENT if k == key else T.MUTED, 'head', 'midleft' if left else 'midright')
        if self.tab in ('squad', 'players'): canvas.text('Class', (400, 181), 11, T.MUTED, 'head', 'midleft')
        if not rows:
            canvas.text('No matches played yet.' if not self.class_filter else 'Nobody of that class has played.',
                        (self.rect.x+16, TOP+10), 14, T.MUTED, 'head')
        for i, row in enumerate(rows[self.page*ROWS:(self.page+1)*ROWS]):
            r = self.row_rect(i)
            if row.get('mine') and self.tab != 'squad': canvas.rect(T.ACCENT_SOFT, r, border_radius=5)
            elif self.profiles and self.tab != 'clubs' and canvas.hover(r): canvas.rect(T.HOVER, r, border_radius=5)
            elif i % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), r, border_radius=5)
            canvas.rect(row['color'], (r.x+2, r.y+5, 4, r.h-10), border_radius=2)
            y = r.centery
            if self.tab in ('clubs', 'teams'):
                canvas.text(row['name'][:22], (self.rect.x+16, y), 14, row['color'], 'head', 'midleft')
            else:
                portrait_label(canvas, row['id'], row['name'], self.rect.x+16, y, 22, 244, 14, T.INK)
                canvas.text(row['club_name'][:17], (250, y), 12, row['color'], 'head', 'midleft')
                cls = LS.main_cls(row['t'])
                if cls: canvas.text(CLASS_SHORT[cls], (400, y), 12, CLASS_COLORS[cls], 'head', 'midleft')
            for (k, *_), x in zip(self.columns(), NUM_X):
                _, txt = LS.cell(self.columns(), k, row['t'])
                canvas.text(txt, (x, y), 13, T.INK if k == key else T.MUTED, 'mono', 'midright')
        if self.pages() > 1:
            canvas.button(self.prev, 'Previous', size=12, align='center', enabled=self.page > 0)
            canvas.button(self.next, 'Next', size=12, align='center', enabled=self.page < self.pages()-1)
            canvas.text(f'page {self.page+1} of {self.pages()}  /  wheel to scroll', (self.next.right+14, self.next.centery),
                        11, T.MUTED, 'head', 'midleft')

    def leader_boxes(self):
        w = (self.rect.w-32-3*16)//4
        h = (self.rect.h-56-16)//2
        return [pg.Rect(self.rect.x+16+(i % 4)*(w+16), self.rect.y+40+(i//4)*(h+16), w, h) for i in range(8)]

    def leader_rects(self):
        """[(rect, player row)] of every leader line, for clicks."""
        out = []
        boards, _ = LS.leaders(self.players)
        for box, (_, entries) in zip(self.leader_boxes(), boards):
            for k, (row, _) in enumerate(entries): out.append((pg.Rect(box.x+8, box.y+44+k*40, box.w-16, 36), row))
        return out

    def draw_leaders(self, canvas):
        boards, floor = LS.leaders(self.players)
        canvas.panel(self.rect, title=f'Leaders  /  rates need {floor}+ matches'
                     + (f'  /  {self.note}' if self.note else ''))
        for box, (label, entries) in zip(self.leader_boxes(), boards):
            canvas.rect(T.RAISED, box, border_radius=8)
            canvas.rect(T.BORDER, box, 1, border_radius=8)
            canvas.text(label.upper(), (box.x+12, box.y+12), 12, T.MUTED, 'head')
            if not entries: canvas.text('Nobody yet.', (box.x+12, box.y+48), 12, T.FAINT, 'head')
            for k, (row, txt) in enumerate(entries):
                r = pg.Rect(box.x+8, box.y+44+k*40, box.w-16, 36)
                if row.get('mine'): canvas.rect(T.ACCENT_SOFT, r, border_radius=5)
                elif self.profiles and canvas.hover(r): canvas.rect(T.HOVER, r, border_radius=5)
                canvas.text(str(k+1), (r.x+8, r.y+4), 13, T.INK if k == 0 else T.MUTED, 'head')
                canvas.rect(row['color'], (r.x+26, r.y+6, 4, r.h-12), border_radius=2)
                draw_portrait(canvas, row['id'], pg.Rect(r.x+36, r.y+2, 32, 32), 6)
                x = r.x+74
                size = 14 if k == 0 else 13
                room = r.right-x-16-canvas.text_width(txt, size+1 if k == 0 else size, 'mono')
                canvas.text(fit_label(canvas, row['name'], size, room), (x, r.y+2), size, T.INK, 'head')
                canvas.text(fit_label(canvas, row['club_name'], 11, room), (x, r.y+20), 11, row['color'], 'head')
                canvas.text(txt, (r.right-8, r.centery), 15 if k == 0 else 13, T.ACCENT if k == 0 else T.INK, 'mono', 'midright')
