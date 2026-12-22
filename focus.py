"""v1.13 focus fire: one enemy a team prefers to shoot, never the only one.

A focus comes from the viewer (X in a match: order) or from the team's saved rule (Off by default). The order wins
until it is cleared or that enemy is down. Rules pick from the enemies somebody on the team can see right now:
- Weakest: the least health left.
- Healers: a Healer (the most hurt one); with none in sight, no focus.
- Dangerous: whoever has done the most damage this round.

The pull is medium: a fighter shoots the focus when it is in sight and not much further off than the enemy it would
have picked (in_reach), and leans toward spots with a clear line to it (spot_bonus). It never touches the RNG, and a
team without a focus plays exactly as before.
"""
RULES = ('Off', 'Weakest', 'Healers', 'Dangerous')
DEFAULT_RULE = 'Off'
LABELS = {'Off': 'Off', 'Weakest': 'Weakest enemy', 'Healers': 'Healers first', 'Dangerous': 'Most dangerous'}
NOTES = {'Off': 'Everyone picks their own target.', 'Weakest': 'Prefer the enemy with the least health left.',
         'Healers': 'Prefer their Healers.', 'Dangerous': 'Prefer whoever has done the most damage this round.'}
EVERY = 60           # ticks between rule checks (0.5 s)
KEEP = 2.0           # seconds a rule keeps its pick while that enemy is still in sight
FURTHER = 1.35       # the focus may be this many times as far as the usual target ...
EXTRA = 150          # ... or this many units further, whichever allows more
SPOT = 35            # bonus for a spot with a clear line to the focus
LUNGE = 120          # a Melee treats the focus as this much nearer


def preset_rule(team):
    rule = (team or {}).get('focus')
    return rule if rule in RULES else DEFAULT_RULE


def order(world, team, enemy):
    """The viewer's order: focus `enemy`; the same enemy again clears it. Returns the new focus or None."""
    if enemy is not None and (enemy.team == team or not enemy.alive): raise ValueError('Pick a living enemy.')
    world.focus_order[team] = None if world.focus_order[team] is enemy else enemy
    now = world.focus_order[team]
    world.order_history.append(dict(t=world.time, team=team, instruction='focus', value=now.short_name if now else None))
    return now


def seen(world, team, enemy):
    return any(f.alive and f.team == team and enemy in f.known_threats for f in world.fighters)


def choose(world, team):
    rule = world.focus_rule[team]
    if rule == 'Off': return None
    options = [p for p in world.fighters if p.team != team and p.alive and seen(world, team, p)]
    if rule == 'Healers': options = [p for p in options if p.fighter_class == 'Healer']
    if rule == 'Dangerous': options = [p for p in options if p.damage > 0]
    if not options: return None
    return max(options, key=lambda p: p.damage) if rule == 'Dangerous' else min(options, key=lambda p: p.health)


def update(world):
    """Every step: drop a focus that is down; check the rules twice a second."""
    for team in (0, 1):
        if world.focus_order[team] is not None and not world.focus_order[team].alive: world.focus_order[team] = None
        now = world.focus_pick[team]
        if now is not None and not now.alive: now = world.focus_pick[team] = None
        if world.focus_rule[team] == 'Off' or world.ticks % EVERY: continue
        if now is not None and world.time-world.focus_since[team] < KEEP and seen(world, team, now): continue
        pick = choose(world, team)
        if pick is not now: world.focus_pick[team], world.focus_since[team] = pick, world.time


def of(world, team):
    """The enemy this team is after, or None."""
    return world.focus_order[team] or world.focus_pick[team]


def in_reach(f, target, usual):
    near = (usual.pos-f.pos).length()
    return (target.pos-f.pos).length() <= max(near*FURTHER, near+EXTRA)


def prefer(world, f, visible):
    """Put the focus first in a fighter's list of targets when it is in sight and near enough."""
    target = of(world, f.team)
    if target is None or f.human or not visible or target not in visible or target is visible[0]: return
    if in_reach(f, target, min(visible, key=lambda p: (p.pos-f.pos).length_squared())):
        visible.remove(target)
        visible.insert(0, target)


def spot_bonus(world, f, spot):
    target = of(world, f.team)
    if target is None or not seen(world, f.team, target): return 0
    from rifle import clear_line
    return SPOT if (target.pos-spot).length() < f.weapon_range and clear_line(world, spot, target.pos) else 0
