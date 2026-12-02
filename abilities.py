"""Class abilities: the Healer's healing beam (v0.18) and the Tank's shield (v0.19)."""
from rifle import clear_line, front_arc
from fighter_classes import (HEAL_RANGE, SHIELD_RAISE_TIME, SHIELD_RECHARGE, SHIELD_RECHARGE_DELAY,
                             SHIELD_MIN_RAISE)


def shield_ready(f):
    """The shield can be raised now: not locked out after a break and worth raising."""
    return f.fighter_class == 'Tank' and f.alive and f.shield_lockout <= 0 and f.shield_hp >= SHIELD_MIN_RAISE


def update_shields(world, dt):
    """Runs before bullets each step. Raising and lowering take SHIELD_RAISE_TIME; the rifle
    stays silent until the shield is fully lowered. A lowered shield recharges after a delay."""
    for f in world.fighters:
        if f.fighter_class != 'Tank': continue
        f.shield_flash = max(0, f.shield_flash-dt)
        f.shield_lockout = max(0, f.shield_lockout-dt)
        if not f.alive or not world.settings.shooting:
            f.shield_wanted, f.shield_raise, f.shield_up = False, 0, False
            continue
        raising = f.shield_wanted and f.shield_lockout <= 0 and (f.shield_raise > 0 or shield_ready(f))
        step = dt/SHIELD_RAISE_TIME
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
            and healer.heal_pool > 0 and patient.health < patient.max_health
            and (patient.pos-healer.pos).length() <= HEAL_RANGE
            and clear_line(world, healer.pos, patient.pos))


def update_healing(world, dt):
    """Runs before rifles each step. The rifle code turns a healer toward its patient and
    holds fire while the beam is wanted; healing flows only once the patient is in front."""
    for f in world.fighters:
        f.beam_target = None
        f.beam_wanted = False
        if f.fighter_class != 'Healer' or not world.settings.shooting: continue
        patient = f.heal_target
        if not can_heal(world, f, patient): continue
        f.beam_wanted = True  # read by update_rifles: turn toward the patient, hold fire
        offset = patient.pos-f.pos
        if offset.length_squared() and not front_arc(f, offset.normalize()): continue
        f.beam_target = patient
        amount = min(f.heal_rate*dt, patient.max_health-patient.health, f.heal_pool)
        patient.health += amount
        patient.healing_received += amount
        f.heal_pool -= amount
        f.healing_done += amount
