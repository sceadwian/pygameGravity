"""Arena selection and saved multi-match statistics, independent of match input."""
import sqlite3
import textwrap
import pygame as pg
from arena_maps import MAPS, MAP_SIZES, POLYGONS, MAP_DESCRIPTIONS
from telemetry_trends import compilation_report
from version import VERSION
from team_builder import TeamBuilder
from teams import team_report
import team_orders


class MainMenu:
    def __init__(self, history_path, opened=True, team_path=None):
        self.page = 'home' if opened else None
        self.history_path = history_path
        self.partial = False
        self.manual = False
        self.scroll = 0
        self.lines = []
        self.stats_team = None
        self.builder = TeamBuilder(team_path or history_path.parent/'team_presets.json', history_path)
        self.cards = [pg.Rect(56+i%5*268, 230+i//5*205, 252, 189) for i in range(10)]
        self.buttons = {name: pg.Rect(56+i*224, 690, 208, 54)
                        for i, name in enumerate(('play', 'new', 'teams', 'orders', 'stats', 'quit'))}
        self.back = pg.Rect(56, 775, 205, 42)
        self.filters = {'partial': pg.Rect(56, 116, 310, 36),
                        'manual': pg.Rect(385, 116, 350, 36),
                        'refresh': pg.Rect(755, 116, 180, 36)}

    def refresh(self):
        try:
            if self.stats_team:
                report = team_report(self.history_path, self.stats_team, self.partial, self.manual)
            else:
                report = compilation_report(self.history_path, include_partial=self.partial,
                                            include_manual=self.manual)
        except (OSError, sqlite3.Error) as exc:
            report = f'History could not be read: {exc}'
        self.lines = report.splitlines()
        self.scroll = 0

    def handle(self, event, mouse=None):
        """Return an action for the application; all menu events stay isolated."""
        if self.page == 'teams': return self.builder.handle(event, mouse)
        if self.page == 'orders': return team_orders.handle(event, mouse)
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
            if self.page == 'stats': self.page = 'teams' if self.stats_team else 'home'
            else: return 'play', None
        if self.page == 'stats':
            if event.type == pg.MOUSEWHEEL:
                self.scroll = max(0, min(max(0, len(self.lines)-29), self.scroll-event.y*3))
            if event.type == pg.KEYDOWN and event.key in (pg.K_DOWN, pg.K_UP, pg.K_PAGEDOWN, pg.K_PAGEUP):
                amount = {pg.K_DOWN: 1, pg.K_UP: -1, pg.K_PAGEDOWN: 27, pg.K_PAGEUP: -27}[event.key]
                self.scroll = max(0, min(max(0, len(self.lines)-29), self.scroll+amount))
            if mouse is not None and event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                if self.back.collidepoint(mouse): self.page = 'teams' if self.stats_team else 'home'
                for name, rect in self.filters.items():
                    if rect.collidepoint(mouse):
                        if name != 'refresh': setattr(self, name, not getattr(self, name))
                        self.refresh()
            return None
        if event.type == pg.KEYDOWN and event.key == pg.K_RETURN: return 'play', None
        if mouse is not None and event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.cards):
                if rect.collidepoint(mouse): return 'map', i
            for name, rect in self.buttons.items():
                if rect.collidepoint(mouse): return name, None
        return None

    def draw(self, canvas, fonts, world):
        canvas.fill((10, 15, 25))
        ink, muted, accent = (220, 231, 241), (121, 143, 166), (70, 223, 222)
        def text(value, pos, size=16, color=ink):
            canvas.blit(fonts[size].render(str(value), True, color), pos)
        def button(rect, label):
            pg.draw.rect(canvas, (27, 45, 61), rect, border_radius=7)
            text(label, (rect.x+16, rect.y+(rect.height-16)//2), 16)
        text(f'GRAVITY ARENA   /   DEVELOPMENT LAB   /   v{VERSION}', (56, 42), 14, accent)
        if self.page == 'orders':
            team_orders.draw(canvas, fonts, world)
            return
        if self.page == 'teams':
            self.builder.draw(canvas, fonts, world)
            return
        if self.page == 'stats':
            text('Team statistics / '+self.stats_team['name'] if self.stats_team else 'Career statistics', (56, 73), 28)
            button(self.filters['partial'], f'Partial rounds: {"INCLUDED" if self.partial else "EXCLUDED"}')
            button(self.filters['manual'], f'Human-involved: {"INCLUDED" if self.manual else "EXCLUDED"}')
            button(self.filters['refresh'], 'Refresh')
            pg.draw.rect(canvas, (16, 25, 38), (56, 172, 1320, 580), border_radius=8)
            canvas.set_clip((66, 177, 1300, 570))
            for i, value in enumerate(self.lines[self.scroll:self.scroll+29]):
                text(value, (72, 182+i*19), 14, ink if value else muted)
            canvas.set_clip(None)
            button(self.back, 'Back to teams' if self.stats_team else 'Back to menu')
            text(f'Wheel / arrows / PgUp / PgDn  |  Lines {self.scroll+1}-{min(self.scroll+29, len(self.lines))} of {len(self.lines)}',
                 (300, 787), 14, muted)
            return
        text('Choose the ground. Watch the consequences.', (56, 83), 28)
        text('Five against five. Momentum, imperfect landings, and cover that breaks under fire.', (56, 128), 16, muted)
        text('SELECT ARENA   /   Selecting a different arena resets the match with the same roster.', (56, 184), 14, accent)
        for i, rect in enumerate(self.cards):
            pg.draw.rect(canvas, (20, 32, 46), rect, border_radius=8)
            pg.draw.rect(canvas, accent if i == world.map_index else (47, 63, 82), rect, 2 if i == world.map_index else 1, border_radius=8)
            text(f'{i+1:02}  {MAPS[i][0]}', (rect.x+12, rect.y+10), 16, accent if i == world.map_index else ink)
            w, h = MAP_SIZES[i]
            scale = min(218/w, 95/h)
            origin = pg.Vector2(rect.centerx-w*scale/2, rect.y+36)
            pg.draw.rect(canvas, (10, 18, 29), (*origin, w*scale, h*scale))
            if i in POLYGONS:
                for points in POLYGONS[i]:
                    pg.draw.polygon(canvas, (103, 124, 141), [origin+pg.Vector2(p)*scale for p in points])
            else:
                for x, y, radius in MAPS[i][1]:
                    pg.draw.circle(canvas, (103, 124, 141), origin+pg.Vector2(x, y)*scale, max(1, radius*scale))
            for j, value in enumerate(textwrap.wrap(MAP_DESCRIPTIONS[i], 32)):
                text(value, (rect.x+12, rect.y+139+j*16), 12, muted)
        for name, label in (('play', 'Resume match' if world.time else 'Start match'),
                            ('new', 'New seed & start'), ('teams', 'Teams & presets'), ('orders', 'Team instructions'), ('stats', 'Career statistics'), ('quit', 'Quit')):
            button(self.buttons[name], label)
        names = [team['name'] if team else 'Random draft' for team in world.team_presets]
        text(f'CURRENT MATCH:  Cyan / {names[0]}    vs    Coral / {names[1]}', (56, 650), 14, accent)
        text(f'{world.map_name}  |  Seed {world.seed}  |  Match time {world.time:.1f}s  |  Simulation paused in menus', (56, 775), 14, muted)
        text('Esc opens this menu during play. Enter starts or resumes. X in the arena exits.', (56, 810), 14, muted)
