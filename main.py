"""Movement lab. Use --smoke to render a preview without opening a window."""
import argparse
import os
import random
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--smoke', action='store_true')
parser.add_argument('--stats', action='store_true', help='Open the character stats panel')
parser.add_argument('--smoke-seconds', type=float, default=6)
parser.add_argument('--map', type=int, choices=(1, 2, 3, 4, 5), default=1)
args = parser.parse_args()
if args.smoke:
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
    os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame as pg
from simulation import World, Settings, WIDTH, HEIGHT, STEP
from arena_maps import MAPS
from rifle import facing
from version import VERSION

pg.init()
SIZE = (1440, 860)
screen = pg.display.set_mode(SIZE, pg.RESIZABLE)
pg.display.set_caption(f'Gravity Arena v{VERSION} | Rifle Lab')
canvas = pg.Surface(SIZE)
clock = pg.time.Clock()
fonts = {s: pg.font.SysFont('consolas', s) for s in (12, 14, 16, 20, 28)}
BG = (10, 15, 25)
INK = (220, 231, 241)
MUTED = (121, 143, 166)
TEAMS = ((70, 223, 222), (255, 140, 99))
OFFSET = pg.Vector2(28, 110)
CLOSE_BUTTON = pg.Rect(1364, 30, 40, 29)
PLAY_BUTTON = pg.Rect(1128, 785, 270, 20)
SLOW_BUTTON = pg.Rect(1280, 101, 40, 24)
FAST_BUTTON = pg.Rect(1330, 101, 40, 24)
settings = Settings()
world = World(settings=settings, map_index=args.map-1)
arena_surface = pg.Surface((world.width, world.height))
visual_rng = random.Random(8)
particles = []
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


def controlled():
    return next((f for f in world.fighters if f.human and f.alive), None)


def toggle_control():
    global fire_held, speed_index
    current = controlled()
    world.take_control(None if current is world.fighters[selected] else selected)
    fire_held = False
    speed_index = min(speed_index, speeds.index(1))


def mouse_canvas(pos):
    return pg.Vector2(pos[0]*SIZE[0]/screen.get_width(), pos[1]*SIZE[1]/screen.get_height())


def to_world(point):
    return pg.Vector2((point[0]-28)*world.width/WIDTH, (point[1]-110)*world.height/HEIGHT)


def to_screen(point):
    return pg.Vector2(28+point[0]*WIDTH/world.width, 110+point[1]*HEIGHT/world.height)


def text(value, pos, size=16, color=INK):
    canvas.blit(fonts[size].render(str(value), True, color), pos)


def line(color, start, end, width=1):
    pg.draw.line(canvas, color, start, end, width)


def consume_events():
    for kind, pos, strength in world.events:
        color = {'launch': (104, 168, 227), 'catch': (98, 240, 182),
                 'slip': (255, 193, 103), 'collision': (255, 235, 196),
                 'hit': (255, 90, 105), 'spark': (244, 207, 134),
                 'death': (255, 75, 94)}[kind]
        rings.append([pg.Vector2(pos), 0, .4, color, strength])
        for _ in range(int(7*strength)):
            vel = pg.Vector2(1, 0).rotate(visual_rng.uniform(0, 360))*visual_rng.uniform(25, 130)
            particles.append([pg.Vector2(pos), vel, .35, color])


def restart(new_seed=False, map_index=None):
    global world, accumulator, fire_held, arena_surface
    world = World(world.seed+1 if new_seed else world.seed, settings,
                  world.map_index if map_index is None else map_index)
    accumulator = 0
    arena_surface = pg.Surface((world.width, world.height))
    fire_held = False
    particles.clear()
    rings.clear()


sliders = [('Launch power', 'power', 140, 480, 'Speed of each surface push-off'),
           ('Surface grip', 'grip', .05, 1, 'Catch odds and sliding friction'),
           ('Elasticity', 'bounce', .1, .95, 'Energy retained in collisions'),
           ('Center traffic', 'traffic', 0, 1, 'Preference for shared crossing lanes')]


def draw():
    global canvas, OFFSET
    canvas.fill(BG)
    text('GRAVITY / RIFLE LAB', (28, 23), 28)
    text('180-DEGREE FRONT AIM / S: CHARACTER STATS / M: NEXT MAP', (30, 60), 14, MUTED)
    for i, (name, _) in enumerate(MAPS):
        rect = pg.Rect(28+i*212, 82, 202, 23)
        pg.draw.rect(canvas, (40, 72, 86) if i == world.map_index else (24, 35, 50), rect, border_radius=4)
        text(f'{i+1}  {name}', (rect.x+10, rect.y+4), 14, INK if i == world.map_index else MUTED)
    text(f'CYAN  {sum(f.alive and f.team == 0 for f in world.fighters)}', (790, 36), 20, TEAMS[0])
    text(f'CORAL  {sum(f.alive and f.team == 1 for f in world.fighters)}', (940, 36), 20, TEAMS[1])
    ui_canvas, ui_offset = canvas, OFFSET
    canvas, OFFSET = arena_surface, pg.Vector2()
    canvas.fill(BG)
    arena = pg.Rect(0, 0, world.width, world.height)
    pg.draw.rect(canvas, (15, 24, 37), arena, border_radius=12)
    canvas.set_clip(arena)
    for x in range(0, world.width, 40):
        for y in range(0, world.height, 40):
            pg.draw.circle(canvas, (31, 45, 61), OFFSET+(x, y), 1)
    for side, color in ((0, TEAMS[0]), (world.width-4, TEAMS[1])):
        pg.draw.rect(canvas, color, (OFFSET.x+side, OFFSET.y+18, 4, world.height-36))
    for center, radius in world.islands:
        p = OFFSET+center
        pg.draw.circle(canvas, (7, 12, 21), p+(5, 7), radius+4)
        pg.draw.circle(canvas, (32, 46, 62), p, radius)
        pg.draw.circle(canvas, (77, 100, 120), p, radius, 2)
        pg.draw.circle(canvas, (46, 65, 83), p, radius-9, 1)
        line((65, 84, 103), p+(-9, 0), p+(9, 0))
        line((65, 84, 103), p+(0, -9), p+(0, 9))
    for p, age, lifetime, color, strength in rings:
        fade = 1-age/lifetime
        pg.draw.circle(canvas, tuple(int(c*fade) for c in color), OFFSET+p,
                       max(1, int(8+age*65*strength)), 1)
    for p, v, life, color in particles:
        line(color, OFFSET+p, OFFSET+p-v*.025, 2)
    for bullet in world.bullets:
        p = OFFSET+bullet.pos
        tail = p-bullet.vel.normalize()*22
        line(TEAMS[bullet.owner.team], tail, p, 2)
        line((255, 249, 213), p-bullet.vel.normalize()*7, p, 2)
    for idx, f in enumerate(world.fighters):
        color = TEAMS[f.team]
        p = OFFSET+f.pos
        if not f.alive:
            if f.death_age < 3:
                fade = max(0, 1-f.death_age/3)
                dead_color = tuple(int(c*.45*fade) for c in color)
                pg.draw.circle(canvas, dead_color, p, 10, 2)
                axis = pg.Vector2(12, 0).rotate(f.angle)
                line(dead_color, p-axis, p+axis, 2)
                line(dead_color, p-axis.rotate(90), p+axis.rotate(90), 2)
            continue
        if trails and len(f.trail) > 1:
            for j in range(1, len(f.trail)):
                dim = .12+.40*j/len(f.trail)
                line(tuple(int(c*dim) for c in color), OFFSET+f.trail[j-1], OFFSET+f.trail[j], 2)
        if debug or idx == selected:
            if f.state == 'drifting':
                line((60, 88, 109), p, OFFSET+f.goal)
                pg.draw.circle(canvas, (93, 125, 147), OFFSET+f.goal, 5, 1)
                line(color, p, p+f.vel*.16)
        if idx == selected:
            pg.draw.circle(canvas, (227, 239, 248), p, 20, 1)
        if f.human:
            pg.draw.circle(canvas, (255, 221, 114), p, 25, 2)
        if idx == selected or debug:
            # The front semicircle shows the actual mechanical firing envelope.
            arc_points = [p+facing(f).rotate(a)*34 for a in range(-90, 91, 6)]
            pg.draw.lines(canvas, (75, 105, 120), False, arc_points, 1)
            line((75, 105, 120), p, arc_points[0])
            line((75, 105, 120), p, arc_points[-1])
        if f.state != 'drifting':
            line((109, 244, 181), p-f.normal*10, p-f.normal*17, 4)
        orientation = pg.Vector2(1, 0).rotate(f.angle)
        side = orientation.rotate(90)
        line(color, p-side*8-orientation*5, p-side*13+orientation*4, 4)
        line(color, p+side*8-orientation*5, p+side*13+orientation*4, 4)
        pg.draw.circle(canvas, (235, 245, 250) if f.flash else color, p, 11)
        pg.draw.circle(canvas, (18, 29, 44), p+orientation*5, 6)
        line((202, 243, 255), p+orientation*7-side*3, p+orientation*7+side*3, 2)
        if settings.shooting:
            muzzle = p+f.aim*23
            line((105, 120, 139), p+f.aim*7, muzzle, 5)
            line((216, 226, 233), p+f.aim*15, muzzle, 2)
            if f.muzzle > 0:
                side_aim = f.aim.rotate(90)
                pg.draw.polygon(canvas, (255, 231, 145),
                                [muzzle-side_aim*4, muzzle+f.aim*13, muzzle+side_aim*4])
            line((46, 59, 76), p+(-12, 18), p+(12, 18), 3)
            ratio = 1-f.reload/f.reload_duration if f.reload else f.ammo/30
            line((255, 205, 113) if f.reload else color,
                 p+(-12, 18), p+(-12+24*ratio, 18), 3)
        line((60, 35, 42), p+(-13, -17), p+(13, -17), 3)
        line((100, 226, 154) if f.health > f.max_health*.35 else (255, 100, 100),
             p+(-13, -17), p+(-13+26*f.health/f.max_health, -17), 3)
    canvas.set_clip(None)
    canvas, OFFSET = ui_canvas, ui_offset
    arena = pg.Rect(*OFFSET, WIDTH, HEIGHT)
    canvas.blit(pg.transform.smoothscale(arena_surface, (WIDTH, HEIGHT)), OFFSET)
    canvas.set_clip(arena)
    for f in world.fighters:
        if not f.alive:
            continue
        p = to_screen(f.pos)
        # Screen-sized labels remain readable in the zoomed-out Expanse.
        lx = max(arena.left+2, min(p.x-13, arena.right-57))
        text(f.short_name, (lx, max(arena.top+2, p.y-32)), 12, TEAMS[f.team])
        if f.human:
            text('YOU', (lx, max(arena.top+2, p.y-46)), 12, (255, 221, 114))
        ammo = f'R {f.reload:.1f}s' if f.reload else f'{f.ammo}/30'
        text(ammo, (lx, min(arena.bottom-15, p.y+21)), 12,
             (255, 205, 113) if f.reload else INK)
    canvas.set_clip(None)
    pg.draw.rect(canvas, (67, 88, 109), arena, 1, border_radius=12)
    player = controlled()
    help_line = ('PLAY: mouse aim / LMB fire / RMB push off / arrows thrust / Q reload / P release'
                 if player else 'Click fighter or row, then P to PLAY / S stats / T trails / D arcs / R rematch')
    text(help_line, (30, 826), 14, (255, 221, 114) if player else MUTED)
    if player and not show_stats:
        pointer = to_screen(player.aim_point)
        if arena.collidepoint(pointer):
            pg.draw.circle(canvas, (255, 221, 114), pointer, 7, 1)
            line((255, 221, 114), pointer+(-11, 0), pointer+(11, 0))
            line((255, 221, 114), pointer+(0, -11), pointer+(0, 11))
    pg.draw.rect(canvas, (19, 28, 42), (1110, 20, 310, 820), border_radius=14)
    x = 1130
    text('ARENA DESK', (x, 39), 20)
    pg.draw.rect(canvas, (106, 43, 53), CLOSE_BUTTON, border_radius=5)
    text('X', (CLOSE_BUTTON.x+14, CLOSE_BUTTON.y+5), 20, (255, 222, 224))
    status = 'FINISHED' if world.round_over else ('PAUSED' if paused else 'LIVE')
    text(f'{status}  {speeds[speed_index]:g}x  {world.time:05.1f}s', (x, 73), 16, TEAMS[0])
    text('SPACE pause', (x, 107), 14, MUTED)
    for rect, label in ((SLOW_BUTTON, '-'), (FAST_BUTTON, '+')):
        pg.draw.rect(canvas, (42, 64, 83), rect, border_radius=4)
        text(label, (rect.x+15, rect.y+3), 16)
    text('R replay      N new seed', (x, 130), 14, MUTED)
    text(f'F rifles: {"ON" if settings.shooting else "OFF"}', (x, 151), 14, TEAMS[0])
    for i, (label, attr, low, high, desc) in enumerate(sliders):
        y = 180+i*49
        value = getattr(settings, attr)
        text(label, (x, y), 14)
        text(f'{value:.0f}' if attr == 'power' else f'{value:.0%}', (1351, y), 14, TEAMS[0])
        line((52, 72, 94), (x, y+27), (1394, y+27), 5)
        end = x+(value-low)/(high-low)*264
        line(TEAMS[0], (x, y+27), (end, y+27), 4)
        pg.draw.circle(canvas, INK, (end, y+27), 6)
    text('LIVE SQUADS / click a row', (x, 382), 14, INK)
    for label, tx in [('ID', x), ('HP', 1192), ('Shots', 1271), ('Hit%', 1341)]:
        text(label, (tx, 409), 12, MUTED)
    for i, player in enumerate(world.fighters):
        y = 432+i*23
        if i == selected:
            pg.draw.rect(canvas, (37, 54, 72), (1123, y-3, 281, 23), border_radius=3)
        color = TEAMS[player.team] if player.alive else MUTED
        name = ('C ' if player.team == 0 else 'R ')+player.short_name[:3]
        hp = f'{player.health:.0f}/{player.max_health:.0f}'
        rate = f'{100*player.hits/player.shots:.0f}%' if player.shots else '--'
        for value, tx in [(name, x), (hp, 1192), (player.shots, 1271), (rate, 1341)]:
            text(value, (tx, y), 12, color)
    f = world.fighters[selected]
    line((47, 63, 82), (x, 675), (1394, 675))
    text(f.name[:27], (x, 690), 16, TEAMS[f.team])
    text(f'{f.health:.0f}/{f.max_health:.0f} HP / {f.state.upper()}', (x, 716), 14)
    weapon = f'RELOADING {f.reload:.1f}s' if f.reload else f'Rifle {f.ammo}/30'
    if not f.alive: weapon = 'OUT'
    text(f'{weapon}  Aim {f.ratings["aim"]:.0f}/99', (x, 741), 14, TEAMS[0])
    text(f'Kills {f.kills} / Damage {f.damage:.0f}', (x, 766), 14)
    pg.draw.rect(canvas, (68, 62, 37), PLAY_BUTTON, border_radius=3)
    play_label = 'P / Release to AI' if f.human and f.alive else ('P / Play selected fighter' if f.alive else 'Select a living fighter to play')
    text(play_label, (1134, 789), 12, (255, 221, 114))
    text(f'v{VERSION} / Seed {world.seed} / 120 Hz', (x, 817), 12, MUTED)
    if world.round_over:
        pg.draw.rect(canvas, (10, 16, 26), (240, 340, 650, 120), border_radius=12)
        text(world.result, (265, 360), 20, INK)
        text(f'Round lasted {world.time:.1f}s / S: inspect results', (265, 398), 16, MUTED)
        text('R rematch same characters / N draft new characters', (265, 425), 16, TEAMS[0])
    if show_stats:
        draw_stats()


def draw_stats():
    pg.draw.rect(canvas, (12, 21, 33), (45, 140, 1030, 615), border_radius=12)
    pg.draw.rect(canvas, (77, 103, 128), (45, 140, 1030, 615), 1, border_radius=12)
    text('CHARACTERS / '+(world.result if world.round_over else 'LIVE ROUND STATS'), (65, 162), 20)
    text('Ratings are 1-99 potentials, not hit percentages. S closes this panel.', (65, 195), 14, MUTED)
    columns = [('Name', 65), ('HP', 300), ('K', 399), ('Dmg', 437), ('Hit%', 507),
               ('Aim', 582), ('Grip', 647), ('Jump', 714), ('Move', 784), ('Reload', 862), ('State', 952)]
    for label, x in columns: text(label, (x, 237), 14, MUTED)
    for i, f in enumerate(world.fighters):
        y = 269+i*30
        color = TEAMS[f.team] if f.alive else MUTED
        values = [('C ' if f.team == 0 else 'R ')+f.name[:23], f'{f.health:.0f}/{f.max_health:.0f}', f.kills, f'{f.damage:.0f}',
                  f'{100*f.hits/f.shots:.0f}' if f.shots else '-',
                  f'{f.ratings["aim"]:.0f}', f'{f.ratings["grip"]:.0f}',
                  f'{f.ratings["launch"]:.0f}', f'{f.ratings["mobility"]:.0f}',
                  f'{f.reload_duration:.2f}s', 'ALIVE' if f.alive else 'DEAD']
        for value, (_, x) in zip(values, columns): text(value, (x, y), 14, color)
    text('HP: resilience + stamina + strength. Aim: dexterity + perception + focus + composure.', (65, 596), 14, MUTED)
    text('Grip: strength + coordination + balance + composure. Jump: coordination + agility + balance + focus.', (65, 623), 14, MUTED)
    text('Aggression changes launch timing and traffic preference; judgment reduces route-choice noise.', (65, 650), 14, MUTED)
    text('No respawns during a round. 120-second limit draws. R rematch / N new seeded roster.', (65, 692), 14, TEAMS[0])


running = True
frames = 0
while running:
    elapsed = min(clock.tick(60)/1000, .1) if not args.smoke else 1/60
    for event in pg.event.get():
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
            if event.key == pg.K_ESCAPE: running = False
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
            elif event.key in (pg.K_1, pg.K_2, pg.K_3, pg.K_4, pg.K_5):
                restart(map_index=event.key-pg.K_1)
            elif event.key == pg.K_f:
                settings.shooting = not settings.shooting
                if not settings.shooting:
                    world.bullets.clear()
                    for fighter in world.fighters:
                        fighter.muzzle = 0
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 3:
            mouse = mouse_canvas(event.pos)
            if controlled() and focused and not paused and not show_stats and pg.Rect(*OFFSET, WIDTH, HEIGHT).collidepoint(mouse):
                controlled().aim_point = to_world(mouse)
                controlled().launch_requested = True
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            mouse = mouse_canvas(event.pos)
            if CLOSE_BUTTON.collidepoint(mouse):
                running = False
                break
            if PLAY_BUTTON.collidepoint(mouse):
                toggle_control()
                continue
            if SLOW_BUTTON.collidepoint(mouse) or FAST_BUTTON.collidepoint(mouse):
                speed_index = max(0, min(len(speeds)-1, speed_index+(-1 if SLOW_BUTTON.collidepoint(mouse) else 1)))
                fire_held = False
                continue
            for i in range(len(sliders)):
                if pg.Rect(1120, 196+i*49, 284, 24).collidepoint(mouse): dragging = i
            if 28 <= mouse.x < 1088 and 82 <= mouse.y < 105:
                restart(map_index=int((mouse.x-28)//212))
            elif 1123 <= mouse.x < 1404 and 429 <= mouse.y < 659:
                selected = int((mouse.y-429)//23)
            elif show_stats and 45 <= mouse.x <= 1075 and 269 <= mouse.y < 569:
                selected = int((mouse.y-269)//30)
            elif 110 <= mouse.y <= 810 and mouse.x < 1100 and not show_stats:
                if controlled():
                    fire_held = focused and not paused and pg.Rect(*OFFSET, WIDTH, HEIGHT).collidepoint(mouse)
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
        active = focused and not paused and not show_stats and not world.round_over
        keys = pg.key.get_pressed()
        player.move_input.update(int(keys[pg.K_RIGHT])-int(keys[pg.K_LEFT]),
                                 int(keys[pg.K_DOWN])-int(keys[pg.K_UP]))
        if not active:
            player.move_input.update(0, 0)
            player.launch_requested = player.reload_requested = False
        if active and pg.Rect(*OFFSET, WIDTH, HEIGHT).collidepoint(mouse):
            player.aim_point = to_world(mouse)
        player.trigger = active and fire_held and pg.Rect(*OFFSET, WIDTH, HEIGHT).collidepoint(mouse)
    if dragging is not None:
        mx = pg.mouse.get_pos()[0]*SIZE[0]/screen.get_width()
        _, attr, low, high, _ = sliders[dragging]
        setattr(settings, attr, low+max(0, min(1, (mx-1130)/264))*(high-low))
    if not paused:
        accumulator += elapsed*speeds[speed_index]
        while accumulator >= STEP:
            world.step()
            consume_events()
            accumulator -= STEP
        effect_dt = elapsed*speeds[speed_index]
        for p in particles:
            p[0] += p[1]*effect_dt
            p[2] -= effect_dt
        particles[:] = [p for p in particles if p[2] > 0][-600:]
        for r in rings: r[1] += effect_dt
        rings[:] = [r for r in rings if r[1] < r[2]][-100:]
    draw()
    screen.blit(pg.transform.smoothscale(canvas, screen.get_size()), (0, 0))
    pg.display.flip()
    frames += 1
    if args.smoke and frames >= max(1, int(args.smoke_seconds*60)):
        pg.image.save(canvas, str(Path(__file__).with_name('stats_preview.png' if show_stats else 'movement_preview.png')))
        running = False
pg.quit()
