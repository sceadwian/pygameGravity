"""Local perception, short-lived teammate reports, and persistent intentions."""
from pygame import Vector2 as V
from rifle import clear_line, segment_circle, in_view, fight_point
from abilities import can_heal, shield_ready
from fighter_classes import (HEAL_RANGE, RESTOCK_UNTIL, SNIPER_CLOSE, GRENADE_SAFE, LUNGE_RANGE, MELEE_RANGE, ARC_RANGE,
                             SHOCK_RANGE, SLING_CLOSE, SLINGER_RANGE)
from roles import (lunge_wait, ahead, zone_miss, support_miss, IN_ZONE, active_role, lane_miss, crossfire, CROSSFIRE, STICKY,
                   ADVANCE_AT, advance_miss, on_spot)
from team_call import call_of
import personality as P
import core_mode
import focus

MENTALITIES = ('Defensive', 'Balanced', 'Aggressive')
SPACING = ('Compact', 'Balanced', 'Wide')
SUPPORT = ('Independent', 'Balanced', 'Supportive')
SPACING_DISTANCE = (140, 240, 360)
SIGHT_RANGE = 900
NOTICE_MEMORY = 2.0     # seconds an enemy stays "known" after it was last noticed
UNDER_FIRE = 1.5        # seconds a hit keeps a fighter feeling under fire
SURPRISE_WINDOW = .5    # a hit from an unnoticed shooter may interrupt commitment
# Engage/Reposition swap easily, so hold them long enough for a viewer to read.
MIN_COMMIT = {'Engage': 2.5, 'Reposition': 2.5, 'Withdraw': 2.0, 'Regroup': 2.0, 'Heal teammate': 2.0,
              'Shield teammate': 2.0, 'Restock medkit': 2.0}
SHIELD_SPOT = 45        # where a shielding Tank wants to be: this far from its ward, toward the threats
SHIELD_REACH = 130      # close enough to the ward to raise the shield for it
DEFAULT_COMMIT = .9
SWITCH_MARGIN = 8
# v0.30 team call nudges (Hold adds nothing): intention scores, and preferred fighting range.
CALL_NUDGES = {'Push': {'Engage': 10, 'Withdraw': -8, 'Regroup': -6},
               'Fall back': {'Withdraw': 10, 'Regroup': 12, 'Reload safely': 5, 'Engage': -8}}
CALL_RANGE = {'Push': -60, 'Fall back': 80}
FALL_BACK_WALL = 80   # Fall back: bonus for spots nearer the own wall (at the wall itself)
QUIET_HUNT = 10.0     # v0.61: seconds with no attack from either side before waiting players go hunting
HUNT_OPENING = 20.0   # v0.61: ... but not before this far into the round (the opening approach is left alone)
QUIET_ROLE = 20.0     # v1.13: Hold, Advance and Flank keep to their spot this long before they hunt too
QUIET_WATCH = 8.0     # v0.64: seconds holding with no enemy in sight, while teammates fight out of view, before moving up
SNIPER_RANGE = 880    # v0.38: the distance a Sniper likes to fight from (Balanced; the rifle's is 530)
GRENADIER_RANGE = 450  # v0.39: the Grenadier's (inside its 620 reach, well outside its own blast)
# v0.39: classes that keep their distance: (too close, preferred distance, what the reason line says)
# v0.42: the Slinger too, a little closer than the Grenadier.
RANGED = {'Sniper': (SNIPER_CLOSE, SNIPER_RANGE, 'Sniping'), 'Grenadier': (GRENADE_SAFE, GRENADIER_RANGE, 'Lobbing grenades'),
          'Slinger': (SLING_CLOSE, SLINGER_RANGE, 'Slinging')}


def sight_range(f):
    """How far a fighter can pick out enemies: the Sniper's scope reaches as far as its long rifle."""
    return max(SIGHT_RANGE, f.weapon_range)


def nearly_empty(f):
    """Last rounds of the magazine: 3 for the rifle, 1 for the sidearm. A blade (v0.40) never runs out, and
    an arc cell (v0.41) recharges by itself in about two seconds, so neither sends the fighter off to reload."""
    return f.weapon not in ('Blade', 'Arc') and f.ammo <= max(1, f.magazine//10)


def low_on_ammo(f, mentality):
    # Rifle thresholds (12/9/6 rounds) scaled to the fighter's magazine.
    return f.weapon not in ('Blade', 'Arc') and f.ammo <= (12-3*mentality)*f.magazine/30


def healer_bonus(world, f, target):
    """A wounded fighter values cover within reach of a teammate Healer with medkit left."""
    if f.health > .7*f.max_health: return 0
    for h in world.fighters:
        if (h is not f and h.alive and h.team == f.team and h.fighter_class == 'Healer' and h.heal_pool > 0
                and not h.medkit_restocking
                and (h.pos-target).length() <= HEAL_RANGE*.85 and clear_line(world, target, h.pos)):
            return 90
    return 0


def tank_bonus(world, f, target):
    """A wounded or reloading fighter values cover tucked behind a teammate Tank's shield."""
    tanks = [t for t in world.fighters if t is not f and t.team == f.team and shield_ready(t)
             and (t.pos-target).length() <= 90]
    threats = threat_positions(world, f) if tanks else []
    if not threats: return 0
    centre = sum(threats, V())/len(threats)
    # The Tank must sit between the spot and the threats.
    return 70 if any((t.pos-target).dot(centre-target) > 0 for t in tanks) else 0


def choose_ward(world, f, radio, enemies):
    """Tank's pick: a teammate reloading, badly hurt, or healing under threat; one Tank per ward."""
    if f.fighter_class != 'Tank' or not shield_ready(f): return None
    def needs(p):
        return p.reload or p.reload_requested or p.health/p.max_health < .5 or p.beam_target is not None
    wards = [p for p in radio if needs(p) and (p.known_threats or enemies)
             and not any(q is not f and q.alive and q.support_target is p
                         and q.intention == 'Shield teammate' for q in world.fighters)]
    def value(p):
        return ((50 if p.reload or p.reload_requested else 0)+(1-p.health/p.max_health)*60
                +(40 if p.beam_target is not None else 0)-(p.pos-f.pos).length()*.05
                +(80 if p is f.partner else 0))      # v0.29: an Escort Tank shields its partner first
    return max(wards, key=value, default=None)


def choose_patient(world, f, radio, support):
    """Healer's pick: most hurt, reachable now, under fire, and close; one healer per patient."""
    if f.fighter_class != 'Healer' or f.heal_pool <= 0 or f.medkit_restocking: return None
    injured = [p for p in radio if p.max_health-p.health >= max(25, .15*p.max_health)
               and not any(q is not f and q.alive and q.heal_target is p for q in world.fighters)]
    def urgency(p):
        return ((1-p.health/p.max_health)*100+(25 if can_heal(world, f, p) else 0)
                +(20 if world.time-p.last_hit_time <= UNDER_FIRE else 0)-(p.pos-f.pos).length()*.04
                +(30 if f.role == 'Flank' and p.role == 'Flank' else 0))      # v1.13: its fellow Flanker first
    return max(injured, key=urgency, default=None)


def noticed_recently(world, f, enemy):
    return world.time-f.noticed.get(id(enemy), -99) <= NOTICE_MEMORY


def register_hit(world, victim, attacker):
    """Being shot reveals the shooter's position, even from outside the view cone."""
    if victim.human or attacker.team == victim.team: return
    surprised = not noticed_recently(world, victim, attacker)
    victim.last_hit_time, victim.last_hit_by = world.time, attacker
    victim.noticed[id(attacker)] = world.time
    victim.threat_memory[id(attacker)] = (attacker.pos.copy(), world.time)
    if surprised:
        victim.surprise_hits += 1
        victim.surprised_until = world.time+SURPRISE_WINDOW
    if attacker.alive and attacker not in victim.known_threats and \
            (attacker.pos-victim.pos).length() <= SIGHT_RANGE and clear_line(world, victim.pos, attacker.pos):
        victim.known_threats.append(attacker)
    victim.think_timer = 0  # reassess on the next step instead of up to 0.35s later


def nearby_allies(world, f, radius=350, visible=True):
    return [p for p in world.fighters if p is not f and p.alive and p.team == f.team
            and (p.pos-f.pos).length() <= radius
            and (not visible or clear_line(world, f.pos, p.pos))]


def observe_all(world):
    """Sample everybody before decisions; reports contain positions, not live tracking."""
    for f in world.fighters:
        if not f.alive: continue
        sight = sight_range(f)
        in_sight = [p for p in world.fighters if p.alive and p.team != f.team
                    and (p.pos-f.pos).length() <= sight and clear_line(world, f.pos, p.pos)]
        # Line of sight is not enough: an enemy must be inside the view cone, very close,
        # or noticed recently (seen earlier or revealed by being shot).
        for p in in_sight:
            if in_view(f, p): f.noticed[id(p)] = world.time
        f.noticed = {k: t for k, t in f.noticed.items() if world.time-t <= NOTICE_MEMORY}
        f.known_threats = [p for p in in_sight if noticed_recently(world, f, p)]
        f.direct_contacts = {id(p): (p.pos.copy(), world.time) for p in f.known_threats}
        f.local_allies = nearby_allies(world, f)
        f.radio_allies = nearby_allies(world, f, 600, visible=False)
        # Exposure stays a measurement of real danger, whether or not the fighter noticed it.
        f.exposed = any((p.pos-f.pos).length() <= 760 for p in in_sight)
        f.isolated = not f.local_allies
    for f in world.fighters:
        if not f.alive: continue
        f.threat_memory = {k: v for k, v in f.threat_memory.items() if world.time-v[1] <= 2}
        f.threat_memory.update(f.direct_contacts)
        if world.support[f.team] > 0:
            for ally in f.radio_allies: f.threat_memory.update(ally.direct_contacts)


def threat_positions(world, f):
    positions = [pos for pos, seen in f.threat_memory.values() if world.time-seen <= 2]
    return positions or [p.pos for p in f.known_threats if p.alive]


def assess(world, f, dt, observed=False):
    if f.human or not world.settings.shooting:
        f.hold_anchor = False
        f.support_target = None
        f.reload_waiting = False
        f.reload_wait_since = None
        f.regroup_pending, f.regroup_contact = False, 0
        if not world.settings.shooting: f.known_threats = []
        f.intention, f.reason = (('Manual', 'Player controls movement and firing') if f.human else
                                 ('Traverse', 'Movement-only crossing exercise'))
        return
    f.think_timer -= dt
    if f.think_timer > 0: return
    f.think_timer = .35
    if not observed: observe_all(world)
    enemies = [p for p in f.known_threats if p.alive]
    if enemies: f.last_contact = world.time
    allies = [p for p in f.local_allies if p.alive]
    radio = [p for p in f.radio_allies if p.alive]
    danger = len(enemies)
    close = min(((p.pos-f.pos).length() for p in enemies), default=9999)
    ready = [p for p in allies if not nearly_empty(p) and not p.reload and not p.reload_requested]
    health = f.health/f.max_health
    mentality = world.mentalities[f.team]
    support = world.support[f.team]
    role = active_role(f)
    low_ammo = low_on_ammo(f, mentality)
    empty = nearly_empty(f)
    surplus = max(0, danger-len(ready)-1)
    under_fire = world.time-f.last_hit_time <= UNDER_FIRE
    surprised = world.time <= f.surprised_until
    shooter = f.last_hit_by if under_fire else None
    shooter_seen = shooter is not None and shooter in enemies
    f.fire_lane_blocked = any(segment_circle(f.pos, enemy.pos, ally.pos, 18) is not None
                              for enemy in enemies for ally in allies)
    candidates = [p for p in radio if (p.reload or p.reload_requested or p.health/p.max_health < .45)
                  and (p.known_threats or enemies)
                  and not any(q is not f and q.alive and q.support_target is p
                              and q.intention == 'Cover teammate' for q in world.fighters)]
    buddy = max(candidates, key=lambda p: (60 if p.reload or p.reload_requested else 0)
                +(1-p.health/p.max_health)*40-(p.pos-f.pos).length()*.03
                +(80 if role == 'Escort' and p is f.partner else 0), default=None)
    waiting = bool(support and low_ammo and not empty and not f.reload and health >= .2
                   and danger and any(p.reload or p.reload_requested for p in allies))
    if waiting and f.reload_wait_since is None: f.reload_wait_since = world.time
    if not waiting: f.reload_wait_since = None
    f.reload_waiting = waiting and world.time-f.reload_wait_since < 2.5
    scores = {
        'Engage': 25+15*mentality+12*f.aggression+(18 if close < 650 else 0),
        # Shot by someone out of sight: move to a better position rather than stand still.
        'Reposition': (40 if not enemies else 20+10*surplus)+(45 if f.fire_lane_blocked else 0)
                      +(25 if under_fire and not shooter_seen else 0),
        'Reload safely': 100 if f.reload else (75+10*(1-mentality) if low_ammo else -100),
        'Withdraw': (1-health)*95+10*max(0, danger-len(allies))-15*mentality-20+(15 if under_fire else 0),
        'Regroup': 55+22*surplus+(20 if f.isolated else 0)+5*support-15*mentality
                   if radio and support and (surplus or (f.isolated and danger)) else -100,
        'Cover teammate': 55+25*support+15*f.judgment-10*f.aggression
                          if buddy and support and not empty and not f.reload and health >= .35 else -100,
    }
    patient = choose_patient(world, f, radio, support) if health >= .25 else None
    if f.fighter_class in RANGED: ranged_preferences(world, f, scores, enemies, close)
    if f.fighter_class == 'Melee': melee_preferences(world, f, scores, enemies, close)
    if f.fighter_class == 'Shock': shock_preferences(world, f, scores, enemies, close)
    if f.fighter_class == 'Healer':
        # The sidearm is weak: a Healer prefers healing to trading shots.
        scores['Engage'] -= 15
        scores['Heal teammate'] = (60+70*(1-patient.health/patient.max_health)+10*support+10*f.judgment
                                   if patient else -100)
        # v0.22.1: an emptied medkit is worth more than wandering: settle in cover and let it refill.
        scores['Restock medkit'] = 90+10*f.judgment if f.medkit_restocking else -100
    ward = None
    if f.fighter_class == 'Tank':
        ward = choose_ward(world, f, radio, enemies) if health >= .3 else None
        # Keep shielding the current ward even while the shield recharges, so the Tank does not drift off.
        if ward is None and f.intention == 'Shield teammate' and f.support_target in radio and \
                f.support_target.alive and f.shield_lockout <= 0 and health >= .3 and \
                (f.support_target.reload or f.support_target.health/f.support_target.max_health < .5):
            ward = f.support_target
        scores['Shield teammate'] = (70+15*support+10*f.judgment+(1-ward.health/ward.max_health)*30
                                     if ward else -100)
        # The shield is the Tank's defence: it stands its ground a little longer than others.
        if shield_ready(f): scores['Withdraw'] -= 15
    if role != 'Free': role_preferences(world, f, scores, enemies, role, buddy, ward)
    core = core_mode.is_open(world)   # v0.35: only in Core mode, once the zone is open
    if core: core_mode.preferences(world, f, scores, enemies, role)
    call = call_of(world, f.team)
    nudges = CALL_NUDGES.get(call, {})
    for key, amount in nudges.items():
        if scores.get(key, -100) > -100: scores[key] += amount
    # Breaking line of sight is the point of withdrawing; a remembered threat keeps it valid.
    remembered = any(world.time-seen <= NOTICE_MEMORY for _, seen in f.threat_memory.values())
    if health > .6 or not (enemies or remembered): scores['Withdraw'] = -100
    if f.reload or empty: scores['Reload safely'] = 140
    if low_ammo and not f.reload_waiting: scores['Cover teammate'] = -100
    if f.reload_waiting:
        scores['Reload safely'] = -100
        scores['Cover teammate'] = 125
        buddy = next(p for p in allies if p.reload or p.reload_requested)
    choice = max(scores, key=scores.get)
    emergency = empty or (health < .2 and danger > 0) or bool(f.reload) or surprised
    if health < .2 and danger and not empty and not f.reload: choice = 'Withdraw'
    # v0.32: a cornered fighter with low discipline and composure may panic (the only time it ignores
    # its orders): charge the nearest enemy, or bolt into the open.
    panic = P.desperation(world, f, health, enemies, close) if not (f.reload or empty) else ''
    if panic:
        choice = 'Engage' if panic == 'charge' else 'Withdraw'
        emergency = True
    current = scores.get(f.intention, -999)
    held = world.time-f.intent_since
    # A finished patient frees the Healer at once instead of holding a pointless commitment.
    healed_out = f.intention in ('Heal teammate', 'Shield teammate', 'Restock medkit') and current < 0
    base_commit = MIN_COMMIT.get(f.intention, DEFAULT_COMMIT)
    commit, margin = P.commit_time(world, f, base_commit), P.switch_margin(world, f, SWITCH_MARGIN)
    def switching(wait, need):
        return choice != f.intention and (emergency or healed_out or held > wait) and (
            emergency or scores[choice] > current+need or current < 0)
    if switching(commit, margin):
        average_would = switching(base_commit, SWITCH_MARGIN)
        f.intention, f.intent_since = choice, world.time
        f.tactical['switches'] += 1
        f.call_swayed = bool(nudges) and max(scores, key=lambda k: scores[k]-nudges.get(k, 0)) != choice
        f.trait_note = '' if emergency else (P.aggression_note(world, f, scores, choice)
                                             or ('' if average_would else 'Impatient'))
        f.planned_route = []
        if choice == 'Regroup' and f.isolated: f.regroup_pending = True
    elif world.personality and switching(base_commit, SWITCH_MARGIN) and f.trait_note != 'Patient':
        # An average fighter would have changed plan by now; this one keeps it a little longer.
        f.trait_note = 'Patient'
        f.tactical['patient_holds'] += 1
    if f.fighter_class == 'Healer':
        # The beam works during most intentions (even reloading); not while fleeing or at point-blank range.
        busy = f.intention == 'Withdraw' or (f.intention == 'Engage' and close < 220)
        f.heal_target = None if busy else patient
    f.support_target = buddy if f.intention == 'Cover teammate' else (
        patient if f.intention == 'Heal teammate' else (ward if f.intention == 'Shield teammate' else None))
    f.regroup_target = ((f.partner if role == 'Escort' and f.partner in radio else
                         min(radio, key=lambda p: (p.pos-f.pos).length(), default=None))
                        if f.intention == 'Regroup' else None)
    if f.intention == 'Reload safely':
        f.reason = f'{f.ammo} rounds; '+('reloading' if f.reload else ('seeking covered anchor' if danger else 'safe to reload'))
        delay_expired = f.reload_wait_since is not None and world.time-f.reload_wait_since >= 2.5
        if f.ammo < f.magazine and not f.reload and not f.reload_waiting and (not danger or empty or world.time-f.intent_since > 3 or delay_expired):
            f.reload_requested = True
            if danger and f.ammo: f.reason = 'No safe anchor reached; committing to reload'
    elif f.intention == 'Withdraw':
        f.reason = f'{health:.0%} health; {danger} threats, {len(ready)} ready allies; seek cover'
    elif f.intention == 'Cover teammate':
        f.reason = ('Covering '+buddy.short_name+(' during reload' if buddy.reload or buddy.reload_requested else ' under pressure')) if buddy else 'Partner no longer needs cover; reassessing'
        if f.reload_waiting: f.reason += '; delaying own reload briefly'
    elif f.intention == 'Regroup':
        f.reason = f'{danger} threats vs {1+len(ready)} ready locally; rejoin '+(f.regroup_target.short_name if f.regroup_target else 'teammates')
    elif f.intention == 'Heal teammate':
        if patient:
            missing = patient.max_health-patient.health
            f.reason = (('Healing ' if can_heal(world, f, patient) else 'Moving to heal ')+patient.short_name
                        +f' ({missing:.0f} HP missing); medkit {f.heal_pool:.0f}')
        else:
            f.reason = 'No one needs healing; reassessing'
        # Reload the sidearm while the beam works.
        if low_ammo and not f.reload and f.ammo < f.magazine: f.reload_requested = True
    elif f.intention == 'Shield teammate':
        if ward:
            why = 'reloading' if ward.reload or ward.reload_requested else (
                'healing' if ward.beam_target is not None else f'at {ward.health/ward.max_health:.0%} health')
            f.reason = (('Shielding ' if (ward.pos-f.pos).length() <= SHIELD_REACH else 'Moving to shield ')
                        +f'{ward.short_name} ({why}); shield {f.shield_hp:.0f}')
        else:
            f.reason = 'No one needs shielding; reassessing'
    elif f.intention == 'Restock medkit':
        goal = RESTOCK_UNTIL*f.heal_pool_max
        if f.state == 'anchored' and not f.exposed and not under_fire:
            f.reason = f'Medkit {f.heal_pool:.0f}/{goal:.0f}; holding still in cover to restock faster'
        else:
            f.reason = f'Medkit {f.heal_pool:.0f}/{goal:.0f}; '+('exposed, finding cover to restock' if f.exposed or under_fire
                                                                 else 'landing to restock')
        if low_ammo and not f.reload and f.ammo < f.magazine: f.reload_requested = True
    elif f.intention == 'Engage':
        f.reason = f'Target {close:.0f} units away; {len(ready)} ready allies nearby' if enemies else 'Lost sight of target; reassessing'
    else:
        f.reason = 'Find a firing angle around teammate' if f.fire_lane_blocked else ('Seek a useful firing anchor' if not danger else f'Exposed to {danger} enemies; find a better angle')
    if surprised and shooter:
        f.reason = f'Hit by unseen {shooter.short_name}; '+f.reason
    elif under_fire and shooter and not shooter_seen:
        f.reason = f'Shot by {shooter.short_name}, now out of sight; '+f.reason
    if f.heal_target and f.intention != 'Heal teammate' and can_heal(world, f, f.heal_target):
        f.reason += f'; beaming {f.heal_target.short_name}'
    f.hold_anchor = (f.intention == 'Reload safely' and not danger) or (
        f.intention == 'Engage' and close < 650 and danger <= 1+mentality and not f.fire_lane_blocked)
    if f.intention == 'Cover teammate':
        f.hold_anchor = bool(buddy and (buddy.pos-f.pos).length() < 400 and enemies and not f.fire_lane_blocked
                             and health >= .35 and danger <= 2+len(ready))
    if f.intention == 'Heal teammate':
        f.hold_anchor = bool(patient and can_heal(world, f, patient))
    if f.intention == 'Restock medkit':
        # Stay put while hidden and not being hit; move only to get out of sight.
        f.hold_anchor = not f.exposed and not under_fire
    if support and f.intention == 'Engage' and enemies and health > .35 and not empty:
        if allies and all(p.state == 'drifting' or p.reload for p in allies): f.hold_anchor = True
    if f.fighter_class in RANGED: ranged_holding(world, f, enemies, danger, close, mentality)
    if f.fighter_class == 'Melee': melee_holding(world, f, enemies, close)
    if f.fighter_class == 'Shock': shock_holding(world, f, enemies, danger, close, mentality)
    if role != 'Free': role_holding(world, f, enemies, danger, close, health, mentality, role)
    if core: core_mode.holding(world, f, enemies, danger, mentality, role)
    watching(world, f, enemies)
    if hunting(world, f) and not enemies and f.intention in ('Engage', 'Reposition'):
        # v0.61: nobody has attacked for a while; stop waiting (Hold zone, Support, lanes) and search.
        f.hold_anchor = False
        f.reason = f'No contact for {QUIET_HUNT:.0f} s: hunting'
    if f.fighter_class == 'Tank':
        tank_shield(world, f, enemies, ward, health, danger, under_fire)
    f.reason = P.reason_prefix(f)+f.reason
    if f.call_swayed and call != 'Hold': f.reason = call+' call: '+f.reason
    if role != 'Free': f.reason = role+': '+f.reason
    elif f.role == 'Escort': f.reason = 'Escort: partner down; '+f.reason
    if panic:
        # Panic drops the plan: no anchor, no role, no call. Shown plainly so the viewer can tell.
        f.hold_anchor = panic == 'charge' and close < 160
        target = min(enemies, key=lambda p: (p.pos-f.pos).length_squared(), default=None)
        f.reason = (f'Desperate at {health:.0%}: '+(f'charging {target.short_name}' if panic == 'charge' and target
                    else 'charging blindly' if panic == 'charge' else f'bolting into the open away from {danger} threats'))


def watching(world, f, enemies):
    """v0.64: a fighter holding its spot (zone, lane, escort, support, Core) with no enemy in sight for
    QUIET_WATCH seconds, while teammates fight somewhere it cannot see, moves to another spot its role
    allows that is closer to the fight and has a view of it. Orders still decide where it may go."""
    if f.watch_point is not None:
        if f.launches != f.watch_launches or enemies or f.intention not in ('Engage', 'Reposition'):
            f.watch_point = None                 # moved (or the fight came to it): done
        else:
            f.hold_anchor = False                # still waiting for the push-off
            f.reason = 'Fight out of view: moving up to see it'
            return
    if (enemies or not f.hold_anchor or f.state != 'anchored' or f.intention not in ('Engage', 'Reposition')
            or world.time-f.last_contact < QUIET_WATCH or world.time-f.watch_moved < QUIET_WATCH): return
    spot = fight_point(world, f)
    if spot is None or clear_line(world, f.pos, spot): return
    f.watch_point, f.watch_launches, f.watch_moved = spot, f.launches, world.time
    f.hold_anchor = False
    f.reason = 'Fight out of view: moving up to see it'


def watch_bonus(world, f, target):
    """v0.64: while moving up, spots with a view of the fight, and nearer to it, are better."""
    if f.watch_point is None: return 0
    near = 1-min((f.watch_point-target).length(), 1500)/1500
    return (30 if clear_line(world, target, f.watch_point) else 0)+20*near


def hunting(world, f=None):
    """v0.61: true after QUIET_HUNT seconds in which nobody on either side fired, lunged or struck
    (from HUNT_OPENING seconds into the round on). An Escort with a living partner keeps escorting: it
    follows its partner, who hunts."""
    if f is not None and active_role(f) == 'Escort': return False
    quiet = QUIET_ROLE if f is not None and f.role in STICKY else QUIET_HUNT
    return world.settings.shooting and world.time >= HUNT_OPENING and world.time-world.last_attack >= quiet


def ranged_preferences(world, f, scores, enemies, close):
    """v0.38 Sniper, v0.39 Grenadier: fight from range. A target inside the weapon's reach (but not too
    close) makes engaging attractive; an enemy closing in makes moving back to range the better plan."""
    too_close = RANGED[f.fighter_class][0]
    if scores['Engage'] > -100:
        scores['Engage'] += -18*(close < 650)+(18 if too_close <= close < f.weapon_range else 0)
    if enemies and close < too_close:
        scores['Engage'] -= 20
        scores['Reposition'] += 35


def ranged_holding(world, f, enemies, danger, close, mentality):
    """Stay on the anchor while a target is in reach, the lane is clear and the enemy is not too close."""
    if f.intention not in ('Engage', 'Reposition'): return
    too_close, _, doing = RANGED[f.fighter_class]
    if enemies and close < too_close:
        f.hold_anchor = False
        f.reason = f'Enemy {close:.0f} units away: too close, moving back to range'
    elif f.intention == 'Engage' and enemies and close < f.weapon_range:
        f.hold_anchor = not f.fire_lane_blocked and danger <= 2+mentality
        if f.hold_anchor: f.reason = f'{doing} from {close:.0f} units; {danger} in sight'


def melee_preferences(world, f, scores, enemies, close):
    """v0.40 Melee: no gun, so a blocked firing lane means nothing and covering fire is not possible;
    an enemy within reach of a lunge or two makes engaging attractive."""
    if f.fire_lane_blocked: scores['Reposition'] -= 45
    if scores['Cover teammate'] > -100: scores['Cover teammate'] -= 25
    if scores['Engage'] > -100 and enemies and close < 2*LUNGE_RANGE: scores['Engage'] += 12


def melee_holding(world, f, enemies, close):
    """Wait on the anchor for the next lunge when an enemy is in reach; otherwise keep moving in."""
    if f.intention != 'Engage': return
    if enemies and close <= LUNGE_RANGE:
        f.hold_anchor = True
        f.reason = (f'Enemy {close:.0f} units away; next lunge in {lunge_wait(f):.1f}s' if f.lunge_timer > 0
                    else f'Enemy {close:.0f} units away; waiting for a clear line to lunge')
    else:
        f.hold_anchor = False
        f.reason = f'Closing in: target {close:.0f} units away' if enemies else 'Hunting for a target'


def shock_preferences(world, f, scores, enemies, close):
    """v0.41 Shock: a short arc, so an enemy within a hop or two makes engaging attractive."""
    if scores['Engage'] > -100 and enemies and close < 2*ARC_RANGE: scores['Engage'] += 10


def shock_holding(world, f, enemies, danger, close, mentality):
    """Stay on the anchor and arc while an enemy is in reach; otherwise keep closing in (the general rule
    would hold at 650, far outside the arc's reach)."""
    if f.intention != 'Engage': return
    if enemies and close <= ARC_RANGE:
        f.hold_anchor = not f.fire_lane_blocked and danger <= 2+mentality
        if f.hold_anchor: f.reason = f'Arcing from {close:.0f} units; {danger} in sight'
    elif enemies:
        f.hold_anchor = False
        f.reason = f'Closing to arc range: target {close:.0f} units away'


def escort_gap(world, f):
    """How far an Escort stays from its partner: the team's spacing, at most 300 units."""
    return min(300, SPACING_DISTANCE[world.spacing[f.team]])


def lane_name(f):
    return 'top' if f.lane < 0 else 'bottom'


BADLY_HURT = .4      # v1.13: Hold, Advance and Flank withdraw below this share of their health
HELP_NEAR = 350      # ... and leave their spot for a teammate in trouble this close


def role_preferences(world, f, scores, enemies, role, buddy=None, ward=None):
    """v0.28 roles shift what a fighter prefers. Options that are not possible (-100) stay impossible."""
    def bump(key, amount):
        if scores.get(key, -100) > -100: scores[key] += amount
    if role in STICKY:
        # v1.13: on the spot, fight from it; off it, go back first. Only three things may pull it away: being
        # badly hurt, a reload, and a teammate in trouble close by.
        home = on_spot(world, f)
        near = min(((p.pos-f.pos).length() for p in enemies), default=9999)
        busy = role == 'Advance' and near <= CLOSE_FIGHT
        bump('Engage', 12 if home or busy else -10)
        if not home and not busy: bump('Reposition', 40 if not enemies else 25)
        if f.health > BADLY_HURT*f.max_health: scores['Withdraw'] = -100
        bump('Regroup', -60)
        if buddy is not None and (buddy.pos-f.pos).length() > HELP_NEAR: scores['Cover teammate'] = -100
        else: bump('Cover teammate', -10)
        if ward is not None and (ward.pos-f.pos).length() > HELP_NEAR: scores['Shield teammate'] = -100
    elif role == 'Escort':
        far = (f.partner.pos-f.pos).length() > max(420, 2*escort_gap(world, f))
        bump('Cover teammate', 10)
        bump('Regroup', 10)
        if far:
            bump('Reposition', 30 if not enemies else 12)
            bump('Engage', -6)
    elif role == 'Support':
        bump('Engage', -10)
        for key in ('Cover teammate', 'Heal teammate', 'Shield teammate'): bump(key, 15)
        bump('Regroup', 10)


PLACE = dict(Hold='home zone', Advance='forward line')
CLOSE_FIGHT = 420     # an Advance on the way up stops to fight an enemy this close
SPOT_REACH = {'Shock': ARC_RANGE, 'Melee': LUNGE_RANGE}    # these must get this close before standing still helps


def sticky_holding(world, f, enemies, danger, close, mentality, role):
    """v1.13: whether a fighter on Hold, Advance or Flank stays on its anchor. On its spot it stands and fights as
    long as something is in reach; off its spot it moves on toward it. Moving within the spot stays possible."""
    place = PLACE.get(role) or lane_name(f)+' lane'
    home = on_spot(world, f)
    if f.intention == 'Reload safely':
        if home and (not f.exposed or danger <= 1): f.hold_anchor = True       # no need to leave
        return
    if f.intention not in ('Engage', 'Reposition'): return
    if not home:
        if (role == 'Advance' and enemies and close <= min(CLOSE_FIGHT, SPOT_REACH.get(f.fighter_class, CLOSE_FIGHT))
                and f.intention == 'Engage' and not f.fire_lane_blocked and danger <= 2+mentality):
            f.hold_anchor = True
            f.reason = f'Fighting at close range on the way up: target {close:.0f} units away'
            return
        lunge = f.fighter_class == 'Melee' and enemies and close <= LUNGE_RANGE and f.intention == 'Engage'
        f.hold_anchor = bool(lunge)
        if not lunge: f.reason = ('Heading back to' if f.been_home else 'Moving to')+' the '+place+(', firing on the way' if enemies else '')
        return
    f.been_home = True
    if not enemies:
        # An Advance on its line keeps looking for the fight; the others watch.
        f.hold_anchor = role != 'Advance' or f.fighter_class in ('Sniper', 'Healer')
        f.reason = f'On the {place}, '+('watching for threats' if f.hold_anchor else 'pressing on')
        return
    crowded = f.fighter_class in RANGED and close < RANGED[f.fighter_class][0]
    f.hold_anchor = (not f.fire_lane_blocked and not crowded and danger <= 3+mentality
                     and close <= SPOT_REACH.get(f.fighter_class, f.weapon_range))
    if f.hold_anchor: f.reason = f'Fighting from the {place}: target {close:.0f} units away'
    if role == 'Flank':
        allies = [p for p in f.radio_allies if p.alive]
        target = min(enemies, key=lambda p: (p.pos-f.pos).length_squared())
        if crossfire(f, f.pos, [target.pos], allies)*90 >= CROSSFIRE:
            f.reason = 'Crossfire on '+target.short_name+'; '+f.reason


def role_holding(world, f, enemies, danger, close, health, mentality, role):
    """Whether the role wants this fighter to stay on its anchor, and a clearer reason when idle."""
    if role in STICKY: sticky_holding(world, f, enemies, danger, close, mentality, role)
    elif role == 'Escort':
        if f.intention in ('Engage', 'Reposition'):
            gap, desired = (f.partner.pos-f.pos).length(), escort_gap(world, f)
            name = f.partner.short_name
            if gap > max(420, 2*desired):
                f.hold_anchor = False
                f.reason = 'Catching up with '+name
            elif not enemies:
                f.hold_anchor = gap <= desired*1.5
                f.reason = ('Guarding ' if f.hold_anchor else 'Moving to ')+name
    elif role == 'Support':
        if f.intention in ('Engage', 'Reposition') and not enemies:
            behind = support_miss(world, f, f.pos) <= 0
            f.hold_anchor = behind and any((p.pos-f.pos).length() < 420 for p in f.radio_allies if p.alive)
            f.reason = 'Behind the front line, near teammates' if f.hold_anchor else 'Following the team from behind'


ROLE_WEIGHT = {   # how much the role's position preference counts during each kind of intention
    'safety': dict(Hold=.6, Advance=.2, Flank=.4, Escort=.8, Support=1.2),   # withdrawing: cover first
    'reload': dict(Hold=1.6, Advance=1.2, Flank=1.6, Escort=.8, Support=1.2),   # v1.13: reload in cover nearby
    'buddy': dict(Hold=1.2, Advance=.8, Flank=1.2, Escort=.6, Support=1.2),   # covering, healing, shielding, regrouping
    'other': dict(Hold=3, Advance=2, Flank=3, Escort=1.6, Support=1.5),      # v1.13: 1.8 / 1 / 1.2 before
}


CROSSFIRE_PULL = {'Sniper': 75, 'Grenadier': 75, 'Slinger': 75}   # v1.13: these work the angle; others 50


def long_view(world, f, target):
    """v1.13: a Hold Sniper likes the spot in its zone that sees furthest toward the enemy (0 to 30)."""
    if zone_miss(world, f, target) > IN_ZONE: return 0
    forward = V(1 if f.team == 0 else -1, 0)
    return 30*sum(min(1200, world.ray_surface(target, forward.rotate(a))[1]) for a in (-20, 0, 20))/3600


def role_position(world, f, target, threats=None, role=None):
    """Positive is better: Hold stays in its zone, Advance gains ground, Flank keeps its lane and looks
    for crossfire, Escort stays at spacing distance from its partner, Support stays behind the front."""
    role = role or active_role(f)
    if role == 'Hold':
        miss = zone_miss(world, f, target)
        return -miss+(40 if miss <= IN_ZONE else 0)+(long_view(world, f, target) if f.fighter_class == 'Sniper' else 0)
    if role == 'Flank':
        miss = lane_miss(world, f, target)
        allies = [p for p in f.radio_allies if p.alive]
        return -miss+(40 if miss <= IN_ZONE else 0)+CROSSFIRE_PULL.get(f.fighter_class, 50)*crossfire(f, target, threats, allies)
    if role == 'Escort':
        off = abs((f.partner.pos-target).length()-escort_gap(world, f))
        return -off+(40 if off < 60 else 0)
    if role == 'Advance':
        # Further forward is better, up to the advance line (not onto the enemy wall).
        # v0.30: Push moves the line up; Fall back stops Advance at the middle. v1.13: by the unit, as Hold and Flank.
        return -.6*advance_miss(world, f, target)
    if role == 'Support': return -support_miss(world, f, target)
    return 0


def tank_shield(world, f, enemies, ward, health, danger, under_fire):
    """Raise the shield mainly to protect a teammate; for itself only when badly hurt under fire,
    or while reloading (the rifle is idle then anyway). Otherwise lower it so the rifle can work.
    v0.20.1: the shield drops as soon as no enemy is in sight (remembered threats no longer keep
    it up), and self-protection needs low health, so Tanks spend more time shooting."""
    pressed = under_fire or world.time-f.shield_hit_time <= UNDER_FIRE
    in_place = ward is not None and (ward.pos-f.pos).length() <= SHIELD_REACH
    reasons = []
    if f.intention == 'Shield teammate' and in_place and enemies: reasons.append('covering '+ward.short_name)
    if pressed and enemies and health < .35: reasons.append('under heavy fire')
    if f.reload and enemies: reasons.append('reloading behind it')
    # v1.13: a Tank on Hold blocks for its zone when shot at; one on Advance leads the way up behind its shield.
    if f.role == 'Hold' and pressed and enemies and on_spot(world, f): reasons.append('blocking for the zone')
    if f.role == 'Advance' and enemies and f.intention in ('Engage', 'Reposition') and not on_spot(world, f):
        reasons.append('leading the way')
    f.shield_wanted = bool(reasons) and (f.shield_raise > 0 or shield_ready(f))
    if f.intention == 'Shield teammate':
        f.hold_anchor = in_place
    if f.shield_wanted: f.reason += '; shield up, '+reasons[0]


def destination_score(world, f, target, distance):
    score = _role_destination(world, f, target, distance)
    if f.desperate or not core_mode.is_open(world): return score
    # v0.35 Core mode: spots inside the zone gain value as the round goes on.
    role = active_role(f)
    kind = ('safety' if f.intention in ('Withdraw', 'Reload safely', 'Restock medkit') else
            'buddy' if f.intention in ('Cover teammate', 'Heal teammate', 'Shield teammate', 'Regroup') else 'other')
    core = core_mode.spot_value(world, target)*core_mode.pull(world, f, role)*core_mode.KIND_WEIGHT[kind]
    if score is None:
        travel = distance/max(100, world.settings.power*f.launch_multiplier)
        allies = [p for p in f.radio_allies if p.alive]
        near = min(((p.pos-target).length() for p in allies), default=None)
        spacing = -abs(near-SPACING_DISTANCE[world.spacing[f.team]])*.3 if near is not None else 0
        score = spacing-travel*20+watch_bonus(world, f, target)
    return score+core


def _role_destination(world, f, target, distance):
    threats = threat_positions(world, f)
    buddy = (f.support_target if f.intention in ('Cover teammate', 'Heal teammate', 'Shield teammate')
             else f.regroup_target)
    role = active_role(f)
    role = role if role != 'Free' and not f.desperate else None
    if f.desperate and threats:
        nearest = min((p-target).length() for p in threats)
        travel = distance/max(100, world.settings.power*f.launch_multiplier)
        if f.desperate == 'charge': return -abs(nearest-120)*.8-travel*10
        return min(nearest, 1200)*.8-travel*12   # as far as possible, cover or not
    if not threats and buddy is None:
        if role is None or hunting(world, f): return None    # v0.61: hunting roams the arena like a Free player
        # v0.28: nothing seen yet. Holders head for their zone, Advance moves up, Support follows behind.
        travel = distance/max(100, world.settings.power*f.launch_multiplier)
        allies = [p for p in f.radio_allies if p.alive]
        near = min(((p.pos-target).length() for p in allies), default=None)
        spacing = -abs(near-SPACING_DISTANCE[world.spacing[f.team]])*.3 if near is not None else 0
        return (role_position(world, f, target, None, role)*ROLE_WEIGHT['other'][role]+spacing-travel*20
                +watch_bonus(world, f, target))
    if role:
        kind = ('reload' if f.intention in ('Reload safely', 'Restock medkit') and role in STICKY else
                'safety' if f.intention in ('Withdraw', 'Reload safely', 'Restock medkit') else
                'buddy' if buddy is not None else 'other')
        extra = role_position(world, f, target, threats, role)*ROLE_WEIGHT[kind][role]
        return _destination(world, f, target, distance, threats, buddy)+extra
    return _destination(world, f, target, distance, threats, buddy)


def _destination(world, f, target, distance, threats, buddy):
    exposed = sum(clear_line(world, target, p) for p in threats)
    nearest = min(((p-target).length() for p in threats), default=900)
    travel = distance/max(100, world.settings.power*f.launch_multiplier)
    mentality = world.mentalities[f.team]
    allies = [p for p in f.radio_allies if p.alive]
    spacing = 0
    if allies:
        separation = min((p.pos-target).length() for p in allies)
        spacing = -abs(separation-SPACING_DISTANCE[world.spacing[f.team]])*.22
        if separation < 55: spacing -= 160
    if f.intention in ('Withdraw', 'Reload safely', 'Restock medkit'):
        return (-exposed*550+min(nearest, 900)*.35-travel*40+spacing+healer_bonus(world, f, target)
                +tank_bonus(world, f, target))
    if buddy and buddy.alive:
        gap = (buddy.pos-target).length()
        if f.intention == 'Heal teammate':
            # Sit back inside beam range with a clear line to the patient, out of enemy sight.
            in_reach = gap <= HEAL_RANGE*.9 and clear_line(world, target, buddy.pos)
            return -abs(gap-HEAL_RANGE*.6)+(160 if in_reach else -200)-exposed*170-travel*25
        if f.intention == 'Shield teammate':
            # Stand just in front of the ward, on the side the threats are on; being seen is the job.
            centre = sum(threats, V())/len(threats) if threats else buddy.pos
            toward = centre-buddy.pos
            spot = buddy.pos+(toward.normalize()*SHIELD_SPOT if toward.length_squared() else V())
            return -(target-spot).length()*1.3+(60 if clear_line(world, target, buddy.pos) else -150)-travel*25
        desired = min(300, SPACING_DISTANCE[world.spacing[f.team]])
        connection = 100 if clear_line(world, target, buddy.pos) else -200
        if f.intention == 'Regroup': return -abs(gap-desired)*1.4+connection-exposed*150-travel*25
        return -abs(gap-desired)*.8+connection+(100 if exposed else -130)-max(0, exposed-1)*170-travel*20
    call = call_of(world, f.team)
    back = FALL_BACK_WALL*(1-ahead(world, f.team, target)/world.width) if call == 'Fall back' else 0
    if f.fighter_class == 'Melee':
        # v0.40: land close (a lunge away) and seen by one enemy at most, ideally from cover.
        preferred = MELEE_RANGE-40*mentality-(60 if f.role == 'Advance' else 0)+CALL_RANGE.get(call, 0)
        spacing += focus.spot_bonus(world, f, target)      # v1.13
        sight = 40 if exposed == 1 else (-60 if not exposed else 0)
        return sight-max(0, exposed-1)*140-abs(nearest-preferred)*.7-travel*15+spacing+back
    base = RANGED[f.fighter_class][1] if f.fighter_class in RANGED else 530
    # v1.13: a Sniper or Grenadier on Advance moves up but keeps its range.
    closer = 120 if f.role == 'Advance' and f.fighter_class not in ADVANCE_AT else 0
    preferred = base-110*mentality-closer+CALL_RANGE.get(call, 0)
    spacing += focus.spot_bonus(world, f, target)
    if f.fighter_class == 'Shock':     # v0.41: inside the arc's reach, not as far forward as a Melee
        preferred = SHOCK_RANGE-30*mentality-(80 if f.role == 'Advance' else 0)+CALL_RANGE.get(call, 0)*.5
    blocked = any(segment_circle(target, p, ally.pos, 22) is not None for p in threats for ally in allies)
    # v0.38: a Sniper wants one clear line, not to be seen from everywhere.
    crowd = max(0, exposed-1)*80 if f.fighter_class == 'Sniper' else 0
    return ((80 if exposed else -120)-abs(nearest-preferred)*.55-exposed*(100-35*mentality)
            -travel*20+spacing-(180 if blocked else 0)+back-crowd)
