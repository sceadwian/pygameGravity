"""Class abilities: the Healer's healing beam (v0.18) and the Tank's shield (v0.19)."""
from rifle import clear_line, front_arc
from fighter_classes import (HEAL_RANGE, SHIELD_RAISE_TIME, SHIELD_RECHARGE, SHIELD_RECHARGE_DELAY,
                             SHIELD_MIN_RAISE, HEAL_REGEN_DELAY, HEAL_SELF, SELF_HEAL_CALM, SAVE_BELOW,
                             RESTOCK_UNTIL, RESTOCK_STILL,
                             SAVE_SECONDS)


def shield_ready(f):
    """The shield can be raised now: not locked out after a break and worth raising."""
    return f.fighter_class == 'Tank' and f.alive and f.shield_lockout <= 0 and f.shield_hp >= SHIELD_MIN_RAISE


def update_shields(world, dt):
    """Runs before bullets each step. Raising and lowering take SHIELD_RAISE_TIME; the rifle
    stays silent until the shield is fully lowered. A lowered shield recharges after a delay."""
    for f in world.fighters:
        if f.fighter_class != 'Tank': continue
        f.shield_flash = max(0, f.shield_flash-dt)
        if f.shield_lockout > 0 and f.alive: f.shield_lockout_time += min(dt, f.shield_lockout)
        f.shield_lockout = max(0, f.shield_lockout-dt)
        if not f.alive or not world.settings.shooting:
            f.shield_wanted, f.shield_raise, f.shield_up = False, 0, False
            continue
        raising = f.shield_wanted and f.shield_lockout <= 0 and (f.shield_raise > 0 or shield_ready(f))
        step = dt/SHIELD_RAISE_TIME
        if raising and f.jolt > 0: step = 0       # v0.41: jolted, the shield cannot go up (it holds where it is)
        f.shield_raise = min(1, f.shield_raise+step) if raising else max(0, f.shield_raise-step)
        f.shield_up = f.shield_raise >= 1 and f.shield_hp > 0
        if f.shield_up: f.shield_time += dt
        if f.shield_raise > 0:
            f.shield_idle = 0
        else:
            f.shield_idle += dt
            if f.shield_idle >= SHIELD_RECHARGE_DELAY:
                f.shield_hp = min(f.shield_max, f.shield_hp+SHIELD_RECHARGE*dt)


def can_heal(world, healer, patient):
    """Beam conditions apart from facing: living injured teammate, in range, line of sight, medkit left."""
    return (patient is not None and patient is not healer and healer.alive and patient.alive
            and patient.team == healer.team and healer.fighter_class == 'Healer'
            and healer.beam_jam <= 0 and healer.heal_pool > 0 and not healer.medkit_restocking and patient.health < patient.max_health
            and (patient.pos-healer.pos).length() <= HEAL_RANGE
            and clear_line(world, healer.pos, patient.pos))


def update_healing(world, dt):
    """Runs before rifles each step. The rifle code turns a healer toward its patient and
    holds fire while the beam is wanted; healing flows only once the patient is in front."""
    for f in world.fighters:
        f.beam_target = None
        f.beam_wanted = False
        if f.rescue_by is not None and f.alive and world.time-f.rescue_since >= SAVE_SECONDS:
            f.rescue_by.heal_saves += 1  # beamed while in danger and still alive ten seconds later
            f.rescue_by = None
        if f.fighter_class != 'Healer' or not world.settings.shooting or not f.alive: continue
        f.heal_idle += dt
        patient = f.heal_target
        if can_heal(world, f, patient):
            f.beam_wanted = True  # read by update_rifles: turn toward the patient, hold fire
            offset = patient.pos-f.pos
            if not offset.length_squared() or front_arc(f, offset.normalize()):
                f.beam_target = patient
                if patient.health < SAVE_BELOW*patient.max_health and patient.rescue_by is None:
                    patient.rescue_by, patient.rescue_since = f, world.time
                amount = min(f.heal_rate*dt, patient.max_health-patient.health, f.heal_pool)
                patient.health += amount
                patient.healing_received += amount
                f.heal_pool -= amount
                f.healing_done += amount
                f.beam_time += dt
                f.heal_idle = 0
        elif (f.health < f.max_health and f.heal_pool > 0 and not f.medkit_restocking
              and world.time-f.last_damage_time >= SELF_HEAL_CALM):
            # Not beaming anyone and out of fire for a moment: patch itself up slowly from the medkit.
            amount = min(f.heal_rate*HEAL_SELF*dt, f.max_health-f.health, f.heal_pool)
            f.health += amount
            f.heal_pool -= amount
            f.healing_self += amount
            f.heal_idle = 0
        if f.heal_pool <= 1e-6 and f.heal_pool_max and not f.medkit_restocking:
            # v0.22.1: an emptied medkit locks until it is properly refilled. Before this, every
            # trickle was spent at once on self-healing, which restarted the refill delay.
            f.medkit_restocking = True
            f.restocks += 1
        still = f.state == 'anchored' and not f.exposed
        if f.medkit_restocking:
            f.restock_time += dt
            if still: f.restock_still_time += dt
        if f.heal_idle >= HEAL_REGEN_DELAY and f.heal_pool < f.heal_pool_max:
            # An unused medkit slowly refills; faster while restocking anchored out of enemy sight.
            rate = f.heal_regen*(RESTOCK_STILL if f.medkit_restocking and still else 1)
            amount = min(rate*dt, f.heal_pool_max-f.heal_pool)
            f.heal_pool += amount
            f.medkit_regenerated += amount
        if f.medkit_restocking and f.heal_pool >= RESTOCK_UNTIL*f.heal_pool_max:
            f.medkit_restocking = False
