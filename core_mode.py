"""Match modes (v0.35, Stage 5c): Elimination (the game as before) and Core, a zone to control.

Core rules (agreed 2026-12-05):
- The Core is a circle in the middle of the arena. It opens 30 s into the round.
- While the Core is open, a team gains control time whenever only it has living fighters inside.
  With both teams inside, the Core is contested and nobody gains.
- A team wins the round at 25 s of control, or by eliminating the other side as usual.
- At the 120 s time limit, the team with more control time wins; level control is a draw.
- Fighters weigh the Core more as the round goes on, and more again when their team is behind on
  it or the team call is Push. An Auto team call pushes when the team is behind on the Core.

Elimination never calls any of this, so it plays and replays exactly as before. Nothing here
touches a random stream.
"""
from pygame import Vector2 as V

ELIMINATION, CORE = 'elimination', 'core'
MODES = (ELIMINATION, CORE)
LABELS = {ELIMINATION: 'Elimination', CORE: 'Core'}
OPENS_AT = 30.0       # seconds into the round
TO_WIN = 25.0         # seconds of sole control that win the round
RADIUS_SHARE = .14    # zone radius as a share of the arena width (148 units on a normal arena)
RAMP = 60.0           # seconds after opening over which the pull grows to full
# How strongly each role is drawn to the Core (team roles still decide where the rest stand).
ROLE_PULL = dict(Free=1.0, Advance=1.2, Flank=.7, Hold=.6, Escort=.6, Support=.5)
# How much the Core counts while a fighter is busy: withdrawing/reloading, helping a teammate, other.
KIND_WEIGHT = dict(safety=.3, buddy=.5, other=1.0)
SPOT_INSIDE = 170     # destination bonus for a spot inside the zone (at full pull)
SPOT_SLOPE = .45      # ...and penalty per unit outside it
HOLDS_AT = .5         # pull at which an idle fighter heads for / sits in the zone
BEHIND_PUSH = 2.0     # control seconds behind that make an Auto team call Push


def normal(mode):
    return mode if mode in MODES else ELIMINATION


def active(world):
    return getattr(world, 'mode', ELIMINATION) == CORE


def is_open(world):
    return active(world) and world.time >= OPENS_AT


def centre(world):
    return V(world.width/2, world.height/2)


def radius(world):
    return world.width*RADIUS_SHARE


def inside(world, point):
    return (point-centre(world)).length_squared() <= radius(world)**2


def counts(world):
    """Living fighters inside the zone, per team."""
    c, r2 = centre(world), radius(world)**2
    return [sum(f.alive and f.team == t and (f.pos-c).length_squared() <= r2 for f in world.fighters) for t in (0, 1)]


def update(world, dt):
    """One step of control. Returns the team that just reached TO_WIN, else None."""
    if not is_open(world): return None
    world.core_counts = counts(world)
    a, b = world.core_counts
    holder = 0 if a and not b else (1 if b and not a else ('contested' if a and b else None))
    if holder != world.core_holder:
        world.core_holder = holder
        world.core_history.append(dict(t=round(world.time, 2), holder=holder, counts=[a, b]))
    c, r2 = centre(world), radius(world)**2
    for f in world.fighters:
        if f.alive and (f.pos-c).length_squared() <= r2: f.core_time += dt
    if holder in (0, 1):
        world.core_control[holder] += dt
        if world.core_control[holder] >= TO_WIN: return holder
    return None


def time_winner(world):
    """At the time limit: the team with more control, or None when level."""
    a, b = world.core_control
    if abs(a-b) < 1e-9: return None
    return 0 if a > b else 1


def behind(world, team):
    """Behind on the Core: clearly less control, or the other team holding it alone right now."""
    if not is_open(world): return False
    ours, theirs = world.core_control[team], world.core_control[1-team]
    return theirs-ours >= BEHIND_PUSH or (world.core_holder == 1-team and theirs >= ours)


def urgency(world, team):
    """0 before the Core opens; .4 at opening rising to 1 a minute later; more when behind or pushing."""
    if not is_open(world): return 0.0
    value = .4+.6*min(1, (world.time-OPENS_AT)/RAMP)
    gap = world.core_control[1-team]-world.core_control[team]
    if gap > 0: value += min(.5, gap/20)
    if world.core_holder == 1-team: value += .3
    call = world.calls[team]
    if call == 'Push': value += .3
    elif call == 'Fall back': value -= .2
    return max(0.0, value)


def pull(world, f, role):
    return urgency(world, f.team)*ROLE_PULL.get(role, 1.0)


def spot_value(world, target):
    """Positive inside the zone, falling off with distance outside it."""
    miss = (target-centre(world)).length()-radius(world)
    return SPOT_INSIDE if miss <= -8 else -max(0, miss)*SPOT_SLOPE


def preferences(world, f, scores, enemies, role):
    """Intention nudges once the Core matters: get into the zone, and stay and fight there."""
    p = pull(world, f, role)
    if p <= 0: return
    def bump(key, amount):
        if scores.get(key, -100) > -100: scores[key] += amount
    if inside(world, f.pos):
        bump('Engage', 8*p)
        bump('Withdraw', -10*p)
    else:
        bump('Reposition', (35 if not enemies else 12)*p)


def holding(world, f, enemies, danger, mentality, role):
    """Stay on an anchor inside the zone; leave a quiet anchor outside it. Returns True if it changed the reason."""
    if f.intention not in ('Engage', 'Reposition') or pull(world, f, role) < HOLDS_AT: return False
    if inside(world, f.pos):
        if danger <= 3+mentality:
            f.hold_anchor = True
            f.reason = 'Core: holding the zone' if not enemies else 'Core: fighting for the zone; '+f.reason
            return True
    elif not enemies:
        f.hold_anchor = False
        f.reason = 'Core: moving into the zone'
        return True
    return False
