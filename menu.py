"""Arena selection and saved multi-match statistics, independent of match input."""
import textwrap
import pygame as pg
import theme as T
from portrait_manager import portrait_label
from arena_maps import MAPS, MAP_SIZES, POLYGONS, MAP_DESCRIPTIONS
from version import VERSION
from team_builder import TeamBuilder
from stats_screen import StatsScreen
import team_orders
from tournament_ui import TournamentScreen
from career_ui import CareerScreen
from fighter_classes import SHORT as CLASS_SHORT, COLORS as CLASS_COLORS
from match_series import FORMATS, LABELS as FORMAT_LABELS, THREE
from core_mode import MODES, LABELS as MODE_LABELS, CORE
import audio
import impacts


class MainMenu:
    def __init__(self, history_path, opened=True, team_path=None):
        self.page = 'home' if opened else None
        self.history_path = history_path
        self.stats = StatsScreen(history_path)   # v0.24: tabs, sortable tables, charts
        self.stats_team = None
        self.builder = TeamBuilder(team_path or history_path.parent/'team_presets.json', history_path)
        self.tournament = TournamentScreen((team_path or history_path.parent/'team_presets.json').with_name('tournament.json'),
                                           self.builder.store)
        # v0.23: smaller arena cards leave room for the match-up panel.
        self.cards = [pg.Rect(56+i % 5*268, 206+i//5*172, 252, 160) for i in range(10)]
        # v0.50: eight buttons (Career added).
        self.buttons = {name: pg.Rect(56+i*167, 712, 160, 50)
                        for i, name in enumerate(('play', 'new', 'teams', 'tournament', 'career', 'orders', 'stats', 'quit'))}
        self.career = CareerScreen((team_path or history_path.parent/'team_presets.json').with_name('careers'),
                                   self.builder.store)   # v0.50: career mode
        self.format_button = pg.Rect(1118, 567, 250, 28)   # v0.34: single round or three rounds
        self.mode_button = pg.Rect(918, 567, 190, 28)      # v0.35: Elimination or Core
        self.sound_button = pg.Rect(1218, 164, 160, 26)     # v0.49: sound volume (O mutes during play)
        self.effects_button = pg.Rect(1218, 132, 160, 26)   # v0.62: impact effects Full / Light / Off
        self.shake_button = pg.Rect(1050, 132, 160, 26)     # v0.62: screen shake on blasts (off by default)

    # The statistics screen keeps its own state; these keep the older names working.
    back = property(lambda self: self.stats.back)
    filters = property(lambda self: self.stats.filters)
    lines = property(lambda self: self.stats.lines)
    scroll = property(lambda self: self.stats.scroll)
    partial = property(lambda self: self.stats.partial, lambda self, v: setattr(self.stats, 'partial', v))
    manual = property(lambda self: self.stats.manual, lambda self, v: setattr(self.stats, 'manual', v))

    def refresh(self):
        """Open (or reload) the statistics page for self.stats_team, or career history when None."""
        if self.stats.team is not self.stats_team or self.stats.team is None and self.stats.tab in ('overview', 'matches'):
            self.stats.open(self.stats_team)
        else:
            self.stats.refresh()

    def handle(self, event, mouse=None):
        """Return an action for the application; all menu events stay isolated."""
        if self.page == 'teams': return self.builder.handle(event, mouse)
        if self.page == 'orders': return team_orders.handle(event, mouse)
        if self.page == 'tournament': return self.tournament.handle(event, mouse)
        if self.page == 'career': return self.career.handle(event, mouse)
        if self.page == 'stats':
            if self.stats.handle(event, mouse) == 'back': self.page = 'teams' if self.stats_team else 'home'
            return None
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE: return 'play', None
        if event.type == pg.KEYDOWN and event.key == pg.K_RETURN: return 'play', None
        if mouse is not None and event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            if self.format_button.collidepoint(mouse):
                now = self.builder.store.match_format
                return 'format', FORMATS[(FORMATS.index(now)+1) % len(FORMATS)]
            if self.sound_button.collidepoint(mouse):
                return 'sound', audio.next_volume(self.builder.store.sound_volume)
            if self.effects_button.collidepoint(mouse):
                return 'effects', impacts.next_level(self.builder.store.effects_level)
            if self.shake_button.collidepoint(mouse):
                return 'shake', not self.builder.store.screen_shake
            if self.mode_button.collidepoint(mouse):
                now = self.builder.store.match_mode
                return 'mode', MODES[(MODES.index(now)+1) % len(MODES)]
            for i, rect in enumerate(self.cards):
                if rect.collidepoint(mouse): return 'map', i
            for name, rect in self.buttons.items():
                if rect.collidepoint(mouse): return name, None
        return None

    def draw(self, canvas, fonts, world):
        # canvas is a paint.Painter (v0.21): logical 1440x860 coordinates drawn at window resolution.
        canvas.background()
        ink, muted, accent = T.INK, T.MUTED, T.ACCENT
        def text(value, pos, size=16, color=ink, family='mono', anchor='topleft'):
            return canvas.text(value, pos, size, color, family, anchor)
        def button(rect, label, variant='normal'):
            canvas.button(rect, label, variant, size=16)
        x = 56+text('GRAVITY ARENA', (56, 36), 15, ink, 'head')+14
        text(f'DEVELOPMENT LAB   /   v{VERSION}', (x, 37), 13, accent, 'head')
        if self.page == 'orders':
            team_orders.draw(canvas, fonts, world)
            return
        if self.page == 'teams':
            self.builder.draw(canvas, fonts, world)
            return
        if self.page == 'tournament':
            self.tournament.draw(canvas, world)
            return
        if self.page == 'career':
            self.career.draw(canvas, world)
            return
        if self.page == 'stats':
            self.stats.draw(canvas)
            return
        text('Choose the ground. Watch the consequences.', (56, 76), 32, ink, 'head')
        text('Five against five. Momentum, imperfect landings, and cover that breaks under fire.', (56, 122), 16, muted)
        x = 56+text('SELECT ARENA', (56, 170), 14, accent, 'head')+14
        text('Selecting a different arena resets the match with the same roster.', (x, 171), 13, muted, 'head')
        volume = self.builder.store.sound_volume     # v0.49
        canvas.button(self.sound_button, 'Sound:  '+(f'{volume}%' if volume else 'Off'), size=13, align='center')
        text('O mutes during play', (self.sound_button.x-12, self.sound_button.centery), 11, muted, 'head', 'midright')
        store = self.builder.store     # v0.62
        canvas.button(self.effects_button, 'Effects:  '+impacts.LEVEL_NAMES[store.effects_level], size=13, align='center')
        canvas.button(self.shake_button, 'Screen shake:  '+('On' if store.screen_shake else 'Off'), size=13, align='center')
        for i, rect in enumerate(self.cards):
            chosen = i == world.map_index
            hot = canvas.hover(rect)
            fill = T.mix(T.RAISED, T.ACCENT, .12) if chosen else (T.HOVER if hot else T.RAISED)
            canvas.panel(rect, color=fill, border=accent if chosen else (T.BORDER_HI if hot else T.BORDER), radius=9)
            text(f'{i+1:02}', (rect.x+12, rect.y+8), 14, accent if chosen else T.FAINT, 'head')
            text(MAPS[i][0], (rect.x+38, rect.y+8), 14, ink, 'head')
            self.draw_minimap(canvas, i, pg.Rect(rect.x+12, rect.y+32, rect.w-24, 86), chosen or hot)
            for j, value in enumerate(textwrap.wrap(MAP_DESCRIPTIONS[i], 36)[:2]):
                text(value, (rect.x+12, rect.y+124+j*15), 11, muted, 'head')
        self.draw_matchup(canvas, world)
        for name, label in (('play', 'Resume match' if world.time else 'Start match'),
                            ('new', 'New seed & start'), ('teams', 'Teams & presets'), ('tournament', 'Tournament'),
                            ('career', 'Career'), ('orders', 'Team instructions'), ('stats', 'Statistics'), ('quit', 'Quit')):
            canvas.button(self.buttons[name], label, 'primary' if name == 'play' else ('danger' if name == 'quit' else 'normal'),
                          size=15, align='center')
        if self.tournament.t is not None and not self.tournament.t.finished():
            b = self.buttons['tournament']
            canvas.circle(T.AMBER, (b.right-10, b.y+10), 4)   # a tournament is in progress
        text(f'{world.map_name}  |  Seed {world.seed}  |  Match time {world.time:.1f}s  |  Simulation paused in menus', (56, 784), 13, muted)
        text('Esc opens this menu during play. Enter starts or resumes. X in the arena exits.', (56, 812), 13, muted)

    def draw_minimap(self, canvas, i, box, bright):
        """The arena in miniature with the match's rock style and the two team walls."""
        w, h = MAP_SIZES[i]
        scale = min(box.w/w, box.h/h)
        origin = pg.Vector2(box.centerx-w*scale/2, box.y+(box.h-h*scale)/2)
        field = pg.Rect(round(origin.x), round(origin.y), round(w*scale), round(h*scale))
        canvas.rect((10, 16, 28), field, border_radius=4)
        for side, color in ((0, T.TEAMS[0]), (1, T.TEAMS[1])):
            x = field.x+1 if side == 0 else field.right-3
            canvas.rect(T.dim(color, .9 if bright else .6), (x, field.y+4, 2, field.h-8))
        fill, edge = ((40, 56, 74), (110, 134, 158)) if bright else ((32, 46, 62), (80, 100, 122))
        if i in POLYGONS:
            for points in POLYGONS[i]:
                pts = [origin+pg.Vector2(p)*scale for p in points]
                canvas.polygon(fill, pts)
                canvas.polygon(edge, pts, 1)
        else:
            for x, y, radius in MAPS[i][1]:
                c = origin+pg.Vector2(x, y)*scale
                canvas.circle(fill, c, max(1, radius*scale))
                canvas.circle(edge, c, max(1, radius*scale), 1)
        canvas.rect(T.BORDER, field, 1, border_radius=4)

    def draw_matchup(self, canvas, world):
        """Current match-up: both teams' names, colours and lineups with class letters."""
        panel = pg.Rect(56, 560, 1328, 136)
        canvas.panel(panel, title='Current match', radius=10)
        canvas.text('VS', (panel.centerx, panel.centery+8), 22, T.FAINT, 'head', 'center')
        fmt, mode = self.builder.store.match_format, self.builder.store.match_mode
        canvas.button(self.mode_button, 'Mode:  '+MODE_LABELS[mode], active=mode == CORE, size=13, align='center')
        canvas.button(self.format_button, 'Format:  '+FORMAT_LABELS[fmt], active=fmt == THREE, size=13, align='center')
        notes = ([('core opens at 30 s, 25 s to take it')] if mode == CORE else []) + (
                 ['survivor points; subs between rounds'] if fmt == THREE else [])
        canvas.text('  /  '.join(notes) or 'click to change; starts a new match',
                    (self.mode_button.x-12, self.mode_button.centery), 11, T.MUTED, 'head', 'midright')
        fighters = world.fighters
        for side in (0, 1):
            preset = world.team_presets[side]
            color = T.TEAMS[side]
            x0 = panel.x+24 if side == 0 else panel.centerx+60
            canvas.rect(color, (x0-10, panel.y+36, 4, 80), border_radius=2)
            canvas.text(preset['name'] if preset else 'Random draft', (x0, panel.y+34), 22, color, 'head')
            canvas.text(('LEFT' if side == 0 else 'RIGHT')+' SIDE  /  '+T.TEAM_NAMES[side].title(),
                        (x0, panel.y+64), 11, T.MUTED, 'head')
            team = [f for f in fighters if f.team == side]
            x = x0
            for f in team:
                chip = pg.Rect(x, panel.y+86, 112, 26)
                canvas.rect(T.RAISED, chip, border_radius=6)
                canvas.rect(T.BORDER, chip, 1, border_radius=6)
                canvas.text(CLASS_SHORT[f.fighter_class], (chip.x+12, chip.centery), 11, CLASS_COLORS[f.fighter_class], 'head', 'center')
                portrait_label(canvas, f.character_id, f.name, chip.x+22, chip.centery, 22, chip.right-4, 12, T.INK, gap=4)
                x += 118
