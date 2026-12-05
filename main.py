"""Movement lab. Use --smoke to render a preview without opening a window."""
import argparse
import math
import os
import random
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--smoke', action='store_true')
parser.add_argument('--stats', action='store_true', help='Open the character stats panel')
parser.add_argument('--menu', action='store_true', help='Show the menu in headless previews too')
parser.add_argument('--no-telemetry', action='store_true')
parser.add_argument('--smoke-seconds', type=float, default=6)
parser.add_argument('--map', type=int, choices=range(1, 11), default=1)
args = parser.parse_args()
if args.smoke:
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
    os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame as pg
from simulation import World, Settings, WIDTH, HEIGHT, STEP
from arena_maps import MAPS
from rifle import facing, VIEW_HALF_ANGLE
import roles as R
import team_call
from fighter_classes import (SHORT as CLASS_SHORT, COLORS as CLASS_COLORS, HEAL_RANGE,
                             SHIELD_RADIUS, SHIELD_HALF_ANGLE)
from version import VERSION
from tactics import MENTALITIES, SPACING, SUPPORT
import textwrap
from telemetry import Recorder, DIRECTORY
from terrain import key
from menu import MainMenu
from perf_overlay import PerfMeter
from paint import Painter
import theme as T
import fighter_art as art

pg.init()
SIZE = (1440, 860)
screen = pg.display.set_mode(SIZE, pg.RESIZABLE)
pg.display.set_caption(f'Gravity Arena v{VERSION} | Rifle Lab')
# v0.21: everything is laid out in 1440x860 logical coordinates and drawn at the window's real
# resolution through a Painter, so a maximised window stays sharp (no stretched picture).
canvas = Painter.for_window(screen)
clock = pg.time.Clock()
fonts = {s: pg.font.SysFont('consolas', s) for s in (12, 14, 16, 20, 28)}  # kept for older callers
perf = PerfMeter()
perf_font = pg.font.SysFont('consolas', 12)
BG = T.BG
INK = T.INK
MUTED = T.MUTED
TEAMS = T.TEAMS
OFFSET = pg.Vector2()  # drawing offset inside the arena painter (world units)
settings = Settings()
telemetry = Recorder(enabled=not args.no_telemetry)
menu = MainMenu(DIRECTORY / 'character_history.sqlite3', opened=args.menu or (not args.smoke and not args.stats),
                team_path=Path(__file__).with_name('team_presets.json'))
try:
    initial_teams = menu.builder.store.matchup()
except ValueError as exc:
    initial_teams = [None, None]
    menu.builder.message = str(exc)
    menu.page = 'teams'
world = World(settings=settings, map_index=args.map-1, teams=initial_teams,
              random_classes=menu.builder.store.random_classes)
visual_rng = random.Random(8)
particles = []
shards = []
rings = []
selected = 0
paused = False
trails = True
debug = False
show_stats = args.stats
speeds = [.1, .25, .5, .75, 1, 2, 4]
speed_index = 4
accumulator = 0
dragging = None
fire_held = False
focused = True
tournament_match = None   # fixture index while a tournament match is being watched (v0.23)
poses = art.PoseTracker()   # v0.25: drawing-only memory of launches and landings


def save_simulated(sim_world, run):
    """Career history for tournament matches simulated without drawing."""
    if not telemetry.enabled: return
    try:
        from career_stats import CareerStore
        CareerStore(DIRECTORY/'character_history.sqlite3').update(run, sim_world, VERSION, set())
    except Exception as exc:
        print('Character history unavailable for a simulated match:', exc)


menu.tournament.on_simulated = save_simulated


def controlled():
    return next((f for f in world.fighters if f.human and f.alive), None)


def toggle_control():
    global fire_held, speed_index
    current = controlled()
    world.take_control(None if current is world.fighters[selected] else selected)
    fire_held = False
    speed_index = min(speed_index, speeds.index(1))


def mouse_canvas(pos):
    """Window pixels to logical layout coordinates (menus 1440x860; the match screen grows wider)."""
    return Painter.for_window(screen, grow=not menu.page).to_logical(pos)


def to_world(point):
    a = L['arena']
    return pg.Vector2((point[0]-a.x)*world.width/a.w, (point[1]-a.y)*world.height/a.h)


def to_screen(point):
    a = L['arena']
    return pg.Vector2(a.x+point[0]*a.w/world.width, a.y+point[1]*a.h/world.height)


def toggle_rifles():
    settings.shooting = not settings.shooting
    if not settings.shooting:
        world.bullets.clear()
        for fighter in world.fighters:
            fighter.muzzle = 0


def text(value, pos, size=16, color=INK, family='mono', anchor='topleft'):
    return canvas.text(value, pos, size, color, family, anchor)


def line(color, start, end, width=1):
    canvas.line(color, start, end, width)


def consume_events():
    for kind, pos, strength in world.events:
        if kind == 'flake':
            shards.append([pg.Vector2(pos), pg.Vector2(55, 0).rotate(visual_rng.uniform(0, 360)),
                           2.5, strength, visual_rng.uniform(0, 360)])
            continue
        color = {'launch': (104, 168, 227), 'catch': (98, 240, 182),
                 'slip': (255, 193, 103), 'collision': (255, 235, 196),
                 'hit': (255, 90, 105), 'spark': (244, 207, 134),
                 'death': (255, 75, 94), 'terrain': (173, 153, 121),
                 'shield': (240, 196, 110), 'shield_break': (255, 226, 160)}[kind]
        rings.append([pg.Vector2(pos), 0, .4, color, strength])
        for _ in range(int(7*strength)):
            vel = pg.Vector2(1, 0).rotate(visual_rng.uniform(0, 360))*visual_rng.uniform(25, 130)
            particles.append([pg.Vector2(pos), vel, .35, color])


def restart(new_seed=False, map_index=None, teams=None, seed=None, tournament_index=None):
    """New round. A tournament match (v0.23) gets its fixture's seed and Balanced orders; any
    other restart leaves tournament play, so only the first finish of a fixture counts."""
    global world, accumulator, fire_held, popover, summary_hidden, tournament_match
    mentalities = world.mentalities[:]
    spacing, support = world.spacing[:], world.support[:]
    call_mode = world.call_mode[:]
    if seed is None: seed = world.seed+1 if new_seed else world.seed
    world = World(seed, settings,
                  world.map_index if map_index is None else map_index,
                  world.team_presets if teams is None else teams,
                  random_classes=menu.builder.store.random_classes)
    tournament_match = tournament_index
    if tournament_index is None:
        world.mentalities = mentalities
        world.spacing, world.support = spacing, support
        # v0.30: the call switch survives rematches and map changes; new teams get their default.
        if teams is None: world.call_mode = call_mode
    telemetry.close('restart')
    accumulator = 0
    fire_held = False
    popover = None
    summary_hidden = False
    particles.clear()
    shards.clear()
    rings.clear()


sliders = [('Launch power', 'power', 140, 480, 'Speed of each surface push-off'),
           ('Surface grip', 'grip', .05, 1, 'Catch odds and sliding friction'),
           ('Elasticity', 'bounce', .1, .95, 'Energy retained in collisions'),
           ('Center traffic', 'traffic', 0, 1, 'Preference for shared crossing lanes')]
DIAL_SHORT = {'power': 'Launch', 'grip': 'Grip', 'bounce': 'Bounce', 'traffic': 'Traffic'}
# In-match team instructions (v0.22): field, label, option names, value of the first option, hint.
TACTIC_FIELDS = (('mentalities', 'MENTALITY', MENTALITIES, -1, 'risk, engagement range, withdrawal and reload timing'),
                 ('spacing', 'SPACING', SPACING, 0, 'how far apart teammates like to stay (140 / 240 / 360)'),
                 ('support', 'SUPPORT', SUPPORT, 0, 'how strongly fighters cover and help teammates'))
SIDEBAR_W = 300
L = {}                  # logical rects of the match screen, rebuilt every frame by layout()
popover = None          # ('tactic', team, field) or ('map',) while a small picker is open
tactics_used = False    # the tactics pills pulse softly until the player has opened one
dials_open = False      # arena dials are tucked into one line at the bottom of the sidebar
summary_hidden = False  # H hides the end-of-match summary to look at the final positions


def fmt_time(t):
    return f'{int(t//60):02}:{t % 60:04.1f}'


def layout(width):
    """Match-screen rects in logical units. width is 1440 or more: on wide windows the logical
    canvas grows sideways, the sidebar stays at the right edge and the arena takes the space."""
    L.clear()
    side = pg.Rect(round(width)-24-SIDEBAR_W, 16, SIDEBAR_W, 828)
    box = pg.Rect(24, 100, side.x-16-24, 712)
    s = min(box.w/world.width, box.h/world.height)
    w, h = round(world.width*s), round(world.height*s)
    # The arena keeps the map's proportions, so on very wide windows it is height-limited: keep it
    # beside the sidebar and centre the pair instead of leaving a gap between them.
    spare = box.w-w
    arena = pg.Rect(box.x+spare//2, box.y, w, h)
    side.x = arena.right+16
    L.update(side=side, arena=arena)
    L['map'] = pg.Rect(arena.centerx-95, 60, 190, 32)
    for team in range(2):
        start = arena.left if team == 0 else arena.right-413
        L[('tag', team)] = pg.Rect(start, 60, 58, 32)
        for j, (field, *_) in enumerate(TACTIC_FIELDS):
            L[('tactic', team, field)] = pg.Rect(start+62+j*117, 60, 113, 32)
    x = side.x+12
    L['close'] = pg.Rect(side.right-44, side.y+12, 32, 28)
    L['slow'] = pg.Rect(x+84, side.y+12, 28, 28)
    L['fast'] = pg.Rect(x+156, side.y+12, 28, 28)
    L['orders'] = pg.Rect(x, side.y+50, 88, 28)
    L['menu'] = pg.Rect(x+94, side.y+50, 88, 28)
    L['rifles'] = pg.Rect(x+188, side.y+50, 88, 28)
    cards, y = {}, side.y+96
    for team in range(2):
        L[('group', team)] = y
        y += 22
        for idx, f in enumerate(world.fighters):
            if f.team == team:
                cards[idx] = pg.Rect(x, y, 276, 28)
                y += 30
        y += 8
    L['cards'] = cards
    L['inspect'] = y+4
    L['play'] = pg.Rect(x, y+200, 276, 30)
    L['dials'] = pg.Rect(x, side.bottom-52, 276, 40)
    panel = pg.Rect(side.x+6, L['dials'].y-6-4*44-16, SIDEBAR_W-12, 4*44+16)
    L['dials_panel'] = panel
    for i in range(len(sliders)):
        L[('slider', i)] = pg.Rect(panel.x+14, panel.y+12+i*44+26, panel.w-28, 6)
    summary = pg.Rect(0, 0, 620, 408)
    summary.center = arena.center
    L['summary'] = summary
    L['summary_buttons'] = {name: pg.Rect(summary.x+26+i*144, summary.bottom-54, 132, 34)
                            for i, name in enumerate(('rematch', 'new', 'stats', 'hide'))}


def caret(x, y, color, up=False):
    d = -1 if up else 1
    canvas.polygon(color, [(x-4, y-2*d), (x+4, y-2*d), (x, y+3*d)])


def popover_items():
    """(rect, label, active, action) rows of the open picker."""
    if popover is None: return []
    if popover[0] == 'map':
        r = L['map']
        return [(pg.Rect(r.x, r.bottom+6+i*26, r.w, 26), f'{i+1:02}  {name}', i == world.map_index, ('map', i))
                for i, (name, _) in enumerate(MAPS)]
    _, team, field = popover
    r = L[('tactic', team, field)]
    _, _, names, base, _ = next(t for t in TACTIC_FIELDS if t[0] == field)
    return [(pg.Rect(r.x, r.bottom+6+i*28, max(r.w, 140), 28), name, getattr(world, field)[team] == i+base,
             ('order', team, field, i+base)) for i, name in enumerate(names)]


def draw_top_bar():
    arena = L['arena']
    cx = arena.centerx
    text('GRAVITY ARENA', (arena.left, 14), 22, INK, 'head')
    if tournament_match is not None and menu.tournament.t is not None:
        text('TOURNAMENT  /  '+menu.tournament.stage_label(tournament_match).upper(), (arena.left, 41), 11, T.ACCENT, 'head')
    else:
        text(f'v{VERSION}  /  seed {world.seed}', (arena.left, 41), 11, T.FAINT, 'head')
    # Scoreboard: fighters still alive per team, match clock in the middle.
    for team in range(2):
        sign, anchor = (-1, 'midright') if team == 0 else (1, 'midleft')
        alive = sum(f.alive and f.team == team for f in world.fighters)
        text(str(alive), (cx+sign*58, 31), 38, TEAMS[team], 'head', anchor)
        preset = world.team_presets[team]
        text((preset['name'] if preset else 'Random draft')[:20], (cx+sign*96, 24), 16, TEAMS[team], 'head', anchor)
        name_w = text(T.TEAM_NAMES[team], (cx+sign*96, 43), 10, T.dim(TEAMS[team], .7), 'head', anchor)
        L.pop(('call', team), None)
        if world.call_mode[team] == team_call.AUTO:
            call = world.calls[team]
            w = 74 if call == 'Fall back' else 50
            chip = pg.Rect(0, 36, w, 15)
            if team == 0: chip.right = round(cx-96-name_w-8)
            else: chip.x = round(cx+96+name_w+8)
            fresh = world.time-world.call_since[team] < 1.2 and world.call_since[team] > 0
            canvas.chip(chip, call.upper(), team_call.COLORS[call], filled=fresh, size=9)
            L[('call', team)] = chip
    status = 'FINAL' if world.round_over else ('PAUSED' if paused else 'LIVE')
    clock_color = T.MUTED if world.round_over else (T.AMBER if paused else INK)
    text(fmt_time(world.time), (cx, 24), 18, clock_color, 'mono', 'center')
    text(status, (cx, 44), 10, T.GOOD if status == 'LIVE' else clock_color, 'head', 'center')
    # Tactics pills: discreet, but outlined in the team colour with a caret, pulsing until first used.
    pulse = 0 if tactics_used else .5+.5*math.sin(pg.time.get_ticks()/1000*3)
    for team in range(2):
        color = TEAMS[team]
        tag = L[('tag', team)]
        canvas.rect(T.mix(T.SURFACE, color, .14), tag, border_radius=T.RADIUS)
        canvas.rect(T.mix(T.BORDER, color, .5), tag, 1, border_radius=T.RADIUS)
        text(T.TEAM_NAMES[team], (tag.centerx, tag.y+11), 11, color, 'head', 'center')
        text('TACTICS', (tag.centerx, tag.y+23), 9, T.dim(color, .75), 'head', 'center')
        for field, label, names, base, _ in TACTIC_FIELDS:
            r = L[('tactic', team, field)]
            opened = popover == ('tactic', team, field)
            hot = canvas.hover(r) and popover is None
            canvas.rect(T.SHADOW, r.move(0, 2), border_radius=T.RADIUS)
            canvas.rect(T.HOVER if hot or opened else T.RAISED, r, border_radius=T.RADIUS)
            border = color if hot or opened else T.mix(T.BORDER, color, .25+.5*pulse)
            canvas.rect(border, r, 1, border_radius=T.RADIUS)
            text(label, (r.x+10, r.y+4), 9, MUTED, 'head')
            text(names[getattr(world, field)[team]-base], (r.x+10, r.y+14), 13, INK, 'head')
            caret(r.right-13, r.centery, color, opened)
    r = L['map']
    opened = popover == ('map',)
    hot = canvas.hover(r) and popover is None
    canvas.rect(T.SHADOW, r.move(0, 2), border_radius=T.RADIUS)
    canvas.rect(T.HOVER if hot or opened else T.RAISED, r, border_radius=T.RADIUS)
    canvas.rect(T.ACCENT if hot or opened else T.BORDER, r, 1, border_radius=T.RADIUS)
    text('ARENA  /  resets the match', (r.x+10, r.y+4), 9, MUTED, 'head')
    text(f'{world.map_index+1:02}  {world.map_name}', (r.x+10, r.y+14), 13, INK, 'head')
    caret(r.right-13, r.centery, T.ACCENT, opened)


def draw_card(idx, f, r):
    color = TEAMS[f.team]
    chosen = idx == selected
    fill = T.ACCENT_SOFT if chosen else (T.HOVER if canvas.hover(r) else (T.RAISED if f.alive else T.SURFACE))
    canvas.rect(fill, r, border_radius=6)
    canvas.rect(T.ACCENT if chosen else (T.BORDER if f.alive else T.mix(T.SURFACE, T.BORDER, .5)), r, 1, border_radius=6)
    canvas.rect(color if f.alive else T.FAINT, (r.x+1, r.y+6, 3, r.h-12), border_radius=1)
    cy = r.centery
    text(f.short_name[:3], (r.x+11, cy), 13, color if f.alive else T.FAINT, 'head', 'midleft')
    cls_color = CLASS_COLORS[f.fighter_class] if f.alive else T.FAINT
    chip = pg.Rect(r.x+46, cy-8, 18, 16)
    canvas.rect(T.mix(T.RAISED, cls_color, .22), chip, border_radius=4)
    text(CLASS_SHORT[f.fighter_class], chip.center, 10, cls_color, 'head', 'center')
    if f.role != 'Free':
        role_color = R.COLORS[f.role] if f.alive else T.FAINT
        tag = pg.Rect(r.x+66, cy-8, 14, 16)
        canvas.rect(T.mix(T.RAISED, role_color, .18), tag, border_radius=4)
        # Shapes, not letters (A and H already mean Assault and Healer): Advance points at the enemy
        # wall, Hold is a block, Flank a chevron toward its lane, Escort two linked dots, Support a ring.
        tx, ty = tag.center
        if f.role == 'Advance':
            d = 1 if f.team == 0 else -1
            canvas.polygon(role_color, [(tx-3*d, ty-4), (tx-3*d, ty+4), (tx+4*d, ty)])
        elif f.role == 'Hold': canvas.rect(role_color, (tx-3, ty-3, 7, 7), border_radius=1)
        elif f.role == 'Flank':
            d = -1 if f.lane < 0 else 1
            canvas.lines(role_color, False, [(tx-4, ty-2*d), (tx, ty+2*d), (tx+4, ty-2*d)], 2)
        elif f.role == 'Escort':
            canvas.line(role_color, (tx-3, ty+3), (tx+3, ty-3), 1)
            canvas.circle(role_color, (tx-3, ty+3), 2)
            canvas.circle(role_color, (tx+3, ty-3), 2)
        else: canvas.circle(role_color, (tx, ty), 4, 2)
    if not f.alive:
        text('OUT', (r.x+84, cy), 12, T.FAINT, 'head', 'midleft')
        text(f'{f.kills}K', (r.right-9, cy), 12, T.FAINT, 'mono', 'midright')
        return
    ratio = f.health/f.max_health
    canvas.bar((r.x+84, cy-5, 74, 5), ratio, T.GOOD if ratio > .35 else T.DANGER, T.PRESSED)
    if f.fighter_class == 'Tank' and f.shield_max:
        canvas.bar((r.x+84, cy+3, 74, 3), f.shield_hp/f.shield_max,
                   T.FAINT if f.shield_lockout else CLASS_COLORS['Tank'], T.PRESSED)
    elif f.fighter_class == 'Healer' and f.heal_pool_max:
        canvas.bar((r.x+84, cy+3, 74, 3), f.heal_pool/f.heal_pool_max,
                   T.AMBER if f.medkit_restocking else CLASS_COLORS['Healer'], T.PRESSED)
    text(f'{f.health:.0f}', (r.x+192, cy), 12, INK, 'mono', 'midright')
    text(f'R{f.reload:.1f}' if f.reload else f'{f.ammo}/{f.magazine}', (r.x+200, cy), 12,
         T.AMBER if f.reload else MUTED, 'mono', 'midleft')
    if f.human: text('YOU', (r.right-9, cy), 11, T.AMBER, 'head', 'midright')
    else: text(f'{f.kills}K', (r.right-9, cy), 12, INK if f.kills else T.FAINT, 'mono', 'midright')


def draw_inspector():
    side, x = L['side'], L['side'].x+12
    y = L['inspect']
    line(T.BORDER, (x, y), (side.right-12, y))
    f = world.fighters[selected]
    text(f.name[:20 if f.role == 'Free' else 11], (x, y+12), 18, TEAMS[f.team], 'head')
    canvas.chip((side.right-92, y+13, 80, 20), f.fighter_class.upper(), CLASS_COLORS[f.fighter_class], size=11)
    if f.role != 'Free':
        label = f.role.upper()
        if f.role == 'Flank': label += ' TOP' if f.lane < 0 else ' LOW'
        if f.role == 'Escort' and f.partner: label += ' '+f.partner.short_name[:3].upper()
        canvas.chip((side.right-196, y+13, 98, 20), label, R.COLORS[f.role], size=11)
    if f.alive:
        x2 = x+text(f.intention.upper(), (x, y+42), 13, INK, 'head')+10
        text(f.state.upper(), (x2, y+44), 10, MUTED, 'head')
        if world.call_mode[f.team] == team_call.AUTO:
            call = world.calls[f.team]
            canvas.chip((side.right-92, y+41, 80, 18), call.upper(), team_call.COLORS[call], size=10)
        reason = f.reason
    else:
        text('ELIMINATED', (x, y+42), 13, T.DANGER, 'head')
        reason = f.last
    for i, value in enumerate(textwrap.wrap(reason, 42)[:2]):
        text(value, (x, y+62+i*14), 11, MUTED)
    rows = [('HP', f.health, f.max_health, T.GOOD if f.health > .35*f.max_health else T.DANGER)]
    if f.fighter_class == 'Tank':
        rows.append(('SHIELD', f.shield_hp, f.shield_max, T.FAINT if f.shield_lockout else CLASS_COLORS['Tank']))
    elif f.fighter_class == 'Healer':
        rows.append(('RESTOCK' if f.medkit_restocking else 'MEDKIT', f.heal_pool, f.heal_pool_max,
                     T.AMBER if f.medkit_restocking else CLASS_COLORS['Healer']))
    rows.append(('AMMO', f.ammo, f.magazine, T.AMBER if f.reload else T.ACCENT))
    for i, (label, value, top, color) in enumerate(rows):
        ry = y+100+i*20
        text(label, (x, ry), 10, MUTED, 'head')
        canvas.bar((x+56, ry+3, 140, 6), value/top if top else 0, color, T.PRESSED)
        shown = f'R {f.reload:.1f}s' if label == 'AMMO' and f.reload else f'{value:.0f}/{top:.0f}'
        text(shown, (side.right-12, ry-1), 12, INK, 'mono', 'topright')
    rate = f'{100*f.hits/f.shots:.0f}%' if f.shots else '--'
    extra = (f'  Healed {f.healing_done:.0f}' if f.fighter_class == 'Healer'
             else (f'  Blocked {f.damage_blocked:.0f}' if f.fighter_class == 'Tank' else ''))
    ky = y+104+len(rows)*20
    text(f'Kills {f.kills}  Dmg {f.damage:.0f}  Hit {rate}{extra}', (x, ky), 12, INK)
    text(f'{f.weapon}  /  Aim {f.ratings["aim"]:.0f}  Grip {f.ratings["grip"]:.0f}  Jump {f.ratings["launch"]:.0f}', (x, ky+20), 12, MUTED)
    label = 'P  Release to AI' if f.human and f.alive else ('P  Play this fighter' if f.alive else 'Select a living fighter to play')
    canvas.button(L['play'], label, size=13, active=f.human, enabled=f.alive, align='center')


def draw_dials():
    r = L['dials']
    hot = canvas.hover(r)
    canvas.rect(T.HOVER if hot or dials_open else T.RAISED, r, border_radius=T.RADIUS)
    canvas.rect(T.ACCENT if dials_open else (T.BORDER_HI if hot else T.BORDER), r, 1, border_radius=T.RADIUS)
    text('ARENA DIALS', (r.x+10, r.y+6), 9, MUTED, 'head')
    values = '  '.join(f'{DIAL_SHORT[attr]} {getattr(settings, attr):.0f}' if attr == 'power'
                       else f'{DIAL_SHORT[attr]} {getattr(settings, attr):.0%}' for _, attr, *_ in sliders)
    text(values, (r.x+10, r.y+19), 12, INK, 'head')
    caret(r.right-13, r.y+10, T.ACCENT, not dials_open)
    if not dials_open: return
    panel = L['dials_panel']
    canvas.panel(panel, color=T.BG_TOP, border=T.BORDER_HI, radius=10)
    for i, (label, attr, low, high, desc) in enumerate(sliders):
        bar = L[('slider', i)]
        value = getattr(settings, attr)
        text(label, (bar.x, bar.y-22), 13, INK, 'head')
        text(f'{value:.0f}' if attr == 'power' else f'{value:.0%}', (bar.right, bar.y-22), 13, T.ACCENT, 'mono', 'topright')
        ratio = (value-low)/(high-low)
        canvas.bar(bar, ratio, T.ACCENT)
        end = bar.x+ratio*bar.w
        canvas.circle(T.SHADOW, (end, bar.centery+1), 7)
        canvas.circle(INK, (end, bar.centery), 6)
        canvas.circle(T.ACCENT, (end, bar.centery), 6, 2)


def draw_sidebar():
    side = L['side']
    x = side.x+12
    canvas.panel(side, radius=14)
    status = 'FINAL' if world.round_over else ('PAUSED' if paused else 'LIVE')
    status_color = T.GOOD if status == 'LIVE' else (T.AMBER if status == 'PAUSED' else T.MUTED)
    canvas.chip((x, side.y+15, 70, 22), status, status_color, filled=True)
    canvas.button(L['slow'], '-', size=16, align='center')
    canvas.button(L['fast'], '+', size=16, align='center')
    text(f'{speeds[speed_index]:g}x', ((L['slow'].right+L['fast'].x)/2, L['slow'].centery), 14, INK, 'mono', 'center')
    text('SPACE', (L['fast'].right+10, L['fast'].centery), 10, T.FAINT, 'head', 'midleft')
    canvas.button(L['close'], 'X', variant='danger', size=14, align='center')
    canvas.button(L['orders'], 'G  Orders', size=12, align='center')
    canvas.button(L['menu'], 'Esc  Menu', size=12, align='center')
    canvas.button(L['rifles'], 'F  Rifles '+('on' if settings.shooting else 'off'), size=12, align='center',
                  active=settings.shooting)
    for team in range(2):
        y = L[('group', team)]
        name_w = text(T.TEAM_NAMES[team], (x, y+3), 12, TEAMS[team], 'head')
        if world.call_mode[team] == team_call.AUTO:
            call = world.calls[team]
            text('/  '+call.upper(), (x+name_w+8, y+4), 11, team_call.COLORS[call], 'head')
        alive = sum(f.alive and f.team == team for f in world.fighters)
        text(f'{alive}/5 alive', (side.right-12, y+4), 11, MUTED, 'head', 'topright')
    for idx, r in L['cards'].items():
        draw_card(idx, world.fighters[idx], r)
    draw_inspector()
    draw_dials()


def team_totals(team):
    fs = [f for f in world.fighters if f.team == team]
    shots = sum(f.shots for f in fs)
    return dict(survivors=sum(f.alive for f in fs), kills=sum(f.kills for f in fs), damage=sum(f.damage for f in fs),
                accuracy=100*sum(f.hits for f in fs)/shots if shots else 0,
                healing=sum(f.healing_done for f in fs), blocked=sum(f.damage_blocked for f in fs))


def top_performer(team):
    fs = [f for f in world.fighters if f.team == team]
    best = max(fs, key=lambda f: f.damage+50*f.kills+.5*f.healing_done+.5*f.damage_blocked)
    extra = (f' / healed {best.healing_done:.0f}' if best.fighter_class == 'Healer'
             else (f' / blocked {best.damage_blocked:.0f}' if best.fighter_class == 'Tank' else ''))
    return f'{best.short_name} ({CLASS_SHORT[best.fighter_class]})  {best.kills}K / {best.damage:.0f} dmg{extra}'


def draw_summary():
    r = L['summary']
    win = TEAMS[world.winner] if world.winner is not None else INK
    canvas.panel(r, color=T.BG_TOP, border=T.mix(T.BORDER_HI, win, .6), radius=14)
    canvas.rect(win, (r.x+40, r.y+1, r.w-80, 3), border_radius=1)
    if world.winner is not None:
        preset = world.team_presets[world.winner]
        title = (preset['name'] if preset else T.TEAM_NAMES[world.winner]).upper()+' WINS'
    else:
        title = world.result
    text(title, (r.centerx, r.y+36), 32, win, 'head', 'center')
    if tournament_match is not None and menu.tournament.t is not None:
        text(menu.tournament.stage_label(tournament_match).upper()+'  /  RESULT SAVED', (r.centerx, r.y+8), 10, T.ACCENT, 'head', 'center')
    text(f'{world.map_name}   /   {fmt_time(world.time)}   /   seed {world.seed}', (r.centerx, r.y+66), 13, MUTED, 'head', 'center')
    cx = r.centerx
    names = [(p['name'] if p else 'Random draft')[:22] for p in world.team_presets]
    text(names[0], (r.x+30, r.y+90), 15, TEAMS[0], 'head')
    text(names[1], (r.right-30, r.y+90), 15, TEAMS[1], 'head', 'topright')
    totals = [team_totals(0), team_totals(1)]
    rows = (('Survivors', 'survivors', '{:.0f}'), ('Kills', 'kills', '{:.0f}'), ('Damage dealt', 'damage', '{:.0f}'),
            ('Accuracy', 'accuracy', '{:.0f}%'), ('Healing', 'healing', '{:.0f}'), ('Shield blocks', 'blocked', '{:.0f}'))
    for i, (label, field, form) in enumerate(rows):
        y = r.y+126+i*28
        a, b = totals[0][field], totals[1][field]
        top = max(a, b, 1e-9)
        text(label, (cx, y), 12, MUTED, 'head', 'center')
        canvas.bar((cx-70-150, y-3, 150, 6), 0, TEAMS[0], T.PRESSED)
        if a: canvas.rect(TEAMS[0] if a >= b else T.dim(TEAMS[0], .6), (cx-70-150*a/top, y-3, 150*a/top, 6), border_radius=3)
        canvas.bar((cx+70, y-3, 150, 6), b/top, TEAMS[1] if b >= a else T.dim(TEAMS[1], .6), T.PRESSED)
        text(form.format(a), (r.x+30, y), 14, INK if a >= b else MUTED, 'mono', 'midleft')
        text(form.format(b), (r.right-30, y), 14, INK if b >= a else MUTED, 'mono', 'midright')
    y = r.y+126+len(rows)*28+4
    text('TOP PERFORMERS', (cx, y), 10, MUTED, 'head', 'center')
    text(top_performer(0), (r.x+30, y+18), 12, TEAMS[0])
    text(top_performer(1), (r.right-30, y+18), 12, TEAMS[1], 'mono', 'topright')
    labels = dict(rematch='R  Rematch', new='N  New seed', stats='S  Fighter stats', hide='H  Hide')
    if tournament_match is not None: labels.update(rematch='Tournament table', new='Esc  Menu')
    for name, rect in L['summary_buttons'].items():
        canvas.button(rect, labels[name], 'primary' if name == 'rematch' else ('ghost' if name == 'hide' else 'normal'),
                      size=13, align='center')


def draw_popover():
    items = popover_items()
    if not items: return
    box = items[0][0].unionall([item[0] for item in items]).inflate(8, 8)
    canvas.panel(box, color=T.BG_TOP, border=T.BORDER_HI, radius=8)
    for rect, label, active, _ in items:
        hot = canvas.hover(rect)
        if active: canvas.rect(T.ACCENT_SOFT, rect, border_radius=5)
        elif hot: canvas.rect(T.HOVER, rect, border_radius=5)
        text(label, (rect.x+10, rect.centery), 13, INK if active or hot else MUTED, 'head', 'midleft')
        if active: canvas.circle(T.ACCENT, (rect.right-12, rect.centery), 3)


def draw_tooltip():
    if popover or canvas.mouse is None: return
    for team in range(2):
        for field, label, _, _, hint in TACTIC_FIELDS:
            r = L[('tactic', team, field)]
            if canvas.hover(r):
                canvas.tooltip(f'{T.TEAM_NAMES[team].title()} {label.lower()}: {hint}. Click to change; it applies at once.',
                               (r.x, r.bottom+6))
                return
        chip = L.get(('call', team))
        if chip and canvas.hover(chip):
            since = fmt_time(max(0, world.call_since[team]))
            why = world.call_reason[team] or 'start of the match'
            canvas.tooltip(f'{T.TEAM_NAMES[team].title()} team call: {world.calls[team]} since {since} ({why}). '
                           'Auto; switch it off in Orders (G).', (chip.x, chip.bottom+6))
            return
        if canvas.hover(L[('tag', team)]):
            canvas.tooltip('Team instructions. Click for the full orders page (G).', (L[('tag', team)].x, L[('tag', team)].bottom+6))
            return
    if canvas.hover(L['dials']):
        canvas.tooltip('Arena physics dials. Click to open or close.', (L['dials'].x, L['dials'].y-32))


def draw():
    global canvas, OFFSET
    layout(canvas.width)
    canvas.background()
    draw_top_bar()
    ui_canvas, arena_rect = canvas, L['arena']
    canvas, OFFSET = canvas.sub(arena_rect.w/world.width, arena_rect.topleft), pg.Vector2()
    arena = pg.Rect(0, 0, world.width, world.height)
    canvas.rect((12, 19, 32), arena, border_radius=12)
    canvas.set_clip(arena)
    for x in range(0, world.width, 40):
        for y in range(0, world.height, 40):
            canvas.circle((29, 42, 60), OFFSET+(x, y), 1)
    for side, color in ((0, TEAMS[0]), (world.width-4, TEAMS[1])):
        canvas.rect(color, (OFFSET.x+side, OFFSET.y+18, 4, world.height-36))
    for center, radius in world.islands:
        rock = world.damaged_terrain.get(key(center, radius))
        if rock:
            canvas.blit(rock.draw_surface(), OFFSET+rock.origin)
            continue
        p = OFFSET+center
        canvas.circle((7, 12, 21), p+(5, 7), radius+4)
        canvas.circle((32, 46, 62), p, radius)
        canvas.circle((77, 100, 120), p, radius, 2)
        canvas.circle((46, 65, 83), p, max(1, radius-9), 1)
        line((65, 84, 103), p+(-9, 0), p+(9, 0))
        line((65, 84, 103), p+(0, -9), p+(0, 9))
    for p, age, lifetime, color, strength in rings:
        fade = 1-age/lifetime
        canvas.circle(tuple(int(c*fade) for c in color), OFFSET+p,
                       max(1, int(8+age*65*strength)), 1)
    for p, v, life, color in particles:
        if color == (173, 153, 121):
            canvas.rect(color, (* (OFFSET+p), 4, 3))
        else:
            line(color, OFFSET+p, OFFSET+p-v*.025, 2)
    for p, velocity, life, size, angle in shards:
        points = [OFFSET+p+pg.Vector2(x*size, y*size).rotate(angle)
                  for x, y in ((-1, -.5), (.3, -1), (1, .4), (-.4, .8))]
        canvas.polygon((100, 112, 122), points)
    for bullet in world.bullets:
        p = OFFSET+bullet.pos
        tail = p-bullet.vel.normalize()*22
        line(TEAMS[bullet.owner.team], tail, p, 2)
        line((255, 249, 213), p-bullet.vel.normalize()*7, p, 2)
    # v0.26 team kits: colour, trim and helmet pattern of each side (theme.set_match_colors).
    kits = [art.kit_for(TEAMS[i], T.trim_rgb(T.TEAM_KITS[i][0]), T.TEAM_KITS[i][1]) for i in (0, 1)]
    for pos, angle, alpha in poses.spent_mags(world):   # v0.27: magazines dropped at a reload
        art.draw_mag(canvas.surface, canvas.at(OFFSET+pos), angle, canvas.scale, alpha)
    for idx, f in enumerate(world.fighters):
        color = TEAMS[f.team]
        p = OFFSET+f.pos
        if not f.alive:
            if f.death_age < 3:
                # v0.25: a downed fighter drifts limp and greyed, fading out over three seconds.
                pose, face, legs = poses.pose(world, f)
                art.draw(canvas.surface, canvas.at(p), face, canvas.scale, f.fighter_class, kits[f.team],
                         pose, legs, dead=True, class_color=CLASS_COLORS[f.fighter_class],
                         alpha=int(255*max(0, 1-f.death_age/3)))
            continue
        if trails and len(f.trail) > 1:
            for j in range(1, len(f.trail)):
                dim = .12+.40*j/len(f.trail)
                line(tuple(int(c*dim) for c in color), OFFSET+f.trail[j-1], OFFSET+f.trail[j], 2)
        if (debug or idx == selected) and f.role == 'Hold' and f.home is not None:
            # v0.28: the home zone (same rule as roles.zone_miss, without the landing allowance).
            depth, band = world.width*R.HOLD_LINE, world.width*R.HOLD_BAND
            x0 = depth-band if f.team == 0 else world.width-depth-band
            y0, y1 = max(0, f.home.y-world.height*R.HOLD_LANE), min(world.height, f.home.y+world.height*R.HOLD_LANE)
            canvas.rect(T.dim(R.COLORS['Hold'], .55), (OFFSET.x+x0, OFFSET.y+y0, 2*band, y1-y0), 1, border_radius=6)
        if (debug or idx == selected) and f.role == 'Flank' and f.lane:
            # v0.29: the flank lane, a band along the top or bottom edge.
            x0, y0, x1, y1 = R.lane_rect(world, f)
            canvas.rect(T.dim(R.COLORS['Flank'], .5), (OFFSET.x+x0, OFFSET.y+y0, x1-x0, y1-y0), 1, border_radius=6)
        if (debug or idx == selected) and f.role == 'Escort' and f.partner and f.partner.alive:
            # v0.29: the escort link, dashed, to the partner it guards.
            a, b = p, OFFSET+f.partner.pos
            for k in range(0, 24, 2):
                line(T.dim(R.COLORS['Escort'], .75), a.lerp(b, k/24), a.lerp(b, (k+1)/24), 1)
        if debug or idx == selected:
            partner = f.support_target or f.regroup_target
            if partner and partner.alive:
                if partner is not f.partner: line((103, 197, 146), p, OFFSET+partner.pos, 1)   # escort link shows instead
                canvas.circle((103, 197, 146), OFFSET+partner.pos, 29, 1)
            if debug and len(f.planned_route) > 1:
                for a, b in zip(f.planned_route, f.planned_route[1:]):
                    for k in range(0, 20, 2):
                        line((200, 174, 108), OFFSET+a.lerp(b, k/20), OFFSET+a.lerp(b, (k+1)/20))
                canvas.circle((200, 174, 108), OFFSET+f.planned_route[-1], 8, 1)
            if f.state == 'drifting':
                line((60, 88, 109), p, OFFSET+f.goal)
                canvas.circle((93, 125, 147), OFFSET+f.goal, 5, 1)
                line(color, p, p+f.vel*.16)
        if f.beam_target is not None:
            # Healing beam: a soft green band with a bright core and a slow pulse.
            end = OFFSET+f.beam_target.pos
            pulse = 2+int(2*(1+math.sin(world.time*9)))
            line((46, 120, 78), p, end, 4+pulse)
            line((120, 235, 160), p, end, 2)
            canvas.circle((120, 235, 160), end, 15+pulse, 1)
        if f.fighter_class == 'Healer' and (idx == selected or debug) and f.heal_pool > 0:
            canvas.circle((38, 74, 56), p, HEAL_RANGE, 1)
        if f.shield_raise > 0:
            # Shield arc: opens as it rises, dims as its HP drops, flashes white when struck.
            spread = SHIELD_HALF_ANGLE*f.shield_raise
            steps = max(2, int(spread/6))
            arc = [p+facing(f).rotate(-spread+2*spread*k/steps)*SHIELD_RADIUS for k in range(steps+1)]
            level = .35+.65*(f.shield_hp/f.shield_max if f.shield_max else 0)
            glow = tuple(int(c*level*.45) for c in CLASS_COLORS['Tank'])
            edge = (255, 248, 230) if f.shield_flash else tuple(int(c*level) for c in CLASS_COLORS['Tank'])
            canvas.lines(glow, False, arc, 7)
            canvas.lines(edge, False, arc, 3 if f.shield_up else 2)
        if idx == selected:
            # v0.22: the selected fighter gets a violet halo matching its sidebar card.
            canvas.circle(T.ACCENT_SOFT, p, 22, 3)
            canvas.circle(T.ACCENT, p, 20, 1)
        if f.human:
            canvas.circle((255, 221, 114), p, 25, 2)
        if idx == selected or debug:
            # The front semicircle shows the actual mechanical firing envelope.
            arc_points = [p+facing(f).rotate(a)*34 for a in range(-90, 91, 6)]
            canvas.lines((75, 105, 120), False, arc_points, 1)
            line((75, 105, 120), p, arc_points[0])
            line((75, 105, 120), p, arc_points[-1])
            # Fainter, wider lines mark the edges of the view cone (what the fighter can notice).
            for edge in (-VIEW_HALF_ANGLE, VIEW_HALF_ANGLE):
                line((52, 72, 86), p+facing(f).rotate(edge)*20, p+facing(f).rotate(edge)*58, 1)
        # v0.25: a body seen from above (fighter_art.py). Legs show the physics; the visor,
        # arms and weapon follow the aim. Purely drawing: the simulation is untouched.
        pose, face, legs = poses.pose(world, f)
        action = ('heal' if f.beam_target is not None else 'shield' if f.shield_raise > .3
                  else 'fire' if settings.shooting and f.muzzle > 0 else None)
        react = poses.reactions(world, f, face)     # v0.27: flinch, reload, empty medkit
        art.draw(canvas.surface, canvas.at(p), face, canvas.scale, f.fighter_class, kits[f.team], pose, legs,
                 action, flash=f.flash > 0, class_color=CLASS_COLORS[f.fighter_class],
                 recoil=min(1, f.muzzle/.07) if settings.shooting else 0, react=react)
        if settings.shooting:
            line((46, 59, 76), p+(-12, 18), p+(12, 18), 3)
            ratio = 1-f.reload/f.reload_duration if f.reload else f.ammo/f.magazine
            line((255, 205, 113) if f.reload else color,
                 p+(-12, 18), p+(-12+24*ratio, 18), 3)
        line((60, 35, 42), p+(-13, -17), p+(13, -17), 3)
        line((100, 226, 154) if f.health > f.max_health*.35 else (255, 100, 100),
             p+(-13, -17), p+(-13+26*f.health/f.max_health, -17), 3)
    canvas.set_clip(None)
    canvas, OFFSET = ui_canvas, pg.Vector2()
    arena = arena_rect
    canvas.set_clip(arena)
    for f in world.fighters:
        if not f.alive:
            continue
        p = to_screen(f.pos)
        # Screen-sized labels remain readable in the zoomed-out Expanse.
        lx = max(arena.left+2, min(p.x-13, arena.right-57))
        text(f.short_name, (lx, max(arena.top+2, p.y-32)), 12, TEAMS[f.team])
        # Class badge beside the name: a cross for Healers, a square for Tanks, none for Assault.
        if f.fighter_class != 'Assault':
            bx, by = lx+33, max(arena.top+2, p.y-32)+7
            badge = CLASS_COLORS[f.fighter_class]
            if f.fighter_class == 'Healer':
                canvas.rect(badge, (bx-4, by-1, 9, 3))
                canvas.rect(badge, (bx-1, by-4, 3, 9))
            else:
                canvas.rect(badge, (bx-4, by-4, 9, 9), 2)
        if f.human:
            text('YOU', (lx, max(arena.top+2, p.y-46)), 12, (255, 221, 114))
        ammo = f'R {f.reload:.1f}s' if f.reload else f'{f.ammo}/{f.magazine}'
        text(ammo, (lx, min(arena.bottom-15, p.y+21)), 12,
             (255, 205, 113) if f.reload else INK)
    canvas.set_clip(None)
    canvas.rect(T.BORDER_HI, arena, 1, border_radius=12)
    player = controlled()
    help_line = ('PLAY: mouse aim / LMB fire / RMB push off / arrows thrust / Q reload / P release'
                 +(' / hold E heal' if player and player.fighter_class == 'Healer' else '')
                 +(' / hold E shield' if player and player.fighter_class == 'Tank' else '')
                 if player else 'Click a fighter, P to play / S stats / T trails / D arcs / R rematch / H summary / F3 perf')
    text(help_line, (arena.x+2, arena.bottom+10), 13, T.AMBER if player else MUTED)
    if player and not show_stats:
        pointer = to_screen(player.aim_point)
        if arena.collidepoint(pointer):
            canvas.circle((255, 221, 114), pointer, 7, 1)
            line((255, 221, 114), pointer+(-11, 0), pointer+(11, 0))
            line((255, 221, 114), pointer+(0, -11), pointer+(0, 11))
    draw_sidebar()
    if world.round_over and not summary_hidden and not show_stats:
        draw_summary()
    if show_stats:
        draw_stats()
    draw_popover()
    draw_tooltip()


def draw_stats():
    """Fighter table for the current match (S). v0.24: team stripes, health and hit bars, rating
    bars; rows keep their places (y = 269 + 30 per fighter) so clicking a row still selects it."""
    canvas.panel((45, 140, 1030, 615), radius=12, border=T.BORDER_HI)
    text('FIGHTERS  /  '+(world.result if world.round_over else 'LIVE MATCH'), (65, 158), 22, INK, 'head')
    text('Ratings are 1-99 potentials, not hit percentages. Click a row to select. S closes this panel.', (65, 192), 13, MUTED, 'head')
    columns = [('Fighter', 65, 'left'), ('Health', 300, 'left'), ('K', 420, 'right'), ('Dmg', 476, 'right'),
               ('Hit%', 552, 'right'), ('Aim', 616, 'right'), ('Grip', 676, 'right'), ('Jump', 736, 'right'),
               ('Move', 796, 'right'), ('Reload', 876, 'right'), ('State', 966, 'left')]
    for label, x, align in columns:
        text(label, (x, 237), 13, MUTED, 'head', 'topright' if align == 'right' else 'topleft')
    canvas.line(T.BORDER, (60, 258), (1060, 258))
    for i, f in enumerate(world.fighters):
        y = 269+i*30
        row = pg.Rect(56, y-4, 1008, 27)
        color = TEAMS[f.team]
        ink = INK if f.alive else T.FAINT
        if i == selected: canvas.rect(T.mix(T.SURFACE, T.ACCENT, .18), row, border_radius=5)
        elif canvas.hover(row): canvas.rect(T.HOVER, row, border_radius=5)
        elif i % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), row, border_radius=5)
        canvas.rect(color if f.alive else T.dim(color, .4), (row.x, row.y+4, 3, row.h-8), border_radius=1)
        cls = f.fighter_class
        canvas.text(CLASS_SHORT[cls], (75, y+9), 12, CLASS_COLORS[cls] if f.alive else T.FAINT, 'head', 'center')
        text(f.name[:20], (90, y), 14, color if f.alive else T.FAINT, 'head')
        canvas.bar((300, y+6, 70, 7), f.health/max(1, f.max_health), T.GOOD if f.health > .35*f.max_health else T.DANGER, T.RAISED)
        text(f'{f.health:.0f}', (378, y), 13, ink)
        text(str(f.kills), (420, y), 14, ink, 'mono', 'topright')
        text(f'{f.damage:.0f}', (476, y), 14, ink, 'mono', 'topright')
        rate = 100*f.hits/f.shots if f.shots else None
        if rate: canvas.rect(T.mix(T.SURFACE, T.ACCENT, .2), (504, y-1, 52*rate/100, 19), border_radius=4)
        text(f'{rate:.0f}' if rate is not None else '-', (552, y), 14, ink, 'mono', 'topright')
        for key, x in (('aim', 616), ('grip', 676), ('launch', 736), ('mobility', 796)):
            value = f.ratings[key]
            canvas.rect(T.mix(T.SURFACE, T.ACCENT, .2 if value >= 70 else .09), (x-40, y-1, 44*value/99, 19), border_radius=4)
            text(f'{value:.0f}', (x, y), 14, ink if value >= 70 else (MUTED if f.alive else T.FAINT), 'mono', 'topright')
        text(f'{f.reload_duration:.2f}s', (876, y), 13, MUTED if f.alive else T.FAINT, 'mono', 'topright')
        canvas.chip((966, y-1, 78, 20), 'ALIVE' if f.alive else 'DOWN', T.GOOD if f.alive else T.FAINT, size=11)
    canvas.line(T.BORDER, (60, 578), (1060, 578))
    text('HP: resilience + stamina + strength. Aim: dexterity + perception + focus + composure.', (65, 596), 13, MUTED, 'head')
    text('Grip: strength + coordination + balance + composure. Jump: coordination + agility + balance + focus.', (65, 620), 13, MUTED, 'head')
    text('Aggression changes launch timing and traffic preference; judgment reduces route-choice noise.', (65, 644), 13, MUTED, 'head')
    text('No respawns. 120-second limit draws. R rematch / N new seed; saved lineups persist.', (65, 692), 13, T.ACCENT, 'head')


layout(T.LOGICAL[0])  # match-screen rects exist before the first frame is drawn
running = True
frames = 0
while running:
    elapsed = min(clock.tick(60)/1000, .1) if not args.smoke else 1/60
    steps_this_frame = 0
    for event in pg.event.get():
        if menu.page and event.type not in (pg.QUIT, pg.WINDOWFOCUSLOST, pg.WINDOWFOCUSGAINED):
            mouse = mouse_canvas(event.pos) if hasattr(event, 'pos') else (mouse_canvas(pg.mouse.get_pos()) if event.type == pg.MOUSEWHEEL else None)
            action = menu.handle(event, mouse)
            if action:
                name, value = action
                if name == 'quit': running = False
                elif name == 'map':
                    if value != world.map_index: restart(map_index=value)
                elif name == 'stats':
                    if telemetry.world is world: telemetry.save_history()
                    menu.stats_team = None
                    menu.page = 'stats'
                    menu.refresh()
                elif name == 'teams':
                    if telemetry.world is world: telemetry.save_history()
                    menu.builder.refresh_history()
                    menu.page = 'teams'
                    pg.key.start_text_input()
                elif name == 'teams_back':
                    menu.page = 'home'
                    pg.key.stop_text_input()
                elif name == 'tournament': menu.page = 'tournament'
                elif name == 'tournament_back': menu.page = 'home'
                elif name == 'tournament_start': menu.tournament.start(world.seed)
                elif name == 'tournament_watch':
                    fx = menu.tournament.t.fixtures[value]
                    restart(map_index=fx['arena'], seed=fx['seed'], tournament_index=value,
                            teams=[menu.tournament.t.team(fx['left']), menu.tournament.t.team(fx['right'])])
                    menu.page = None
                    paused = False
                    fire_held = False
                elif name == 'orders': menu.page = 'orders'
                elif name == 'orders_back': menu.page = 'home'
                elif name == 'order': world.set_order(*value)
                elif name == 'team_history':
                    if telemetry.world is world: telemetry.save_history()
                    menu.stats_team = value
                    menu.page = 'stats'
                    menu.refresh()
                elif name == 'lineups':
                    restart(teams=value)
                    menu.page = 'home'
                    pg.key.stop_text_input()
                elif name in ('play', 'new'):
                    if name == 'new': restart(True)
                    menu.page = None
                    paused = False
                    fire_held = False
                    pg.key.stop_text_input()
            continue
        if event.type == pg.QUIT:
            running = False
        elif event.type == pg.WINDOWFOCUSLOST:
            focused = False
            fire_held = False
            if controlled():
                paused = True
                controlled().launch_requested = controlled().reload_requested = False
        elif event.type == pg.WINDOWFOCUSGAINED:
            focused = True
        elif event.type == pg.KEYDOWN:
            if event.key == pg.K_F3:
                perf.visible = not perf.visible
            elif event.key == pg.K_ESCAPE and popover:
                popover = None
            elif event.key == pg.K_h:
                summary_hidden = not summary_hidden
            elif event.key == pg.K_ESCAPE:
                menu.page = 'home'
                fire_held = False
                dragging = None
            elif event.key == pg.K_g:
                menu.page = 'orders'
                fire_held = False
                dragging = None
            elif event.key == pg.K_SPACE:
                paused = not paused
                fire_held = False
            elif event.key == pg.K_p: toggle_control()
            elif event.key == pg.K_q and controlled() and not paused and not show_stats:
                controlled().reload_requested = True
            elif event.key == pg.K_TAB: speed_index = (speed_index+1) % len(speeds)
            elif event.key in (pg.K_MINUS, pg.K_KP_MINUS): speed_index = max(0, speed_index-1)
            elif event.key in (pg.K_EQUALS, pg.K_PLUS, pg.K_KP_PLUS): speed_index = min(len(speeds)-1, speed_index+1)
            elif event.key == pg.K_r: restart()
            elif event.key == pg.K_n: restart(True)
            elif event.key == pg.K_t: trails = not trails
            elif event.key == pg.K_d: debug = not debug
            elif event.key == pg.K_s:
                show_stats = not show_stats
                fire_held = False
            elif event.key == pg.K_m: restart(map_index=(world.map_index+1) % len(MAPS))
            elif pg.K_0 <= event.key <= pg.K_9:
                restart(map_index=(event.key-pg.K_1) % 10)
            elif event.key == pg.K_f:
                toggle_rifles()
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 3:
            mouse = mouse_canvas(event.pos)
            if controlled() and focused and not paused and not show_stats and L['arena'].collidepoint(mouse):
                controlled().aim_point = to_world(mouse)
                controlled().launch_requested = True
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            mouse = mouse_canvas(event.pos)
            fire_held = False
            if popover:
                # A picker is open: a click either chooses an option or just closes it.
                choice = next((action for rect, _, _, action in popover_items() if rect.collidepoint(mouse)), None)
                popover = None
                if choice and choice[0] == 'map':
                    if choice[1] != world.map_index: restart(map_index=choice[1])
                elif choice:
                    world.set_order(*choice[1:])
                continue
            if L['close'].collidepoint(mouse):
                running = False
                break
            if L['menu'].collidepoint(mouse) or L['orders'].collidepoint(mouse) or any(
                    L[('tag', t)].collidepoint(mouse) for t in range(2)):
                menu.page = 'home' if L['menu'].collidepoint(mouse) else 'orders'
                dragging = None
                continue
            if L['rifles'].collidepoint(mouse):
                toggle_rifles()
                continue
            if L['slow'].collidepoint(mouse) or L['fast'].collidepoint(mouse):
                speed_index = max(0, min(len(speeds)-1, speed_index+(-1 if L['slow'].collidepoint(mouse) else 1)))
                continue
            if L['map'].collidepoint(mouse):
                popover = ('map',)
                continue
            tactic = next(((team, field) for team in range(2) for field, *_ in TACTIC_FIELDS
                           if L[('tactic', team, field)].collidepoint(mouse)), None)
            if tactic:
                popover = ('tactic', *tactic)
                tactics_used = True
                continue
            if L['dials'].collidepoint(mouse):
                dials_open = not dials_open
                continue
            if dials_open and L['dials_panel'].collidepoint(mouse):
                for i in range(len(sliders)):
                    if L[('slider', i)].inflate(16, 24).collidepoint(mouse): dragging = i
                continue
            if L['play'].collidepoint(mouse):
                toggle_control()
                continue
            if world.round_over and not summary_hidden and not show_stats and L['summary'].collidepoint(mouse):
                button = next((name for name, rect in L['summary_buttons'].items() if rect.collidepoint(mouse)), None)
                if tournament_match is not None and button in ('rematch', 'new'):
                    menu.page = 'tournament' if button == 'rematch' else 'home'
                elif button == 'rematch': restart()
                elif button == 'new': restart(True)
                elif button == 'stats': show_stats = True
                elif button == 'hide': summary_hidden = True
                continue
            card = next((idx for idx, rect in L['cards'].items() if rect.collidepoint(mouse)), None)
            if card is not None:
                selected = card
            elif show_stats and 45 <= mouse.x <= 1075 and 269 <= mouse.y < 569:
                selected = int((mouse.y-269)//30)
            elif L['arena'].collidepoint(mouse) and not show_stats:
                if controlled():
                    fire_held = focused and not paused
                else:
                    selected = min(range(10), key=lambda i: (to_screen(world.fighters[i].pos)-mouse).length_squared())
        elif event.type == pg.MOUSEBUTTONUP:
            dragging = None
            if event.button == 1:
                fire_held = False
    if not running:
        break
    player = controlled()
    if player:
        mouse = mouse_canvas(pg.mouse.get_pos())
        active = focused and not paused and not menu.page and not show_stats and not world.round_over
        keys = pg.key.get_pressed()
        player.move_input.update(int(keys[pg.K_RIGHT])-int(keys[pg.K_LEFT]),
                                 int(keys[pg.K_DOWN])-int(keys[pg.K_UP]))
        if not active:
            player.move_input.update(0, 0)
            player.launch_requested = player.reload_requested = False
        if active and L['arena'].collidepoint(mouse):
            player.aim_point = to_world(mouse)
        player.trigger = active and fire_held and L['arena'].collidepoint(mouse)
        if player.fighter_class == 'Healer':
            # Hold E: beam the injured teammate in range nearest the mouse pointer.
            injured = [p for p in world.fighters if p.alive and p is not player and p.team == player.team
                       and p.health < p.max_health and (p.pos-player.pos).length() <= HEAL_RANGE]
            player.heal_target = (min(injured, key=lambda p: (p.pos-player.aim_point).length_squared(), default=None)
                                  if active and keys[pg.K_e] else None)
        if player.fighter_class == 'Tank':
            # Hold E: raise the shield toward the mouse pointer (no firing while it is up).
            player.shield_wanted = active and keys[pg.K_e]
    if dragging is not None and dials_open:
        mx = mouse_canvas(pg.mouse.get_pos()).x
        _, attr, low, high, _ = sliders[dragging]
        bar = L[('slider', dragging)]
        setattr(settings, attr, low+max(0, min(1, (mx-bar.x)/bar.w))*(high-low))
    if not paused and not menu.page:
        if telemetry.world is not world:
            telemetry.start(world)
        accumulator += elapsed*speeds[speed_index]
        perf.start('sim')
        while accumulator >= STEP:
            world.step()
            telemetry.record(world, speeds[speed_index])
            consume_events()
            accumulator -= STEP
            steps_this_frame += 1
        perf.stop('sim')
        effect_dt = elapsed*speeds[speed_index]
        for shard in shards:
            shard[0] += shard[1]*effect_dt
            shard[2] -= effect_dt
            shard[4] += 65*effect_dt
        shards[:] = [s for s in shards if s[2] > 0][-100:]
        for p in particles:
            p[0] += p[1]*effect_dt
            p[2] -= effect_dt
        particles[:] = [p for p in particles if p[2] > 0][-600:]
        for r in rings: r[1] += effect_dt
        rings[:] = [r for r in rings if r[1] < r[2]][-100:]
    if tournament_match is not None and world.round_over and menu.tournament.t is not None:
        if menu.tournament.recorded(tournament_match, world): telemetry.save_history()
    if menu.page == 'tournament':
        menu.tournament.tick(settings)
    T.set_match_colors(world.team_presets)
    perf.start('draw')
    canvas = Painter.for_window(screen, grow=not menu.page)
    canvas.mouse = canvas.to_logical(pg.mouse.get_pos()) if focused and not args.smoke else None
    canvas.pressed = bool(pg.mouse.get_pressed()[0])
    screen.fill(BG)  # letterbox margins when the window shape differs from 16:9.6
    if menu.page:
        menu.draw(canvas, fonts, world)
    else:
        draw()
    perf.stop('draw')
    perf.frame(steps_this_frame)
    perf.draw(screen, perf_font, canvas.scale, canvas.at((1384 if menu.page else L['arena'].right, 0)).x, top=bool(menu.page))
    pg.display.flip()
    frames += 1
    if args.smoke and frames >= max(1, int(args.smoke_seconds*60)):
        pg.image.save(screen, str(Path(__file__).with_name('menu_preview.png' if menu.page else ('stats_preview.png' if show_stats else 'movement_preview.png'))))
        running = False
telemetry.close()
pg.quit()
