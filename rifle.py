"""Rifles: physical projectiles, damage, cover, burst fire, and reloads."""
from dataclasses import dataclass
import math
from pygame import Vector2 as V
from terrain import first_hit
from powers import DAZE_SPREAD, DAZE_TURN
import focus
from fighter_classes import (SHIELD_RADIUS, SHIELD_HALF_ANGLE, SHIELD_TURN, SHIELD_LOCKOUT, SNIPER_SPREAD,
                             SNIPER_DRIFT_SPREAD, SNIPER_KNOCK, SNIPER_TURN, SNIPER_CLOSE, LONG_SHOT, GRENADE_FUSE,
                             GRENADE_SAFE, BLAST_RADIUS)

BULLET_SPEED = 1050
# Rifle defaults; per-class weapons live in fighter_classes.WEAPONS and on each fighter.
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
    slug: bool = False      # v0.42: a Slinger's slug (pries fighters off anchors; see sling.py)
    knockout: bool = False  # v0.70: a Slinger's knockout slug (powers.py)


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


SHIELD_COS = math.cos(math.radians(SHIELD_HALF_ANGLE))


def circle_crossings(start, end, center, radius):
    """Fractions in [0, 1] where the segment crosses the circle, earliest first."""
    offset, delta = start-center, end-start
    a = delta.length_squared()
    if a < 1e-12: return []
    b = offset.dot(delta)
    disc = b*b-a*(offset.length_squared()-radius*radius)
    if disc < 0: return []
    root = math.sqrt(disc)
    return [t for t in ((-b-root)/a, (-b+root)/a) if 0 <= t <= 1]


def shield_block(tank, start, end):
    """Fraction where a segment (in the Tank's frame, centre at the origin) meets the shield arc."""
    forward = V(1, 0).rotate(tank.angle)
    for t in circle_crossings(start, end, V(), SHIELD_RADIUS):
        if forward.dot(start+(end-start)*t) >= SHIELD_COS*SHIELD_RADIUS-1e-9:
            return t
    return None


def clear_line(world, start, end):
    return first_hit(world, start, end, 2)[0] is None


def aim_direction(shooter, target):
    # Solve interception in the shooter's inertial frame; rounds inherit velocity.
    offset = target.pos-shooter.pos
    if shooter.weapon == 'Arc':     # v0.41: an arc is instant, so no lead
        return offset.normalize() if offset.length_squared() else V(1, 0)
    relative = target.vel-shooter.vel
    a = relative.length_squared()-shooter.bullet_speed**2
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


VIEW_HALF_ANGLE = 110   # degrees either side of facing: a little wider than the firing arc
VIEW_COS = math.cos(math.radians(VIEW_HALF_ANGLE))
NEAR_SENSE = 220        # anything this close is sensed in every direction


def in_view(f, other):
    """Inside the view cone or close enough to sense; line of sight is checked separately."""
    offset = other.pos-f.pos
    distance = offset.length()
    return distance <= NEAR_SENSE or facing(f).dot(offset) >= VIEW_COS*distance


def aware_of(world, f, enemy):
    """Seen now, noticed recently, or reported by a teammate in the last two seconds."""
    if in_view(f, enemy): return True
    if world.time-f.noticed.get(id(enemy), -99) <= 2: return True
    report = f.threat_memory.get(id(enemy))
    return report is not None and world.time-report[1] <= 2


CONTACT = 3.0          # v0.64: seconds a hit counts as a teammate being in a fight


def fight_point(world, f):
    """v0.64: where the fight is, as far as this fighter can know: its own fresh threat reports, else the
    enemies a teammate in contact sees (or that teammate, if it was hit by someone it cannot see).
    None when nobody on the team is fighting."""
    own = [pos for pos, seen in f.threat_memory.values() if world.time-seen <= 2]
    if own: return min(own, key=lambda p: (p-f.pos).length_squared())
    best, gap = None, None
    for p in world.fighters:
        if p is f or not p.alive or p.team != f.team: continue
        seen = [e.pos for e in p.known_threats if e.alive]
        if not seen and world.time-p.last_hit_time > CONTACT: continue
        spot = min(seen, key=lambda q: (q-p.pos).length_squared()) if seen else p.pos
        d = (spot-f.pos).length_squared()
        if gap is None or d < gap: best, gap = spot, d
    return best


def idle_facing(world, f):
    """v0.64: with nothing to shoot, look toward the fight, else toward the enemy side (not at the wall)."""
    spot = fight_point(world, f)
    if spot is not None and (spot-f.pos).length_squared() > 1: return (spot-f.pos).normalize()
    return V(1 if f.team == 0 else -1, 0)


def clamp_aim(f, direction):
    forward = facing(f)
    offset = (forward.angle_to(direction)+180) % 360-180
    return forward.rotate(max(-90, min(90, offset)))


def turn_toward(f, direction, dt):
    error = (facing(f).angle_to(direction)+180) % 360-180
    rate = (80+80*f.precision)*(1.2 if f.state == 'anchored' else 1)
    if f.shield_raise > 0: rate *= SHIELD_TURN  # the shield is heavy to swing
    if f.fighter_class == 'Sniper': rate *= SNIPER_TURN
    if f.daze > 0: rate *= DAZE_TURN     # v0.70: dazed by a concussion grenade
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
        # AI fighters only target enemies they know about; an unnoticed flanker stays unanswered.
        visible = [p for p in enemies if (p.pos-f.pos).length() < f.weapon_range
                   and (f.human or aware_of(world, f, p))
                   and clear_line(world, f.pos, p.pos)] if world.settings.shooting else []
        if not f.human and f.intention == 'Cover teammate' and f.support_target and f.support_target.alive:
            visible.sort(key=lambda p: (p.pos-f.support_target.pos).length_squared())
        if not f.human and f.weapon == 'Arc':
            import shock      # v0.41: a Shock arcs first at whoever it can jolt and who matters most
            visible.sort(key=lambda p: shock.target_key(world, f, p))
        if not f.human and f.weapon == 'Sling':
            import sling      # v0.42: a Slinger fires first at whoever is most worth prying loose
            visible.sort(key=lambda p: sling.target_key(world, f, p))
        if not f.human and f.fighter_class in COUNTERS: counter_first(world, f, visible)
        focus.prefer(world, f, visible)      # v1.13: the team's focus first, when it is near enough
        # Prefer an available forward shot over turning our back on one.
        target = next((p for p in visible if front_arc(f, aim_direction(f, p))),
                      visible[0] if visible else None)
        direction = aim_direction(f, target) if target else (
            f.vel.normalize() if f.vel.length_squared() > 1 else
            facing(f) if f.human else idle_facing(world, f))
        if f.human:
            delta = f.aim_point-f.pos
            direction = delta.normalize() if delta.length_squared() else facing(f)
        if f.beam_wanted:
            # Healing takes priority: face the patient and keep the sidearm quiet.
            delta = f.heal_target.pos-f.pos
            if delta.length_squared(): direction = delta.normalize()
        if f.shield_wanted and not f.human:
            direction = shield_facing(world, f, visible) or direction
        turn_toward(f, direction, dt)
        f.aim = clamp_aim(f, direction)
        if f.weapon == 'Blade':        # v0.40 Melee: no gun; it only turns to face (strikes are in melee.py)
            f.reload_requested = False
            continue
        if f.reload_requested and f.ammo < f.magazine and f.reload <= 0:
            begin_reload(world, f)
        f.reload_requested = False
        if f.reload > 0:
            f.reload = max(0, f.reload-dt)
            if f.reload == 0:
                f.ammo = f.magazine
            continue
        if f.jolt > 0 or f.shorted > 0:
            # v0.41: jolted by a Shock; a reload goes on, the trigger does not. v0.70: a Shock caught by a
            # Sniper's mine cannot arc for a while (shorted is only ever set on a Shock).
            f.burst = 0
            continue
        if f.beam_wanted or f.shield_raise > 0:
            # No firing while beaming or while the shield is up (or still moving).
            f.burst = 0
            continue
        if not world.settings.shooting:
            f.burst = 0
            continue
        if f.ammo == 0:
            begin_reload(world, f)
            continue
        if f.human and not f.trigger:
            continue
        if not f.human and target is None:
            f.burst = 0
            continue
        if f.gun_timer > 0 or not front_arc(f, direction):
            continue
        if not f.human and f.intention in ('Withdraw', 'Reload safely') and f.ammo > 0:
            # Preserve the last rounds unless an enemy is close enough to threaten escape.
            if target is None or (target.pos-f.pos).length() > 280:
                continue
        # Hold fire if a teammate is in the intended immediate firing lane.
        end = f.pos+direction*((target.pos-f.pos).length() if target else f.weapon_range)
        if not f.human and any(p is not f and p.alive and p.team == f.team and
               segment_circle(f.pos, end, p.pos, 15) is not None for p in world.fighters):
            continue
        grenadier = f.fighter_class == 'Grenadier'
        if grenadier and not f.human and not grenade_safe(world, f, target): continue
        if grenadier:
            spread = (.6+(1-f.accuracy)*5)*.8+(2.0 if f.state == 'drifting' else 0)
        elif f.fighter_class == 'Sniper':
            close = target is not None and (target.pos-f.pos).length() < SNIPER_CLOSE
            # v0.38: the AI only fires the long rifle from an anchor, or as a snap shot at a close enemy.
            if not f.human and f.state == 'drifting' and not close: continue
            spread = (.6+(1-f.accuracy)*5)*SNIPER_SPREAD+(SNIPER_DRIFT_SPREAD if f.state == 'drifting' else 0)
        elif f.weapon == 'Arc':
            spread = .5+(1-f.accuracy)*3+(1.2 if f.state == 'drifting' else 0)
        elif f.weapon == 'Sling':
            spread = .5+(1-f.accuracy)*4+(2.0 if f.state == 'drifting' else 0)
        else:
            spread = .6+(1-f.accuracy)*5+(1.6 if f.state == 'drifting' else 0)
        if f.daze > 0: spread += DAZE_SPREAD     # v0.70: dazed by a concussion grenade
        direction = clamp_aim(f, direction.rotate(world.combat_rng.uniform(-spread, spread)))
        f.aim = direction
        # Spawn at the body center so muzzle offsets cannot bypass nearby cover.
        speed = f.bullet_speed
        if f.weapon == 'Arc':
            import shock
            shock.fire_arc(world, f, direction)
        elif grenadier:
            from grenades import Grenade
            # The fuse is set for the grenade to arrive at the target (or the aim point for a player).
            reach = (target.pos-f.pos).length() if target is not None and not f.human else (f.aim_point-f.pos).length()
            fuse = max(GRENADE_FUSE[0], min(GRENADE_FUSE[1], reach/speed+.05))
            world.grenades.append(Grenade(f.pos.copy(), direction*speed+f.vel, f, fuse))
        else:
            life = .9 if speed == BULLET_SPEED else f.weapon_range*1.3/speed
            slug = f.weapon == 'Sling'
            world.bullets.append(Bullet(f.pos.copy(), direction*speed+f.vel, f, life, slug))
            if slug: f.slugs += 1
        f.ammo -= 1
        f.shots += 1
        if target is not None and not f.human: f.shot_target, f.shot_time = target, world.time
        f.muzzle = .07
        f.burst += 1
        f.gun_timer = f.burst_interval if f.burst < f.burst_size else f.burst_pause
        if f.burst >= f.burst_size:
            f.burst = 0
        if f.state == 'drifting':
            f.vel -= direction*6/f.mass
            f.spin += world.combat_rng.uniform(-8, 8)


def grenade_safe(world, f, target):
    """v0.39: the AI lobs a grenade only at an enemy far enough away, with no teammate near it."""
    if target is None or (target.pos-f.pos).length() < GRENADE_SAFE: return False
    return not any(p is not f and p.alive and p.team == f.team and (p.pos-target.pos).length() < BLAST_RADIUS*.9
                   for p in world.fighters)


COUNTERS = {'Sniper': 'Shock', 'Grenadier': 'Melee'}     # v1.15 (the user): who an AI of this class aims at first


def counter_first(world, f, visible):
    """v1.15: put the enemy class this fighter is good against first in its list of targets.
    A Sniper picks the nearest Shock, unless another enemy is already too close to ignore (SNIPER_CLOSE).
    A Grenadier picks the nearest Melee it can lob at safely. Without one, the usual order stays."""
    marks = [p for p in visible if p.fighter_class == COUNTERS[f.fighter_class]]
    if f.fighter_class == 'Grenadier': marks = [p for p in marks if grenade_safe(world, f, p)]
    if not marks: return
    target = min(marks, key=lambda p: (p.pos-f.pos).length_squared())
    if f.fighter_class == 'Sniper':
        nearest = min(visible, key=lambda p: (p.pos-f.pos).length_squared())
        if nearest is not target and (nearest.pos-f.pos).length() < SNIPER_CLOSE: return
    visible.remove(target)
    visible.insert(0, target)


def shield_facing(world, f, visible):
    """Face the known threat most dangerous to the shielded teammate (or to the Tank itself)."""
    ward = f.support_target if f.intention == 'Shield teammate' and f.support_target else f
    if visible:
        threat = min(visible, key=lambda p: (p.pos-ward.pos).length_squared())
        offset = threat.pos-f.pos
    else:
        remembered = [pos for pos, seen in f.threat_memory.values() if world.time-seen <= 2]
        if not remembered: return None
        offset = sum(remembered, V())/len(remembered)-f.pos
    return offset.normalize() if offset.length_squared() else None


def begin_reload(world, f):
    f.reload = f.reload_duration
    f.burst = 0
    if not world.settings.shooting: return
    f.tactical['reloads'] += 1
    exposed = any(p.alive and p.team != f.team and (p.pos-f.pos).length() <= 760
                  and clear_line(world, f.pos, p.pos) for p in world.fighters)
    f.tactical['covered_reloads'] += int(not exposed)


def update_bullets(world, dt, previous_positions):
    live = []
    for bullet in world.bullets:
        start = bullet.pos
        end = start+bullet.vel*dt
        hit_t, victim, shield = 2.0, None, None
        terrain_t, terrain_index = first_hit(world, start, end)
        if terrain_t is not None:
            hit_t = terrain_t
        for f in world.fighters:
            if f is bullet.owner or not f.alive:
                continue
            old = previous_positions.get(id(f), f.pos)
            # Relative swept motion catches fast crossings between physics steps.
            t = segment_circle(start-old, end-f.pos, V(), 11)
            if t is not None and t < hit_t:
                hit_t, victim, shield = t, f, None
                terrain_index = None
            if f.shield_up and f.team != bullet.owner.team:
                # One-way shield: only enemy rounds stop on the arc.
                t = shield_block(f, start-old, end-f.pos)
                if t is not None and t < hit_t:
                    hit_t, victim, shield = t, None, f
                    terrain_index = None
        if hit_t <= 1 and shield is not None:
            absorb_shot(world, shield, bullet, start+(end-start)*hit_t)
            if bullet.knockout:
                import powers
                powers.knockout_shield(world, shield, bullet)
            continue
        if hit_t <= 1:
            impact = start+(end-start)*hit_t
            if victim is not None and victim.team != bullet.owner.team:
                victim.flash = .14
                victim.hits_taken += 1
                bullet.owner.hits += 1
                world.rifle_hits += 1
                sniper = bullet.owner.fighter_class == 'Sniper'
                if sniper and (victim.pos-bullet.owner.pos).length() > LONG_SHOT: bullet.owner.long_hits += 1
                if bullet.slug:
                    # v0.42: damage first, then the pry (or a shove for a drifting victim)
                    import sling
                    bullet.owner.slug_hits += 1
                    world.emit('hit', impact, 1.0)
                    if bullet.knockout:     # v0.70: the Slinger's power
                        import powers
                        world.damage_fighter(victim, bullet.owner, powers.KO_DAMAGE, slug=True)
                        powers.knockout_hit(world, bullet, victim)
                        continue
                    world.damage_fighter(victim, bullet.owner, bullet.owner.hit_damage, slug=True)
                    sling.slug_hit(world, bullet, victim)
                    continue
                if victim.state == 'drifting':
                    victim.vel += bullet.vel.normalize()*(SNIPER_KNOCK if sniper else 9)/victim.mass
                world.emit('hit', impact, .8)
                world.damage_fighter(victim, bullet.owner, bullet.owner.hit_damage)
            else:
                world.emit('spark', impact, .3)
                if terrain_index is not None:
                    world.chip_terrain(terrain_index, impact)
            continue
        bullet.pos = end
        bullet.life -= dt
        if bullet.life > 0 and 0 <= end.x <= world.width and 0 <= end.y <= world.height:
            live.append(bullet)
    world.bullets = live


def absorb_shot(world, tank, bullet, impact):
    """An enemy round stops on the shield: shield HP pays instead of health; zero HP breaks it."""
    absorbed = min(tank.shield_hp, bullet.owner.hit_damage)
    tank.shield_hp -= absorbed
    tank.damage_blocked += absorbed
    bullet.owner.shots_blocked += 1
    if tank.intention == 'Shield teammate' and tank.support_target is not None:
        tank.blocked_for_ward += absorbed
    tank.shield_flash = .12
    tank.shield_hit_time = world.time
    # Rounds on the shield still give the shooter away, as hits do.
    tank.noticed[id(bullet.owner)] = world.time
    tank.threat_memory[id(bullet.owner)] = (bullet.owner.pos.copy(), world.time)
    world.emit('shield', impact, .6)
    if tank.shield_hp <= 0:
        tank.shield_hp = 0
        tank.shield_up = False
        tank.shield_lockout = SHIELD_LOCKOUT
        tank.shield_breaks += 1
        tank.last = 'Shield broken'
        world.emit('shield_break', tank.pos, 1.6)
