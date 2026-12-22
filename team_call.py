"""v0.30 (Stage 3c) team call: one shared plan per team, Push / Hold / Fall back.

The call compares both teams' strength from what the scoreboard shows (who is alive and how hurt; a
fighter reloading or low on ammo counts for less) and switches by thresholds set by the team's
mentality. It never touches the RNG. Hold is the pre-v0.30 behaviour, and a team whose call is Off
always holds, so random drafts (Off by default) play exactly as before.
"""
import core_mode

CALLS = ('Push', 'Hold', 'Fall back')
COLORS = {'Push': (255, 150, 96), 'Hold': (120, 176, 255), 'Fall back': (160, 170, 186)}
OFF, AUTO = 0, 1
MODES = ('Off', 'Auto')
EVERY = 60            # ticks between call checks (0.5 s at 120 Hz)
MIN_HOLD = 4.0        # seconds a call lasts at least
MARGIN = .10          # the edge must move this far back past a threshold to leave a call
NOT_READY = .7        # a fighter reloading or low on ammo counts this much
# Edge needed per mentality (-1 defensive, 0 balanced, 1 aggressive).
PUSH_AT = {-1: .35, 0: .20, 1: 0.0}
FALL_AT = {-1: -.15, 0: -.25, 1: -.40}
SHIFT = {'Push': .10, 'Fall back': -.10}   # role zones and lanes move by this share of the width


def default_mode(team_preset):
    """Auto for saved teams with at least one role, Off for random drafts and all-Free teams."""
    roles = (team_preset or {}).get('roles') or []
    return AUTO if any(role != 'Free' for role in roles) else OFF


def strength(world, team):
    total = 0.0
    for f in world.fighters:
        if f.team != team or not f.alive: continue
        ready = not (f.reload or f.reload_requested or f.ammo <= f.magazine*.25)
        total += f.health/f.max_health*(1 if ready else NOT_READY)
    return total


def edge(world, team):
    ours, theirs = strength(world, team), strength(world, 1-team)
    top = max(ours, theirs)
    return 0.0 if top <= 0 else (ours-theirs)/top


def explain(world, team):
    """Short why-line, e.g. '2 up, healthier' or 'even numbers, more hurt'."""
    alive = [sum(f.alive and f.team == t for f in world.fighters) for t in (team, 1-team)]
    diff = alive[0]-alive[1]
    numbers = f'{diff} up' if diff > 0 else (f'{-diff} down' if diff < 0 else 'even numbers')
    def health(t, count):
        return sum(f.health/f.max_health for f in world.fighters if f.team == t and f.alive)/max(1, count)
    ours, theirs = health(team, alive[0]), health(1-team, alive[1])
    shape = 'healthier' if ours > theirs+.1 else ('more hurt' if ours < theirs-.1 else 'similar health')
    return numbers+', '+shape


def wanted(current, value, mentality):
    """The call the edge asks for, with a margin so a call does not flicker at its threshold."""
    push, fall = PUSH_AT[mentality], FALL_AT[mentality]
    if value >= push: return 'Push'
    if value <= fall: return 'Fall back'
    if current == 'Push' and value >= push-MARGIN: return 'Push'
    if current == 'Fall back' and value <= fall+MARGIN: return 'Fall back'
    return 'Hold'


def update(world):
    """Called every step; checks each Auto team twice a second."""
    if world.ticks % EVERY or not world.settings.shooting: return
    for team in (0, 1):
        if world.call_mode[team] != AUTO: continue
        current = world.calls[team]
        if world.time-world.call_since[team] < MIN_HOLD: continue
        call = wanted(current, edge(world, team), world.mentalities[team])
        why = explain(world, team)
        # v0.35 Core mode: a team behind on the Core pushes unless it is losing the fight badly.
        if call == 'Hold' and core_mode.behind(world, team): call, why = 'Push', 'behind on the Core'
        if call != current: set_call(world, team, call, why)


def set_mode(world, team, mode):
    """Auto / Off. Switching off returns the team to Hold (today's behaviour) at once."""
    world.call_mode[team] = mode
    if mode == OFF and world.calls[team] != 'Hold': set_call(world, team, 'Hold', 'call switched off')


def set_call(world, team, call, reason):
    world.calls[team] = call
    world.call_since[team] = world.time
    world.call_reason[team] = reason
    world.call_history.append(dict(t=round(world.time, 2), team=team, call=call, reason=reason))


def shift(world, team):
    """Share of the width that role zones, the Advance line and flank lanes move by for this call."""
    calls = getattr(world, 'calls', None)
    return SHIFT.get(calls[team], 0) if calls else 0


def call_of(world, team):
    calls = getattr(world, 'calls', None)
    return calls[team] if calls else 'Hold'
