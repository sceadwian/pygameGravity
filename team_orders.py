"""Manager instructions shown in the paused main-menu flow."""
import pygame as pg
from tactics import MENTALITIES, SPACING, SUPPORT

BACK = pg.Rect(56, 775, 240, 42)


def choices():
    for team in (0, 1):
        x = 56+team*680
        for row, (field, labels) in enumerate((('mentalities', MENTALITIES), ('spacing', SPACING), ('support', SUPPORT))):
            for value, label in enumerate(labels):
                yield team, field, value-1 if field == 'mentalities' else value, label, pg.Rect(x+20+value*198, 244+row*140, 188, 38)


def handle(event, mouse):
    if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE: return 'orders_back', None
    if event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and mouse is not None:
        if BACK.collidepoint(mouse): return 'orders_back', None
        for team, field, value, _, rect in choices():
            if rect.collidepoint(mouse): return 'order', (team, field, value)


def draw(canvas, fonts, world):
    ink, muted = (220, 231, 241), (121, 143, 166)
    colors = ((70, 223, 222), (255, 140, 99))
    def text(value, pos, size=16, color=ink):
        canvas.blit(fonts[size].render(value, True, color), pos)
    text('Team instructions', (56, 77), 28)
    text('Influence decisions. Momentum, mistakes, injuries and ammunition still determine what is possible.', (56, 119), 16, muted)
    notes = (('MENTALITY', 'Risk, engagement range, withdrawal and reload timing.'),
             ('SPACING', 'Prefer nearby allies about 140 / 240 / 360 units away.'),
             ('SUPPORT PRIORITY', 'Solo choices / balanced help / stronger cover priorities.'))
    for team in (0, 1):
        x = 56+team*680
        pg.draw.rect(canvas, (16, 25, 38), (x, 163, 640, 480), border_radius=10)
        preset = world.team_presets[team]
        text(('CYAN' if team == 0 else 'CORAL')+' / '+(preset['name'] if preset else 'Random draft'), (x+20, 182), 20, colors[team])
        for row, (label, note) in enumerate(notes):
            text(label, (x+20, 217+row*140), 14, muted)
            text(note, (x+20, 294+row*140), 14, muted)
    for team, field, value, label, rect in choices():
        active = getattr(world, field)[team] == value
        pg.draw.rect(canvas, (38, 65, 80) if active else (24, 35, 50), rect, border_radius=5)
        text(label, (rect.x+12, rect.y+10), 16, colors[team] if active else muted)
    text('Cover partners keep firing while teammates reload. Optional reload delays last about 2.5 seconds.', (56, 673), 14)
    text('Regrouping seeks a nearby ally; two-leg route previews are intentions, not guaranteed future landings.', (56, 703), 14)
    text('Changes take effect on resume and survive rematches / map changes. Saved presets currently store players only.', (56, 733), 14, muted)
    pg.draw.rect(canvas, (27, 45, 61), BACK, border_radius=6)
    text('Back to menu', (72, 787))
    text('G opens these instructions during a match. D shows routes and support links.', (330, 789), 14, muted)
