"""Shock (v0.41, Stage 6d): an arc projector whose arcs jolt the target.

Arc: instant, along the aim line, up to ARC_RANGE and no further than the first rock. It hits the first
enemy whose body centre is within ARC_WIDTH of the line; teammates are passed by (the AI does not fire
with one in the lane). A raised enemy Tank shield in the way takes the arc instead: damage and jolt.
The firing itself (cell of six, timing, reload, aim error) is the shared code in rifle.update_rifles.

Jolt: a hit enemy cannot fire, launch (thrusters included) or raise its shield for JOLT_TIME. Drifting
goes on, and so does a reload. When the jolt ends, the fighter cannot be jolted again for JOLT_GUARD, so
no one is ever locked down for good; arcs still do damage meanwhile.

Only Shock fighters draw random numbers for arcs (the aim error, in rifle.py), so lineups without a
Shock play exactly as before.
"""
from terrain import first_hit
from fighter_classes import ARC_WIDTH, JOLT_TIME, JOLT_GUARD, SHIELD_LOCKOUT

ARC_SHOW = .14       # seconds an arc stays on screen (drawing only)
PRESSING = 1.5       # an enemy that fired at a teammate this recently is pressing that teammate
PRIORITY = ('Sniper', 'Grenadier', 'Healer')


def jolted(f):
    return f.jolt > 0


def tick(f, dt):
    """Jolt timers; runs for every fighter that has been jolted."""
    if f.jolt > 0 and f.alive: f.jolted_time += min(dt, f.jolt)
    f.jolt = max(0, f.jolt-dt)
    f.jolt_guard = max(0, f.jolt_guard-dt)


def fade_arcs(world, dt):
    for arc in world.arcs: arc['life'] -= dt
    world.arcs = [arc for arc in world.arcs if arc['life'] > 0]


def target_key(world, f, p):
    """Sort key for whom an AI Shock arcs first (lower first): enemies it can jolt now, then one firing at
    a teammate, then a Sniper, Grenadier or Healer, then the nearest."""
    st = p.shot_target
    pressing = st is not None and st.alive and st.team == f.team and world.time-p.shot_time <= PRESSING
    return (p.jolt_guard > 0, not pressing, p.fighter_class not in PRIORITY, (p.pos-f.pos).length_squared())


def trace(world, f, direction):
    """(fraction along the arc, enemy hit or None, shielding Tank or None) for an arc along direction."""
    from rifle import shield_block
    start, length = f.pos, f.weapon_range
    end = start+direction*length
    rock, _ = first_hit(world, start, end, 2)
    best = (rock if rock is not None else 1.0, None, None)
    for p in world.fighters:
        if not p.alive or p.team == f.team: continue
        if p.shield_up:
            s = shield_block(p, start-p.pos, end-p.pos)
            if s is not None and s < best[0]: best = (s, None, p)
        offset = p.pos-start
        along = offset.dot(direction)
        if along <= 0 or along/length >= best[0]: continue
        if abs(offset.cross(direction)) <= ARC_WIDTH: best = (along/length, p, None)
    return best


def fire_arc(world, f, direction):
    """One arc; returns the enemy it hit (None for a miss or a shield)."""
    t, victim, tank = trace(world, f, direction)
    end = victim.pos.copy() if victim is not None else f.pos+direction*f.weapon_range*t
    world.arcs.append(dict(start=f.pos.copy(), end=end, life=ARC_SHOW, team=f.team, hit=victim is not None))
    f.arcs += 1
    if tank is not None:
        absorb_arc(world, tank, f, end)
        return None
    if victim is None:
        world.emit('spark', end, .4)
        return None
    f.hits += 1
    f.arc_hits += 1
    victim.flash = .14
    victim.hits_taken += 1
    world.emit('hit', end, .8)
    if f.drain > 0:
        import powers
        powers.drain_hit(world, f, victim)     # v0.70: the Shock's power
    else:
        world.damage_fighter(victim, f, f.hit_damage, arc=True)
    if victim.alive: jolt(world, f, victim)
    return victim


def jolt(world, attacker, victim):
    """Jolt the victim unless it is still guarded from the last jolt; returns True if it was jolted."""
    if victim.jolt_guard > 0 or victim.bubble > 0: return False
    victim.jolt, victim.jolt_guard = JOLT_TIME, JOLT_TIME+JOLT_GUARD
    victim.burst = 0
    victim.times_jolted += 1
    attacker.jolts += 1
    attacker.jolt_time += JOLT_TIME
    world.emit('jolt', victim.pos, 1.0)
    return True


def absorb_arc(world, tank, attacker, impact):
    """The arc stops on the shield: shield HP pays the damage and the Tank is not jolted."""
    absorbed = min(tank.shield_hp, attacker.hit_damage)
    tank.shield_hp -= absorbed
    tank.damage_blocked += absorbed
    attacker.shots_blocked += 1
    if tank.intention == 'Shield teammate' and tank.support_target is not None:
        tank.blocked_for_ward += absorbed
    tank.shield_flash = .12
    tank.shield_hit_time = world.time
    tank.noticed[id(attacker)] = world.time
    tank.threat_memory[id(attacker)] = (attacker.pos.copy(), world.time)
    world.emit('shield', impact, .6)
    if tank.shield_hp <= 0:
        tank.shield_hp, tank.shield_up = 0, False
        tank.shield_lockout = SHIELD_LOCKOUT
        tank.shield_breaks += 1
        tank.last = 'Shield broken by an arc'
        world.emit('shield_break', tank.pos, 1.6)
