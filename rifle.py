"""Rifles: physical projectiles, damage, cover, burst fire, and reloads."""
from dataclasses import dataclass
import math
from pygame import Vector2 as V

BULLET_SPEED = 1050
MAGAZINE = 30
RIFLE_DAMAGE = 12
BURST_INTERVAL = .16
BURST_PAUSE = 1.1


@dataclass
class Bullet:
    pos: V
    vel: V
    owner: object
    life: float = .9


def segment_circle(start, end, center, radius):
    """Earliest intersection fraction, including a segment starting inside."""
    offset, delta = start-center, end-start
    c = offset.length_squared()-radius*radius
    if c <= 0:
        return 0.0
    a = delta.length_squared()
    if a < 1e-12:
        return None
    b = offset.dot(delta)
    disc = b*b-a*c
    if disc < 0:
        return None
    t = (-b-math.sqrt(disc))/a
    return t if 0 <= t <= 1 else None


def clear_line(world, start, end):
    return all(segment_circle(start, end, center, radius+2) is None
               for center, radius in world.islands)


def aim_direction(shooter, target):
    # Solve interception in the shooter's inertial frame; rounds inherit velocity.
    offset = target.pos-shooter.pos
    relative = target.vel-shooter.vel
    a = relative.length_squared()-BULLET_SPEED**2
    b = 2*offset.dot(relative)
    c = offset.length_squared()
    disc = b*b-4*a*c
    times = []
    if abs(a) > 1e-8 and disc >= 0:
        times = [t for t in ((-b-math.sqrt(disc))/(2*a), (-b+math.sqrt(disc))/(2*a)) if t > 0]
    elif abs(b) > 1e-8 and -c/b > 0:
        times = [-c/b]
    lead = min(times) if times else 0
    direction = offset+relative*min(lead, .8)
    return direction.normalize() if direction.length_squared() else V(1, 0)


def facing(f):
    return V(1, 0).rotate(f.angle)


def front_arc(f, direction):
    return facing(f).dot(direction) >= -1e-9


def clamp_aim(f, direction):
    forward = facing(f)
    offset = (forward.angle_to(direction)+180) % 360-180
    return forward.rotate(max(-90, min(90, offset)))


def turn_toward(f, direction, dt):
    error = (facing(f).angle_to(direction)+180) % 360-180
    rate = (80+80*f.precision)*(1.2 if f.state == 'anchored' else 1)
    f.angle = (f.angle+max(-rate*dt, min(rate*dt, error))) % 360
    # Attitude control damps a tumble without altering linear momentum.
    f.spin *= math.exp(-2*dt)


def update_rifles(world, dt):
    for f in world.fighters:
        if not f.alive:
            continue
        f.muzzle = max(0, f.muzzle-dt)
        f.gun_timer = max(0, f.gun_timer-dt)
        enemies = sorted((p for p in world.fighters if p.team != f.team and p.alive),
                         key=lambda p: (p.pos-f.pos).length_squared())
        visible = [p for p in enemies if (p.pos-f.pos).length() < 760
                   and clear_line(world, f.pos, p.pos)] if world.settings.shooting else []
        # Prefer an available forward shot over turning our back on one.
        target = next((p for p in visible if front_arc(f, aim_direction(f, p))),
                      visible[0] if visible else None)
        direction = aim_direction(f, target) if target else (
            f.vel.normalize() if f.vel.length_squared() > 1 else facing(f))
        if f.human:
            delta = f.aim_point-f.pos
            direction = delta.normalize() if delta.length_squared() else facing(f)
        turn_toward(f, direction, dt)
        f.aim = clamp_aim(f, direction)
        if f.human and f.reload_requested and f.ammo < MAGAZINE and f.reload <= 0:
            f.reload = f.reload_duration
            f.burst = 0
        f.reload_requested = False
        if f.reload > 0:
            f.reload = max(0, f.reload-dt)
            if f.reload == 0:
                f.ammo = MAGAZINE
            continue
        if not world.settings.shooting:
            f.burst = 0
            continue
        if f.ammo == 0:
            f.reload = f.reload_duration
            f.burst = 0
            continue
        if f.human and not f.trigger:
            continue
        if not f.human and target is None:
            f.burst = 0
            continue
        if f.gun_timer > 0 or not front_arc(f, direction):
            continue
        # Hold fire if a teammate is in the intended immediate firing lane.
        end = f.pos+direction*((target.pos-f.pos).length() if target else 760)
        if not f.human and any(p is not f and p.alive and p.team == f.team and
               segment_circle(f.pos, end, p.pos, 15) is not None for p in world.fighters):
            continue
        spread = .6+(1-f.accuracy)*5+(1.6 if f.state == 'drifting' else 0)
        direction = clamp_aim(f, direction.rotate(world.combat_rng.uniform(-spread, spread)))
        f.aim = direction
        # Spawn at the body center so muzzle offsets cannot bypass nearby cover.
        world.bullets.append(Bullet(f.pos.copy(), direction*BULLET_SPEED+f.vel, f))
        f.ammo -= 1
        f.shots += 1
        f.muzzle = .07
        f.burst += 1
        f.gun_timer = BURST_INTERVAL if f.burst < 3 else BURST_PAUSE
        if f.burst == 3:
            f.burst = 0
        if f.state == 'drifting':
            f.vel -= direction*6
            f.spin += world.combat_rng.uniform(-8, 8)


def update_bullets(world, dt, previous_positions):
    live = []
    for bullet in world.bullets:
        start = bullet.pos
        end = start+bullet.vel*dt
        hit_t, victim = 2.0, None
        for center, radius in world.islands:
            t = segment_circle(start, end, center, radius)
            if t is not None and t < hit_t:
                hit_t, victim = t, None
        for f in world.fighters:
            if f is bullet.owner or not f.alive:
                continue
            old = previous_positions.get(id(f), f.pos)
            # Relative swept motion catches fast crossings between physics steps.
            t = segment_circle(start-old, end-f.pos, V(), 11)
            if t is not None and t < hit_t:
                hit_t, victim = t, f
        if hit_t <= 1:
            impact = start+(end-start)*hit_t
            if victim is not None and victim.team != bullet.owner.team:
                victim.flash = .14
                victim.hits_taken += 1
                bullet.owner.hits += 1
                world.rifle_hits += 1
                if victim.state == 'drifting':
                    victim.vel += bullet.vel.normalize()*9
                world.emit('hit', impact, .8)
                world.damage_fighter(victim, bullet.owner, RIFLE_DAMAGE)
            else:
                world.emit('spark', impact, .3)
            continue
        bullet.pos = end
        bullet.life -= dt
        if bullet.life > 0 and 0 <= end.x <= world.width and 0 <= end.y <= world.height:
            live.append(bullet)
    world.bullets = live
