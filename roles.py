"""Stage 3 team roles (v0.28.0, step 3a): what each fighter is responsible for.

Class is equipment; role is responsibility. A role only shifts preferences (intention scores and
which anchors look good). It never grants an ability, never overrides an emergency (empty rifle,
very low health, a surprise hit) and never cancels momentum. 'Free' is exactly the behaviour from
before roles existed, so random drafts and older teams play and replay as they always did.
v0.29.0 (step 3b) adds Flank (side-lane pressure in a top or bottom lane) and Escort (stays with a partner).
"""
from pygame import Vector2 as V
from team_call import call_of, shift as call_shift

ROLES = ('Free', 'Hold', 'Advance', 'Flank', 'Escort', 'Support')
DEFAULT_ROLE = 'Free'
SHORT = dict(Free='-', Hold='H', Advance='A', Flank='F', Escort='E', Support='S')
COLORS = dict(Free=(132, 146, 168), Hold=(120, 176, 255), Advance=(255, 150, 96), Flank=(196, 150, 255),
              Escort=(236, 206, 104), Support=(150, 220, 150))
NOTES = dict(
    Free='Decides alone, exactly as before roles existed.',
    Hold='Keeps a home zone a third of the way from its own wall; returns there after reloading.',
    Advance='Gains ground toward the enemy wall and fights at closer range.',
    Flank='Works the top or bottom lane and presses the enemy from the side.',
    Escort='Stays with a partner and covers them first. Right-click the chip to pick who.',
    Support='Stays behind the front line; covering, healing and shielding come first.')

HOLD_LINE = .32      # home zone centre: this share of the arena width out from the team's own wall
HOLD_BAND = .10      # the zone reaches this share of the width in front of and behind that line
HOLD_LANE = .22      # ...and this share of the height above and below the fighter's own lane
IN_ZONE = 30         # units outside the zone that still count as "in" it (landings are imperfect)
SUPPORT_GAP = 110    # Support stays at least this far behind the team's front fighter
ADVANCE_LINE = .72  # Advance values ground up to this share of the width (not the enemy wall itself)
FLANK_LANE = .30    # a flank lane is this share of the height along the top or bottom edge
FLANK_NEAR = .36    # ...between this share of the width out from the team's own wall
FLANK_FAR = .66     # ...and this one
CROSSFIRE = 35      # degrees between a Flanker's line and its team's line that count as crossfire


# v1.13 stronger roles: Hold, Advance and Flank have a spot, go to it, fight from it and return to it.
STICKY = ('Hold', 'Advance', 'Flank')
ADVANCE_AT = {'Sniper': .50, 'Grenadier': .58}   # these keep their range: how far up their Advance goes
ADVANCE_SLACK = .10    # within this share of the width of the line counts as on it
HEALER_BACK = 130      # an Advance Healer keeps this far behind the front teammate ...
HEALER_BAND = 130      # ... give or take this much
SIDES = ('Auto', 'Top', 'Bottom')     # a Flanker's lane


def valid_sides(sides):
    return isinstance(sides, list) and len(sides) == 5 and all(s in SIDES for s in sides)


def preset_sides(team):
    sides = team.get('sides') if team else None
    return sides[:] if valid_sides(sides) else ['Auto']*5


def valid_roles(roles):
    return isinstance(roles, list) and len(roles) == 5 and all(r in ROLES for r in roles)


def preset_roles(team):
    """Teams saved before v0.28 have no roles: everyone is Free."""
    roles = team.get('roles') if team else None
    return roles[:] if valid_roles(roles) else [DEFAULT_ROLE]*5


def ahead(world, team, point):
    """How far a point is from the team's own wall, toward the enemy wall."""
    return point.x if team == 0 else world.width-point.x


def home_spot(world, team, lane_y):
    x = world.width*HOLD_LINE
    return V(x if team == 0 else world.width-x, lane_y)


def zone_miss(world, f, point):
    """Units by which a point lies outside the fighter's home zone (0 inside). Depth counts more than lane."""
    depth = abs(ahead(world, f.team, point)-world.width*(HOLD_LINE+call_shift(world, f.team)))-world.width*HOLD_BAND
    lane = abs(point.y-f.home.y)-world.height*HOLD_LANE
    return max(0, depth)+.4*max(0, lane)


def in_zone(world, f, point=None):
    return zone_miss(world, f, f.pos if point is None else point) <= IN_ZONE


def team_front(world, f):
    """The most advanced teammate that is not on Support (the line Support stays behind)."""
    front = [ahead(world, f.team, p.pos) for p in world.fighters
             if p.team == f.team and p.alive and p is not f and p.role != 'Support']
    return max(front) if front else None


def support_miss(world, f, point):
    """Units by which a point is in front of where Support should stay (0 if far enough back)."""
    front = team_front(world, f)
    if front is None: return 0
    return max(0, ahead(world, f.team, point)-(front-SUPPORT_GAP))


SECOND_GRENADIER = 'Support'   # v0.43: a second Grenadier's role (measured: Support 44% / 39%, Hold 38% / 31%)


ROLE_LUNGE = 1.5     # v1.13: a Melee on Hold, Advance or Flank waits this many times longer for its next lunge.
                     # Those roles keep it where its lunges land; at the usual pace it was the strongest class.


def lunge_pace(f):
    return ROLE_LUNGE if f.role in STICKY else 1


def lunge_wait(f):
    """Real seconds until this Melee can lunge again."""
    return f.lunge_timer*lunge_pace(f)


def auto_roles(classes):
    """A starting suggestion from the classes. Healers support; the first Tank holds and a second Tank
    escorts the Healer (or supports); a Sniper holds if no one does yet, otherwise supports from behind
    (v0.38); a Melee goes forward, Advance then Flank (v0.40); a Shock escorts an attacker, a second
    one advances (v0.41); a first Grenadier and every Slinger are placed like Assaults, a second Grenadier
    takes SECOND_GRENADIER and any more Support (v0.43, measured); some Assaults hold if nobody holds; the
    other Assaults take Advance, Flank, then Escort for an unguarded Healer, then Advance and Flank again
    (skipping a role a Melee or Shock took)."""
    roles = [None]*len(classes)
    healer = 'Healer' in classes
    for i, cls in enumerate(classes):
        if cls == 'Healer': roles[i] = 'Support'
        elif cls == 'Tank':
            roles[i] = 'Hold' if 'Hold' not in roles else ('Escort' if healer and 'Escort' not in roles else 'Support')
    for i, cls in enumerate(classes):
        if cls == 'Sniper': roles[i] = 'Hold' if 'Hold' not in roles else 'Support'
    extra_grenadiers = [i for i, cls in enumerate(classes) if cls == 'Grenadier'][1:]
    for n, i in enumerate(extra_grenadiers): roles[i] = SECOND_GRENADIER if n == 0 else 'Support'
    melees = [i for i, cls in enumerate(classes) if cls == 'Melee']
    for n, i in enumerate(melees): roles[i] = ('Advance', 'Flank')[n % 2]
    shocks = [i for i, cls in enumerate(classes) if cls == 'Shock']
    for n, i in enumerate(shocks): roles[i] = ('Escort', 'Advance')[n % 2]
    assaults = [i for i, cls in enumerate(classes)
                if cls not in ('Healer', 'Tank', 'Sniper', 'Melee', 'Shock') and i not in extra_grenadiers]
    holds_wanted = max(1, len(assaults)//2) if assaults and 'Hold' not in roles else 0
    for i in assaults[len(assaults)-holds_wanted:]: roles[i] = 'Hold'
    rest = assaults[:len(assaults)-holds_wanted]
    order = ['Advance', 'Flank'] + (['Escort'] if healer and 'Escort' not in roles else []) + ['Advance', 'Flank']
    for i in melees+shocks:
        if roles[i] in order: order.remove(roles[i])
    for i, role in zip(rest, order): roles[i] = role
    return roles


def warnings(roles, classes, partners=None):
    """Advisory only: unusual mixes are allowed. partners: the slot each Escort guards (or None)."""
    if all(r == 'Free' for r in roles): return []
    out = []
    forward = ('Advance', 'Flank')
    if all(r == 'Hold' for r in roles):
        out.append('Everyone holds: nobody goes forward; expect slow matches.')
    elif 'Hold' not in roles:
        out.append('No one holds: the team can get pulled apart chasing fights.')
    if not any(r in roles for r in forward) and 'Free' not in roles and not all(r == 'Hold' for r in roles):
        out.append('No one advances: the team waits for the other side to come.')
    if roles.count('Support') >= 3:
        out.append('Three or more on Support: little pressure up front.')
    if roles.count('Flank') >= 3:
        out.append('Three or more Flankers: the lanes get crowded.')
    for role, cls in zip(roles, classes):
        if cls == 'Healer' and role == 'Advance':
            out.append('A Healer on Advance heals from the front and gets shot more.')
            break
    for role, cls in zip(roles, classes):
        if cls == 'Sniper' and role == 'Advance':
            out.append('A Sniper on Advance gives up its range and fights up close.')
            break
    for role, cls in zip(roles, classes):
        if cls == 'Melee' and role in ('Hold', 'Support'):
            out.append(f'A Melee on {role} waits for enemies to come close; it has no gun.')
            break
    for role, cls in zip(roles, classes):
        if cls == 'Shock' and role in ('Hold', 'Support'):
            out.append(f'A Shock on {role} stays back, and its arc reaches only 300 units.')
            break
    slots = partners or [None]*len(roles)
    for i, j in enumerate(slots):
        if roles[i] != 'Escort' or j is None or j >= len(roles): continue
        if roles[j] == 'Escort' and slots[j] == i:
            out.append(f'Escorts {min(i, j)+1} and {max(i, j)+1} guard each other: no one else is covered.')
            break
    for i, j in enumerate(slots):
        if roles[i] == 'Escort' and j is not None and j < len(roles) and roles[j] == 'Advance' and                 (classes is None or i >= len(classes) or classes[i] != 'Shock'):
            out.append(f'Escort {i+1} follows an Advancer and gets pulled forward.')
            break
    return out


# ---- v0.29 (step 3b): Escort partners and Flank lanes ----

def valid_partners(roles, partners, members):
    """Each Escort names another member (by competitor id); everyone else has None."""
    if not isinstance(partners, list) or len(partners) != 5: return False
    for role, partner, own in zip(roles, partners, members):
        if role == 'Escort':
            if partner not in members or partner == own: return False
        elif partner is not None: return False
    return True


def auto_partner(i, roles, classes):
    """Slot an Escort in slot i guards by default: a Healer no one escorts yet, then any Healer,
    then a teammate who is not escorting (Advance first), then the next slot. A Shock (v0.41) goes with
    the attackers instead: an Advancer or Flanker first."""
    others = [j for j in range(len(roles)) if j != i]
    taken = {j for j in range(len(roles)) if j != i and roles[j] == 'Escort'}
    attackers = [j for j in others if roles[j] in ('Advance', 'Flank')] if classes[i] == 'Shock' else []
    order = (attackers+[j for j in others if classes[j] == 'Healer' and j not in taken]
             + [j for j in others if classes[j] == 'Healer']
             + [j for j in others if roles[j] == 'Advance']
             + [j for j in others if roles[j] != 'Escort'] + others)
    return order[0] if order else None


def fill_partners(roles, classes, members, partners=None):
    """Partner ids for a lineup: keep valid ones, give each other Escort its default, None elsewhere."""
    out = []
    for i, role in enumerate(roles):
        old = partners[i] if partners and i < len(partners) else None
        if role != 'Escort': out.append(None)
        elif old in members and old != members[i]: out.append(old)
        else:
            j = auto_partner(i, roles, classes)
            out.append(members[j] if j is not None and j < len(members) else None)
    return out


def preset_partners(team, classes):
    """Saved partners, or the defaults for a team saved without them (classes in member order)."""
    roles = preset_roles(team)
    if not team or 'Escort' not in roles: return [None]*5
    members = team['members']
    saved = team.get('partners')
    if valid_partners(roles, saved, members): return saved[:]
    return fill_partners(roles, classes, members)


def partner_slots(roles, partners, members):
    return [members.index(p) if p in members else None for p in partners]


def flank_lanes(world, side):
    """Lane per Flanker: -1 top, 1 bottom. v1.13: a lane picked in the team builder is kept. A Flanker on Auto
    takes the lane no picked Flanker has, else the side with fewer enemies at the start (an enemy on Hold counts
    double: it stays there), else the lane nearer its spawn. Several on Auto alternate, top first."""
    flankers = sorted((f for f in world.fighters if f.team == side and f.role == 'Flank'), key=lambda f: f.pos.y)
    for f in flankers:      # v1.13: a lane picked by the player
        if f.side != 'Auto': f.lane = -1 if f.side == 'Top' else 1
    taken = [f.lane for f in flankers if f.side != 'Auto']
    free = [f for f in flankers if f.side == 'Auto']
    if not free: return
    if len(free) == 1:
        f = free[0]
        guard = sum((2 if p.role == 'Hold' else 1)*(1 if p.pos.y > world.height/2 else -1)
                    for p in world.fighters if p.team != side and abs(p.pos.y-world.height/2) > world.height*.05)
        if taken: f.lane = -taken[0]
        elif guard: f.lane = -1 if guard > 0 else 1
        else: f.lane = -1 if f.pos.y < world.height/2 else 1
        return
    for k, f in enumerate(free):
        f.lane = -1 if k % 2 == 0 else 1


def lane_rect(world, f):
    """(x0, y0, x1, y1) of a Flanker's lane in world units."""
    near, far = world.width*(FLANK_NEAR+call_shift(world, f.team)), world.width*(FLANK_FAR+call_shift(world, f.team))
    x0, x1 = (near, far) if f.team == 0 else (world.width-far, world.width-near)
    h = world.height*FLANK_LANE
    return (x0, 0, x1, h) if f.lane < 0 else (x0, world.height-h, x1, world.height)


def lane_miss(world, f, point):
    """Units by which a point lies outside the Flanker's lane (0 inside). Height counts more than depth."""
    h = world.height*FLANK_LANE
    lane = point.y-h if f.lane < 0 else (world.height-h)-point.y
    depth = ahead(world, f.team, point)
    move = call_shift(world, f.team)
    return max(0, lane)+.6*(max(0, world.width*(FLANK_NEAR+move)-depth)+max(0, depth-world.width*(FLANK_FAR+move)))


def in_lane(world, f, point=None):
    return lane_miss(world, f, f.pos if point is None else point) <= IN_ZONE


def crossfire(f, point, threats, allies):
    """0..1: how far the line from the nearest threat to this point turns away from the line from that
    threat to the rest of the team (1 at 90 degrees or more). 0 with no threats or no allies."""
    if not threats or not allies: return 0
    threat = min(threats, key=lambda t: (t-point).length_squared())
    centre = sum((p.pos for p in allies), V())/len(allies)
    mine, theirs = point-threat, centre-threat
    if not mine.length_squared() or not theirs.length_squared(): return 0
    turn = abs(mine.angle_to(theirs)) % 360
    return min(90, min(turn, 360-turn))/90


def advance_miss(world, f, point):
    """Units by which a point falls short of where this fighter's Advance goes (0 there or past it). v1.13: a Sniper
    and a Grenadier stop short to keep their range, and a Healer stays just behind the front teammate."""
    if f.fighter_class == 'Healer':
        front = team_front(world, f)
        if front is not None: return max(0, abs(ahead(world, f.team, point)-(front-HEALER_BACK))-HEALER_BAND)
    line = .5 if call_of(world, f.team) == 'Fall back' else ADVANCE_AT.get(f.fighter_class, ADVANCE_LINE)+call_shift(world, f.team)
    return max(0, world.width*line-ahead(world, f.team, point))


def spot_miss(world, f, point):
    """Units from where the role wants this fighter (Hold, Advance, Flank); 0 on the spot."""
    if f.role == 'Hold': return zone_miss(world, f, point)
    if f.role == 'Flank': return lane_miss(world, f, point)
    return advance_miss(world, f, point)


def on_spot(world, f, point=None):
    slack = IN_ZONE if f.role != 'Advance' or f.fighter_class == 'Healer' else world.width*ADVANCE_SLACK
    return spot_miss(world, f, f.pos if point is None else point) <= slack


def active_role(f):
    """An Escort whose partner is down plays as Free for the rest of the round."""
    if f.role == 'Escort' and (f.partner is None or not f.partner.alive): return 'Free'
    return f.role
