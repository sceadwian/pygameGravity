"""Melee (v0.40, Stage 6c): a blade, a lunge and a strike on contact. No gun (the user's call).

Lunge: from an anchor or a slide, or in mid-air as a dash (v0.40.1), an AI Melee with a known enemy
within LUNGE_RANGE and a clear path launches straight at where that enemy will be, at LUNGE_SPEED times
a normal launch, once every LUNGE_COOLDOWN seconds. Ordinary launches (moving between anchors) are
unchanged.

Armour (v0.40.1): a Melee takes MELEE_ARMOUR of gun damage (see World.damage_fighter). Blasts hurt in full (v1.13.0).

Strike: any body contact between a Melee and an enemy at a closing speed of STRIKE_MIN or more is a
strike: the fit-scaled damage times closing speed / STRIKE_REF (kept inside STRIKE_SCALE), at most once
every STRIKE_COOLDOWN seconds. The contact itself still bounces both bodies as before, which knocks the
victim off its anchor (a braced Tank only at ANCHOR_HOLD closing speed, which a full lunge beats).
A raised Tank shield of the victim's team facing the Melee takes the blow instead.

Chain (v0.45, 6f tuning): a strike that lands readies the next lunge within CHAIN_READY seconds, so a Melee
can carry on to the next enemy instead of waiting under fire.

Only Melee fighters draw random numbers here (the lunge's aim error), so lineups without a Melee play
exactly as before.
"""
import math
from pygame import Vector2 as V
from rifle import clear_line, segment_circle
from grenades import shielded_by
from roles import zone_miss, lunge_pace
import focus
from fighter_classes import (STRIKE_REF, STRIKE_SCALE, STRIKE_MIN, STRIKE_COOLDOWN, LUNGE_RANGE, LUNGE_SPEED,
                             LUNGE_COOLDOWN, SHIELD_LOCKOUT, CHAIN_READY)

NO_LUNGE = ('Withdraw', 'Regroup')
SHIELD_LOOK = 60     # a strike "comes from" this far out along the contact line (outside the shield arc)


def is_melee(f):
    return f.fighter_class == 'Melee'


def tick(f, dt):
    f.lunge_timer = max(0, f.lunge_timer-dt/lunge_pace(f))      # v1.13: slower on a role
    f.strike_timer = max(0, f.strike_timer-dt)
    f.strike_flash = max(0, f.strike_flash-dt)


GUARD_EDGE = 80       # v1.13: a Hold Melee lunges at enemies up to this far outside its zone ...
GUARD_CLOSE = 160     # ... or this close to it


def lunge_speed(world, f):
    return world.settings.power*f.launch_multiplier*LUNGE_SPEED


def intercept(f, target, speed):
    """Heading that meets a target moving at constant velocity (a launch starts from rest on a surface)."""
    offset, vel = target.pos-f.pos, target.vel
    a = vel.length_squared()-speed*speed
    b = 2*offset.dot(vel)
    c = offset.length_squared()
    disc = b*b-4*a*c
    t = 0
    if abs(a) > 1e-8 and disc >= 0:
        times = [x for x in ((-b-math.sqrt(disc))/(2*a), (-b+math.sqrt(disc))/(2*a)) if x > 0]
        t = min(times, default=0)
    aim = offset+vel*min(t, 1.5)
    return aim.normalize() if aim.length_squared() else V(1, 0)


def lunge_score(world, f, p):
    """Lower is better: near, unshielded, reloading or alone."""
    score = (p.pos-f.pos).length()
    if shielded_by(world, f.pos, p) is not None: score += 200
    if p.reload: score -= 100
    if focus.of(world, f.team) is p: score -= focus.LUNGE      # v1.13
    if not any(q is not p and q.alive and q.team == p.team and (q.pos-p.pos).length() < 200 for q in world.fighters):
        score -= 60
    return score


def guards(world, f, p):
    """v1.13: a Melee on Hold lunges at enemies in or at the edge of its zone, or already on top of it."""
    return zone_miss(world, f, p.pos) <= GUARD_EDGE or (p.pos-f.pos).length() <= GUARD_CLOSE


def lunge_target(world, f, air=False):
    """The enemy to lunge at now, with its heading, or (None, None). In the air (a dash) there is no
    rock behind the Melee, so any direction will do."""
    allies = [p for p in world.fighters if p is not f and p.alive and p.team == f.team]
    speed = lunge_speed(world, f)
    best = None
    for p in f.known_threats:
        if not p.alive or (p.pos-f.pos).length() > LUNGE_RANGE: continue
        if f.role == 'Hold' and not guards(world, f, p): continue         # v1.13: guards its zone, no chasing
        heading = intercept(f, p, speed)
        if not air and heading.dot(f.normal) < .1: continue               # behind the rock it stands on
        end = f.pos+heading*(p.pos-f.pos).length()
        if not clear_line(world, f.pos, end) or not clear_line(world, f.pos, p.pos): continue
        if any(segment_circle(f.pos, end, q.pos, 20) is not None for q in allies): continue
        score = lunge_score(world, f, p)
        if best is None or score < best[0]: best = (score, p, heading)
    return (best[1], best[2]) if best else (None, None)


def try_lunge(world, f):
    """An AI Melee lunges when it can; returns True if it did. From a rock it pushes off; in the air
    (v0.40.1) it dashes: its old drift is replaced by the lunge."""
    if f.human or not world.settings.shooting or f.lunge_timer > 0 or f.cooldown > 0 or f.jolt > 0: return False
    if f.daze > 0: return False      # v1.1.0: a concussion grenade stops a Melee's lunges (powers only set daze)
    if f.state not in ('anchored', 'sliding', 'drifting') or f.intention in NO_LUNGE or f.desperate == 'bolt':
        return False
    air = f.state == 'drifting'
    target, heading = lunge_target(world, f, air)
    if target is None: return False
    heading = heading.rotate(world.combat_rng.uniform(-1, 1)*(1-f.precision)*8)
    if air:
        f.goal, _ = world.ray_surface(f.pos, heading)
    else:
        if heading.dot(f.normal) < .1: heading = (heading+f.normal*.2).normalize()
        f.goal, _ = world.ray_surface(f.pos+f.normal*.4, heading)
        f.pos += f.normal*.5
    f.vel = heading*lunge_speed(world, f)
    f.state = 'drifting'
    f.cooldown = .13
    f.planned_route = []
    f.launches += 1
    f.lunges += 1
    f.lunge_timer = LUNGE_COOLDOWN
    f.lunge_target = target
    f.spin = 0
    f.last = 'Lunge at '+target.short_name
    world.emit('launch', f.pos, 1.0)
    return True


def strike_contact(world, a, b, speed):
    """Body contact between enemies at this closing speed; each Melee in it may strike."""
    if speed < STRIKE_MIN: return
    for attacker, victim in ((a, b), (b, a)):
        if is_melee(attacker) and attacker.alive and attacker.strike_timer <= 0:
            strike(world, attacker, victim, speed)


def strike(world, attacker, victim, speed):
    attacker.strike_timer = STRIKE_COOLDOWN
    attacker.strike_flash = .22
    attacker.muzzle = .12                       # the swing pose (drawing only)
    offset = attacker.pos-victim.pos
    attacker.strike_dir = (-offset).normalize() if offset.length_squared() else V(1, 0)
    damage = attacker.hit_damage*max(STRIKE_SCALE[0], min(STRIKE_SCALE[1], speed/STRIKE_REF))
    attacker.strikes += 1
    origin = victim.pos+(offset.normalize()*SHIELD_LOOK if offset.length_squared() else V())
    tank = shielded_by(world, origin, victim)
    if tank is not None:
        attacker.strikes_blocked += 1
        damage = absorb_strike(world, tank, attacker, damage)
        if damage <= 0: return
    if not victim.alive: return
    attacker.strike_hits += 1
    attacker.hits += 1
    attacker.lunge_timer = min(attacker.lunge_timer, CHAIN_READY)      # v0.45: chain to the next enemy
    victim.flash = .18
    victim.hits_taken += 1
    before = victim.health
    world.emit('hit', (attacker.pos+victim.pos)*.5, 1.2)
    world.damage_fighter(victim, attacker, damage, blade=True)
    dealt = before-max(0, victim.health)
    attacker.strike_damage += dealt
    if attacker.blood > 0:
        import powers
        powers.blade_heal(world, attacker, dealt)      # v0.70: the Melee's power


def absorb_strike(world, tank, attacker, damage):
    """The shield pays first; what it cannot take goes through to the victim."""
    absorbed = min(tank.shield_hp, damage)
    tank.shield_hp -= absorbed
    tank.damage_blocked += absorbed
    tank.shield_flash = .12
    tank.shield_hit_time = world.time
    tank.noticed[id(attacker)] = world.time
    tank.threat_memory[id(attacker)] = (attacker.pos.copy(), world.time)
    world.emit('shield', tank.pos, .8)
    if tank.shield_hp <= 0:
        tank.shield_hp, tank.shield_up = 0, False
        tank.shield_lockout = SHIELD_LOCKOUT
        tank.shield_breaks += 1
        tank.last = 'Shield broken by a blade'
        world.emit('shield_break', tank.pos, 1.6)
    return damage-absorbed
