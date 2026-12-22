"""Grenades (v0.39, Stage 6b): the Grenadier's launcher.

A grenade flies straight (there is no gravity), bounces off rock and the arena walls, and explodes
when its fuse runs out or when it touches an enemy. The Grenadier sets the fuse to the time the
grenade should take to reach its target, so most grenades burst in the air near it.

The blast hurts everyone within BLAST_RADIUS with a clear line to it: full damage at the centre,
falling to BLAST_EDGE at the edge. Teammates, and the Grenadier itself, take FRIENDLY_SHARE of that
(agreed with the user: friendly fire hurts less than the damage to the other team). A raised enemy
Tank shield between the blast and a fighter takes the hit instead. The blast pushes fighters away;
a light fighter on an anchor is knocked loose, a braced Tank is not. Rock inside the blast is carved.

Nothing here draws a random number: the only randomness is the aim spread when a grenade is fired
(rifle.py, from the combat stream), so lineups without a Grenadier play exactly as before.
"""
from dataclasses import dataclass
from pygame import Vector2 as V
from terrain import first_hit, key
from rifle import clear_line, segment_circle, shield_block
from fighter_classes import (BLAST_RADIUS, BLAST_EDGE, FRIENDLY_SHARE, BLAST_PUSH, BLAST_LOOSEN, CRATER, GRENADE_BOUNCE,
                             SHIELD_LOCKOUT)

GRENADE_RADIUS = 4
CONTACT = 11+GRENADE_RADIUS        # touching a fighter's body


@dataclass
class Grenade:
    pos: V
    vel: V
    owner: object
    fuse: float
    bounces: int = 0
    concussion: bool = False     # v0.70: the Grenadier's power (powers.py)


def falloff(distance):
    """Share of the centre damage at this distance (1 at the centre, BLAST_EDGE at the edge)."""
    return 1-(1-BLAST_EDGE)*min(1, distance/BLAST_RADIUS)


def rock_normal(world, index, point, fallback):
    center, radius = world.islands[index]
    rock = world.damaged_terrain.get(key(center, radius))
    n = rock.resolve(point.copy(), 2) if rock else None
    if n is None:
        n = point-center
        if not n.length_squared(): n = -fallback
    return n.normalize()


def bounce(g, normal):
    inward = g.vel.dot(normal)
    if inward < 0: g.vel -= normal*inward*(1+GRENADE_BOUNCE)
    g.vel *= .9
    g.bounces += 1


def update_grenades(world, dt, previous_positions):
    live = []
    for g in world.grenades:
        g.fuse -= dt
        start, end = g.pos, g.pos+g.vel*dt
        # A touch on an enemy body (or on a raised enemy shield) sets it off at once.
        touched = None
        for f in world.fighters:
            if not f.alive or f.team == g.owner.team: continue
            old = previous_positions.get(id(f), f.pos)
            t = segment_circle(start-old, end-f.pos, V(), CONTACT)
            if t is None and f.shield_up: t = shield_block(f, start-old, end-f.pos)
            if t is not None and (touched is None or t < touched[0]): touched = (t, f)
        terrain_t, index = first_hit(world, start, end, GRENADE_RADIUS)
        if touched and (terrain_t is None or touched[0] <= terrain_t):
            explode(world, g, start+(end-start)*touched[0])
            continue
        if terrain_t is not None:
            point = start+(end-start)*max(0, terrain_t-.05)
            g.pos = point
            bounce(g, rock_normal(world, index, start+(end-start)*terrain_t, g.vel.normalize()))
            world.emit('spark', point, .3)
        else:
            g.pos = end
        for axis, limit in ((0, world.width), (1, world.height)):
            if g.pos[axis] < GRENADE_RADIUS or g.pos[axis] > limit-GRENADE_RADIUS:
                g.pos[axis] = min(limit-GRENADE_RADIUS, max(GRENADE_RADIUS, g.pos[axis]))
                n = V(); n[axis] = 1 if g.pos[axis] < limit/2 else -1
                bounce(g, n)
        if g.fuse <= 0:
            explode(world, g, g.pos)
            continue
        live.append(g)
    world.grenades = live


def shielded_by(world, blast, victim):
    """A raised shield of the victim's team between the blast and the victim (the Tank may be the victim)."""
    for tank in world.fighters:
        if tank.alive and tank.shield_up and tank.team == victim.team:
            if shield_block(tank, blast-tank.pos, victim.pos-tank.pos) is not None: return tank
    return None


def explode(world, g, blast):
    if g.concussion:
        import powers
        powers.concuss(world, g, blast)      # v0.70: dazes (v0.70.2: and a light blast)
        return
    owner = g.owner
    world.emit('blast', blast, 3)
    owner.blasts += 1
    hurt = False
    for f in world.fighters:
        if not f.alive: continue
        offset = f.pos-blast
        distance = offset.length()
        if distance > BLAST_RADIUS+11 or not clear_line(world, blast, f.pos): continue
        share = falloff(max(0, distance-11))
        friendly = f.team == owner.team
        damage = owner.hit_damage*share*(FRIENDLY_SHARE if friendly else 1)
        tank = None if friendly else shielded_by(world, blast, f)
        if tank is not None:
            absorb_blast(world, tank, owner, damage)
        elif friendly:
            world.friendly_damage(f, owner, damage)
        else:
            owner.blast_hits += 1
            hurt = True
            world.damage_fighter(f, owner, damage, blast=True)
        push(f, offset.normalize() if distance > 1e-6 else V(1, 0), share)
    if hurt: owner.hits += 1          # hit rate: share of grenades that hurt at least one enemy
    carve(world, blast)


def absorb_blast(world, tank, owner, damage):
    absorbed = min(tank.shield_hp, damage)
    tank.shield_hp -= absorbed
    tank.damage_blocked += absorbed
    tank.shield_flash = .12
    tank.shield_hit_time = world.time
    world.emit('shield', tank.pos, .6)
    if tank.shield_hp <= 0:
        tank.shield_hp, tank.shield_up = 0, False
        tank.shield_lockout = SHIELD_LOCKOUT
        tank.shield_breaks += 1
        tank.last = 'Shield broken by a blast'
        world.emit('shield_break', tank.pos, 1.6)
    if damage > absorbed: world.damage_fighter(tank, owner, damage-absorbed)


def push(f, direction, share):
    speed = BLAST_PUSH*share/f.mass
    if not f.alive or f.bubble > 0: return       # v0.70: a bubble is not pushed
    if f.state != 'drifting':
        if f.mass > 1 or speed < BLAST_LOOSEN: return       # braced Tanks and weak pushes keep the anchor
        f.state = 'drifting'
        f.cooldown = .2
        f.last = 'Blown off the anchor'
    f.vel += direction*speed
    f.spin += 140*share


def carve(world, blast):
    """Craters: every rock the blast reaches loses a bite (highest index first; empty rocks are removed)."""
    for index in range(len(world.islands)-1, -1, -1):
        center, radius = world.islands[index]
        if (center-blast).length() <= radius+CRATER:
            world.chip_terrain(index, blast, CRATER)
