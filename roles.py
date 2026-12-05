"""Stage 3 team roles (v0.28.0, step 3a): what each fighter is responsible for.

Class is equipment; role is responsibility. A role only shifts preferences (intention scores and
which anchors look good). It never grants an ability, never overrides an emergency (empty rifle,
very low health, a surprise hit) and never cancels momentum. 'Free' is exactly the behaviour from
before roles existed, so random drafts and older teams play and replay as they always did.
v0.29.0 (step 3b) adds Flank (side-lane pressure in a top or bottom lane) and Escort (stays with a partner).
"""
from pygame import Vector2 as V
from team_call import shift as call_shift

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


def auto_roles(classes):
    """A starting suggestion from the classes. Healers support; the first Tank holds and a second Tank
    escorts the Healer (or supports); some Assaults hold if no Tank does; the other Assaults take
    Advance, Flank, then Escort for an unguarded Healer, then Advance and Flank again."""
    roles = [None]*len(classes)
    healer = 'Healer' in classes
    for i, cls in enumerate(classes):
        if cls == 'Healer': roles[i] = 'Support'
        elif cls == 'Tank':
            roles[i] = 'Hold' if 'Hold' not in roles else ('Escort' if healer and 'Escort' not in roles else 'Support')
    assaults = [i for i, cls in enumerate(classes) if cls not in ('Healer', 'Tank')]
    holds_wanted = max(1, len(assaults)//2) if assaults and 'Hold' not in roles else 0
    for i in assaults[len(assaults)-holds_wanted:]: roles[i] = 'Hold'
    rest = assaults[:len(assaults)-holds_wanted]
    order = ['Advance', 'Flank'] + (['Escort'] if healer and 'Escort' not in roles else []) + ['Advance', 'Flank']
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
    slots = partners or [None]*len(roles)
    for i, j in enumerate(slots):
        if roles[i] != 'Escort' or j is None or j >= len(roles): continue
        if roles[j] == 'Escort' and slots[j] == i:
            out.append(f'Escorts {min(i, j)+1} and {max(i, j)+1} guard each other: no one else is covered.')
            break
    for i, j in enumerate(slots):
        if roles[i] == 'Escort' and j is not None and j < len(roles) and roles[j] == 'Advance':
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
    then a teammate who is not escorting (Advance first), then the next slot."""
    others = [j for j in range(len(roles)) if j != i]
    taken = {j for j in range(len(roles)) if j != i and roles[j] == 'Escort'}
    order = ([j for j in others if classes[j] == 'Healer' and j not in taken]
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
    """Lane per Flanker: -1 top, 1 bottom. The highest-spawned Flanker takes the lane nearer its spawn,
    the next one the other lane, and so on, so Flankers spread out."""
    flankers = sorted((f for f in world.fighters if f.team == side and f.role == 'Flank'), key=lambda f: f.pos.y)
    if not flankers: return
    first = -1 if flankers[0].pos.y < world.height/2 else 1
    if len(flankers) > 1 and first == 1: first = -1   # several Flankers: start at the top, then alternate
    for k, f in enumerate(flankers):
        f.lane = first if k % 2 == 0 else -first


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


def active_role(f):
    """An Escort whose partner is down plays as Free for the rest of the round."""
    if f.role == 'Escort' and (f.partner is None or not f.partner.alive): return 'Free'
    return f.role
