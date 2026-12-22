"""Slinger (v0.42, Stage 6e): a sling gun whose heavy slugs pry fighters off their anchors.

Slugs are ordinary rounds (rifle.Bullet with slug=True): a little slower than a rifle round (SLUG_SPEED),
with a modest damage from slinger fit. Rock stops them, and a raised enemy Tank shield takes them like any
round. The firing itself (magazine of eight, timing, reload, aim error) is the shared code in rifle.update_rifles.

Pry: a slug that hits an anchored (or sliding) light fighter knocks it off. The push points out of the
surface it holds and sideways along the slug's travel, so a fighter facing the Slinger with its rock behind
it is still pried loose (a straight push would only press it into its own rock). Braced Tanks hold, as
against blasts. A slug that hits a drifting fighter shoves it along the slug's line.

Stagger: a fighter pried loose cannot catch a surface again for STAGGER. From v0.42.1 every slug hit
staggers, so a shoved fighter also sails past the rock it was heading for.

Healer jolt (v0.42.1): a slug that hits a Healer cuts its beam for BEAM_CUT (abilities.can_heal) and spills
MEDKIT_SPILL from its medkit. The medkit's refill timer is left alone.

Wall slam (v0.46, 6f tuning): a fighter a slug staggered (pried or shoved) that hits rock or the arena wall
at SLAM_MIN or more inward speed before the stagger ends takes SLAM_DAMAGE, more the harder it hits, credited
to the Slinger. Once per slug.

Set-up (v1.13.1, v1.13.2 a fixed time; the user): a fighter a slug knocked loose or shoved takes SET_UP times the damage from the
Slinger's teammates (not from the Slinger itself) for SET_UP_TIME, also once it has a
grip again; a new slug starts the time over. The extra
counts as the Slinger's damage; the kill goes to whoever lands the last hit.

Targets (the AI): a beaming Healer (anywhere) or a Sniper on an anchor first, then (Core mode) an enemy
inside the Core, then anyone who has held one spot for HELD_SPOT seconds, then the nearest.

Only Slinger fighters draw random numbers for slugs (the aim error, in rifle.py), and a pried fighter's
missed catches draw from the world's own generator, so lineups without a Slinger play exactly as before.
"""
from pygame import Vector2 as V
from fighter_classes import (PRY_SPEED, PRY_SIDE, SLUG_SHOVE, STAGGER, BEAM_CUT, MEDKIT_SPILL, SLAM_MIN, SLAM_FULL,
                             SLAM_DAMAGE, SET_UP, SET_UP_TIME)
import core_mode

FLANK_SLAM = 220      # v1.13: a Flank Slinger likes a wall this close behind its target
HELD_SPOT = 2.0      # an enemy anchored this long is holding a spot worth breaking up


def tick(f, dt):
    """Stagger and cut-beam timers; runs for every fighter hit by a slug."""
    f.stagger = max(0, f.stagger-dt)
    f.beam_jam = max(0, f.beam_jam-dt)


def target_tier(world, p):
    """0 a beaming Healer or a Sniper on an anchor, 1 an enemy in the Core, 2 one holding a spot, 3 the rest."""
    anchored = p.state != 'drifting'
    if p.fighter_class == 'Healer' and p.beam_wanted: return 0
    if anchored and p.fighter_class == 'Sniper': return 0
    if world.mode == core_mode.CORE and core_mode.inside(world, p.pos): return 1
    if anchored and p.still_time >= HELD_SPOT: return 2
    return 3


def target_key(world, f, p):
    """Sort key for whom an AI Slinger fires at first (lower first); ties go to the nearest."""
    gap = (p.pos-f.pos).length()
    if f.role == 'Flank' and gap > 1:
        # v1.13: from the side, prefer an enemy with a wall or rock close behind it (a slam).
        _, behind = world.ray_surface(p.pos, (p.pos-f.pos)/gap)
        if behind < FLANK_SLAM: gap = max(0, gap-150)
    return (target_tier(world, p), gap*gap)


def pry_direction(normal, travel):
    """Out of the surface, plus the slug's sideways travel along it."""
    side = travel-normal*travel.dot(normal)
    direction = normal+side*PRY_SIDE
    return direction.normalize() if direction.length_squared() > 1e-9 else V(normal)


def stagger(victim, owner=None):
    victim.cooldown = max(victim.cooldown, STAGGER)
    victim.stagger = STAGGER
    if owner is not None:
        victim.slam_by = owner          # v0.46: a wall slam is pending
        start_set_up(victim, owner)


def start_set_up(victim, owner):
    victim.exposed_by, victim.set_up_left = owner, SET_UP_TIME


def tick_set_up(f, dt):
    f.set_up_left = max(0, f.set_up_left-dt)
    if f.set_up_left <= 0: f.exposed_by = None


def set_up(victim, attacker):
    """v1.13.1: how much more this attacker does to a fighter a teammate's slug knocked loose."""
    owner = victim.exposed_by
    if owner is None or attacker is owner or attacker.team != owner.team: return 1
    return SET_UP


def slam(world, f, normal):
    """v0.46: a staggered fighter hits rock or a wall. Returns True if the slam eliminated it."""
    owner = f.slam_by
    if f.stagger <= 0 or not f.alive:
        f.slam_by = None
        return False
    inward = -f.vel.dot(normal)
    if inward < SLAM_MIN: return False
    f.slam_by = None
    share = min(1, (inward-SLAM_MIN)/(SLAM_FULL-SLAM_MIN))
    before = f.health
    owner.slams += 1
    world.emit('hit', f.pos, 1.0)
    world.damage_fighter(f, owner, SLAM_DAMAGE[0]+share*(SLAM_DAMAGE[1]-SLAM_DAMAGE[0]), slug=True)
    owner.slam_damage += before-max(0, f.health)
    return not f.alive


def jolt_medkit(victim, owner):
    """v0.42.1: cut a Healer's beam and spill some of its medkit (the refill timer is not restarted)."""
    victim.beam_jam = BEAM_CUT
    spill = min(MEDKIT_SPILL, victim.heal_pool)
    victim.heal_pool -= spill
    victim.medkit_spilled += spill
    owner.beam_cuts += 1


def slug_hit(world, slug, victim):
    """After a slug's damage: pry an anchored victim loose, or shove a drifting one; both stagger it.
    A Healer also loses its beam for a moment. Returns True if pried."""
    if not victim.alive or victim.bubble > 0: return False     # v0.70: a bubble is not pried
    owner = slug.owner
    if victim.fighter_class == 'Healer': jolt_medkit(victim, owner)
    travel = slug.vel.normalize() if slug.vel.length_squared() else V(1, 0)
    if victim.state == 'drifting':
        victim.vel += travel*SLUG_SHOVE/victim.mass
        stagger(victim, owner)
        owner.grab_blocks += 1
        return False
    if victim.mass > 1:
        victim.last = 'Braced against a slug'
        return False
    victim.state = 'drifting'
    victim.vel = pry_direction(victim.normal, travel)*PRY_SPEED/victim.mass
    stagger(victim, owner)
    victim.spin += 160 if travel.cross(victim.normal) > 0 else -160
    victim.times_knocked += 1
    victim.last = 'Pried off the anchor by '+owner.short_name
    owner.knock_offs += 1
    world.emit('knock', victim.pos, 1.0)
    return True
