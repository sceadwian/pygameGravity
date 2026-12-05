"""Manager instructions shown in the paused main-menu flow."""
import pygame as pg
import theme as T
from tactics import MENTALITIES, SPACING, SUPPORT
import team_call

BACK = pg.Rect(56, 775, 240, 42)


def choices():
    for team in (0, 1):
        x = 56+team*680
        rows = (('mentalities', MENTALITIES), ('spacing', SPACING), ('support', SUPPORT), ('call_mode', team_call.MODES))
        for row, (field, labels) in enumerate(rows):
            for value, label in enumerate(labels):
                yield team, field, value-1 if field == 'mentalities' else value, label, pg.Rect(x+20+value*198, 244+row*105, 188, 38)


def handle(event, mouse):
    if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE: return 'orders_back', None
    if event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and mouse is not None:
        if BACK.collidepoint(mouse): return 'orders_back', None
        for team, field, value, _, rect in choices():
            if rect.collidepoint(mouse): return 'order', (team, field, value)


def draw(canvas, fonts, world):
    ink, muted = T.INK, T.MUTED
    colors = T.TEAMS
    def text(value, pos, size=16, color=ink, family='mono', anchor='topleft'):
        return canvas.text(value, pos, size, color, family, anchor)
    text('Team instructions', (56, 72), 32, ink, 'head')
    text('Influence decisions. Momentum, mistakes, injuries and ammunition still determine what is possible.', (56, 119), 16, muted)
    notes = (('MENTALITY', 'Risk, engagement range, withdrawal and reload timing.'),
             ('SPACING', 'Prefer nearby allies about 140 / 240 / 360 units away.'),
             ('SUPPORT PRIORITY', 'Solo choices / balanced help / stronger cover priorities.'),
             ('TEAM CALL', 'Auto: Push / Hold / Fall back from numbers and health; mentality sets when.'))
    for team in (0, 1):
        x = 56+team*680
        canvas.panel((x, 163, 640, 480), radius=12, border=T.mix(T.BORDER, colors[team], .35))
        canvas.rect(colors[team], (x+1, 172, 4, 30), border_radius=2)
        preset = world.team_presets[team]
        text(T.TEAM_NAMES[team]+' / '+(preset['name'] if preset else 'Random draft'), (x+20, 176), 22, colors[team], 'head')
        for row, (label, note) in enumerate(notes):
            text(label, (x+20, 217+row*105), 13, muted, 'head')
            text(note, (x+20, 288+row*105), 14, muted)
    for team, field, value, label, rect in choices():
        active = getattr(world, field)[team] == value
        canvas.button(rect, label, active=active, size=15)
        if active: canvas.rect(colors[team], (rect.x+6, rect.bottom-4, rect.width-12, 2), border_radius=1)
    text('Cover partners keep firing while teammates reload. Optional reload delays last about 2.5 seconds.', (56, 673), 14)
    text('Regrouping seeks a nearby ally; two-leg route previews are intentions, not guaranteed future landings.', (56, 703), 14)
    text('Changes take effect on resume and survive rematches / map changes. Roles are set per player in Build a team.', (56, 733), 14, muted)
    canvas.button(BACK, 'Back to menu', size=16)
    text('G opens these instructions during a match. D shows routes and support links.', (330, 789), 14, muted)
