"""Class powers (v0.70.0, road to v1.0 step 5): one extra power per class, rare on purpose (the user's design).

Charge: every fighter has one power and one charge. The charge starts empty each round and fills in
CHARGE_TIME seconds; every CHARGE_PER damage dealt (healing done, for a Healer) takes another second off,
so a fighter who does its job gets its power a little sooner. Using the power empties the charge. In a
round of about 75 s that is two uses, three in a long or busy round. An AI holds a full charge until the
moment its power is meant for; the player's fighter uses its power with W.

The powers:
- Slinger, Knockout slug: one heavy slug (KO_DAMAGE) thrown hard enough to slam. A Tank's shield is knocked
  down and cannot be raised for KO_SHIELD_LOCK; a Healer's beam is cut for KO_BEAM_CUT and its medkit spills
  KO_SPILL; anyone hit cannot catch a surface for KO_STAGGER. Braced Tanks are thrown too.
- Melee, Blood blade: for BLOOD_TIME every strike that lands heals the Melee by the damage it did.
- Healer, Bubble: BUBBLE_TIME of invulnerability (no damage, jolts, slug effects, pushes or daze). It keeps healing.
  (v1.1.0: 4 s, was 2.)
- Assault, Thruster: in mid-flight it changes direction toward the safest spot it can see, with a
  THRUST_BUBBLE bubble like the Healer's. The burst also reloads the rifle (v0.70.1).
- Tank, Shield charge: a launch at CHARGE_SPEED with the shield up. The first enemy it runs into takes
  RAM_DAMAGE times the closing speed (as a Melee strike) and cannot catch a surface for RAM_STAGGER.
  v1.1.0: it charges at enemies up to CHARGE_REACH away, and the raised shield is wider than the body: an enemy
  within RAM_REACH in front of the charging Tank is rammed without touching and pushed off its rock.
  v1.13.0 (the user): a ram that lands heals the Tank by the damage it did, as the Melee's blood blade.
- Sniper, Proximity mine: left on the Sniper's rock (one at a time). An enemy within MINE_REACH sets it off:
  MINE_DAMAGE and a push; a Shock caught in it cannot arc and a Healer cannot heal for MINE_OUT. (v1.1.0: reach 90, was 60.)
  v1.13.0 (the user): a teammate who comes as close and is missing MINE_HEAL health or more sets it off too. It
  heals every hurt teammate in reach for MINE_HEAL, never hurts them, and still blasts any enemy in reach. The
  Sniper does not set off its own mine (it stands on it), but is healed when somebody else does.
- Grenadier, Concussion grenade: a light blast (DAZE_DAMAGE, v0.70.2) and no friendly fire. Enemies within
  DAZE_RADIUS are dazed for DAZE_TIME: their aim spreads DAZE_SPREAD degrees wider and they turn at DAZE_TURN speed.
  v1.1.0 (the user): a much wider blast (160, was 110), and a Melee caught is dazed for DAZE_MELEE and cannot
  lunge while dazed (it can still strike on contact).
- Shock, Drain arc: the next arc that hits (within DRAIN_WINDOW) does DRAIN_DAMAGE and heals the Shock by
  what it took.

World(powers=False) switches all of this off and plays exactly as v0.69. Nothing here draws a random
number, so a match with powers replays exactly too.
"""
import math
from pygame import Vector2 as V

CHARGE_TIME = 30.0       # seconds from empty to full
CHARGE_PER = 25.0        # damage dealt (or healing done) that takes one more second off
UNDER_FIRE = .5          # hit this recently: under fire

KO_DAMAGE = 35           # Slinger: knockout slug damage (a slug does 15-22)
KO_THROW = 350           # ... speed it throws the target at (divided by mass; a pry is 200)
KO_STAGGER = 1.2         # ... seconds the target cannot catch a surface (a slug: 0.6)
KO_SHIELD_LOCK = 3.0     # ... seconds a Tank cannot raise its shield again
KO_BEAM_CUT = 3.0        # ... seconds a Healer cannot heal (a slug: 1.5) ...
KO_SPILL = 60            # ... and medkit HP it loses (a slug: 30)

BLOOD_TIME = 7.0         # Melee: seconds of the blood blade (5 in the first sweep: Melee -10; 6 in v0.70.0)
BLOOD_BELOW = 1.0        # ... used as a lunge starts, once hurt at all (.85, then .95 at first)

BUBBLE_TIME = 4.0        # Healer: seconds of invulnerability (2.0 before v1.1.0) ...
BUBBLE_BELOW = .6        # ... used under fire below this share of health

THRUST_BUBBLE = 3.5      # Assault: seconds of the bubble after a thruster burst (1.5, then 2.0: standard -7, -9;
                         # 2.5 to v1.12.0; 3.5 from v1.13.0, the user)
THRUST_HIT = 1.0         # ... used in flight within this long of being hit (0.4 at first)
THRUST_HEADINGS = 24     # directions it considers
THRUST_DANGER = 250      # a lunging Melee this close also sets it off

CHARGE_SPEED = 1.4       # Tank: shield charge speed (x its normal launch)
RAM_DAMAGE = 40          # ... damage at the reference closing speed (scaled like a Melee strike; 30 before v1.1.0)
RAM_TIME = 1.5           # ... the charge ends after this long, on landing or on the first enemy hit
RAM_STAGGER = 1.0        # ... seconds the rammed enemy cannot catch a surface (.6 before v1.1.0)
CHARGE_REACH = 475       # ... charges at an enemy this close (v1.1.0; a lunge's reach, 380, before)
RAM_REACH = 40           # ... the shield rams an enemy this close in front without touching (v1.1.0; bodies touch at 22)
RAM_PUSH = 1.0          # ... and pushes it like a blast's centre (a share of BLAST_PUSH)

MINE_REACH = 90          # Sniper: an enemy this close sets the mine off (60 before v1.1.0) ...
MINE_DAMAGE = 30         # ... damage to every enemy that close
MINE_HEAL = 30           # ... health given to every hurt teammate that close (v1.13.0)
MINE_PUSH = 200          # ... push (divided by mass)
MINE_OUT = 3.0           # ... seconds a Shock cannot arc and a Healer cannot heal
MINE_ARM = .5            # ... seconds before a new mine is live
MINE_MOVE = 200          # a new mine is placed only this far from the old one (which is taken up)

DAZE_RADIUS = 160        # Grenadier: concussion reach (100 at first, 110 to v1.0.0)
DAZE_TIME = 2.5          # ... seconds dazed (2.0 at first)
DAZE_SPREAD = 10.0       # ... degrees added to the aim error either way
DAZE_TURN = .5           # ... turning speed share
DAZE_MELEE = 5.0         # ... seconds a Melee caught is dazed and cannot lunge (v1.1.0, the user)
DAZE_DAMAGE = 20         # ... damage to each enemy caught (a raised shield takes it; v0.70.2, none before; a grenade does 59)

DRAIN_DAMAGE = 28        # Shock: drain arc damage (an arc does 14-20; 35 in the first sweep: Shock +8)
DRAIN_WINDOW = 3.0       # ... seconds the drain waits for an arc to hit

NAMES = {'Assault': 'Thruster', 'Healer': 'Bubble', 'Tank': 'Shield charge', 'Sniper': 'Proximity mine',
         'Grenadier': 'Concussion grenade', 'Melee': 'Blood blade', 'Shock': 'Drain arc', 'Slinger': 'Knockout slug'}
NO_CHARGE = ('Withdraw', 'Regroup')


def on(world):
    return getattr(world, 'powers', False) and world.settings.shooting


def ready(f):
    return f.power_charge >= CHARGE_TIME


def protected(f):
    """Inside a bubble: nothing hurts, jolts, pries, pushes or dazes this fighter."""
    return f.bubble > 0


def spend(world, f, note):
    f.power_charge = 0
    f.power_uses += 1
    f.power_flash = .5
    f.last = note
    world.emit('power', f.pos, 1.2)


def tick(f, dt):
    f.bubble = max(0, f.bubble-dt)
    f.blood = max(0, f.blood-dt)
    f.ram = max(0, f.ram-dt)
    f.daze = max(0, f.daze-dt)
    f.shorted = max(0, f.shorted-dt)
    f.drain = max(0, f.drain-dt)
    f.power_flash = max(0, f.power_flash-dt)


def charge(f, dt):
    done = f.damage+f.healing_done
    gain, f.power_seen = max(0, done-f.power_seen), done
    f.power_charge = min(CHARGE_TIME, f.power_charge+dt+gain/CHARGE_PER)


def update(world, f, dt):
    """Once per step for every living fighter, after it has decided what to do (simulation.World.step)."""
    if not on(world): return
    tick(f, dt)
    charge(f, dt)
    if f.ram > 0:
        if f.state != 'drifting': f.ram = 0          # landed: the charge is over
        elif f.shield_hp > 0: f.shield_wanted = True
        if f.ram > 0: ram_reach(world, f)           # v1.1.0: the shield's width
    wanted = f.power_requested
    f.power_requested = False
    if not ready(f) or f.jolt > 0 or (f.human and not wanted): return
    USE[f.fighter_class](world, f)


# --- helpers ---------------------------------------------------------------------------------------------

def known_enemies(world, f, reach):
    from rifle import aware_of, clear_line
    return [p for p in world.fighters if p.alive and p.team != f.team and (p.pos-f.pos).length() <= reach
            and (f.human or aware_of(world, f, p)) and clear_line(world, f.pos, p.pos)]


def lane_clear(world, f, end):
    from rifle import segment_circle
    return not any(p is not f and p.alive and p.team == f.team and segment_circle(f.pos, end, p.pos, 15) is not None
                   for p in world.fighters)


def pointer_rank(f, p):
    """The player's fighter aims its power at the enemy nearest the mouse pointer."""
    return ((p.pos-f.aim_point).length_squared(),)


def aimed(world, f, targets):
    """(target, direction) for the first target in order that is in front with a clear lane, else (None, None)."""
    from rifle import aim_direction, front_arc
    for p in targets:
        direction = aim_direction(f, p)
        if front_arc(f, direction) and lane_clear(world, f, f.pos+direction*(p.pos-f.pos).length()):
            return p, direction
    return None, None


# --- Slinger: knockout slug -------------------------------------------------------------------------------

def knockout_rank(world, f, p):
    """Tanks and Healers first (a raised shield or a beam most of all), then the Slinger's usual order."""
    import sling
    key = 0 if (p.fighter_class == 'Tank' and p.shield_raise > 0) or (p.fighter_class == 'Healer' and p.beam_wanted) \
        else 1 if p.fighter_class in ('Tank', 'Healer') else 2
    return (key,)+sling.target_key(world, f, p)


def knockout(world, f):
    if f.reload > 0: return
    targets = sorted(known_enemies(world, f, f.weapon_range), key=lambda p: pointer_rank(f, p) if f.human
                     else knockout_rank(world, f, p))
    target, direction = aimed(world, f, targets)
    if target is None: return
    from rifle import Bullet
    world.bullets.append(Bullet(f.pos.copy(), direction*f.bullet_speed+f.vel, f, f.weapon_range*1.3/f.bullet_speed,
                                slug=True, knockout=True))
    f.aim = direction
    f.shots += 1
    f.slugs += 1
    f.muzzle = .07
    f.shot_target, f.shot_time = target, world.time
    spend(world, f, 'Knockout slug at '+target.short_name)


def shield_down(world, tank, seconds):
    tank.shield_raise, tank.shield_up = 0, False
    tank.shield_lockout = max(tank.shield_lockout, seconds)
    tank.last = 'Shield knocked down'
    world.emit('shield_break', tank.pos, 1.2)


def knockout_hit(world, slug, victim):
    """After a knockout slug's damage (rifle.update_bullets)."""
    import sling
    owner = slug.owner
    if not victim.alive or protected(victim): return
    owner.power_hits += 1
    travel = slug.vel.normalize() if slug.vel.length_squared() else V(1, 0)
    if victim.fighter_class == 'Healer':
        victim.beam_jam = max(victim.beam_jam, KO_BEAM_CUT)
        spill = min(KO_SPILL, victim.heal_pool)
        victim.heal_pool -= spill
        victim.medkit_spilled += spill
        owner.beam_cuts += 1
    if victim.fighter_class == 'Tank': shield_down(world, victim, KO_SHIELD_LOCK)
    if victim.state == 'drifting':
        victim.vel += travel*KO_THROW/victim.mass
        owner.grab_blocks += 1
    else:
        victim.state = 'drifting'
        victim.vel = sling.pry_direction(victim.normal, travel)*KO_THROW/victim.mass
        victim.spin += 200 if travel.cross(victim.normal) > 0 else -200
        victim.times_knocked += 1
        owner.knock_offs += 1
    victim.cooldown = max(victim.cooldown, KO_STAGGER)
    victim.stagger = KO_STAGGER
    victim.slam_by = owner
    sling.start_set_up(victim, owner)
    victim.last = 'Knocked out of place by '+owner.short_name
    world.emit('knock', victim.pos, 1.6)


def knockout_shield(world, tank, slug):
    """A knockout slug on a raised shield: the shield pays the damage and is knocked down."""
    slug.owner.power_hits += 1
    if tank.alive: shield_down(world, tank, KO_SHIELD_LOCK)


# --- Melee: blood blade -----------------------------------------------------------------------------------

def blood_blade(world, f):
    """Used as a lunge starts (this step), once the Melee is hurt, so the window covers the strike and a chain."""
    from fighter_classes import LUNGE_COOLDOWN
    if not f.human and (f.health >= BLOOD_BELOW*f.max_health or f.state != 'drifting'
                        or f.lunge_timer < LUNGE_COOLDOWN-1e-9): return
    f.blood = BLOOD_TIME
    spend(world, f, 'Blood blade')


def blade_heal(world, attacker, dealt):
    """After a landed strike (melee.strike): the blood blade turns the damage into health."""
    if attacker.blood <= 0 or dealt <= 0 or not attacker.alive: return
    amount = min(dealt, attacker.max_health-attacker.health)
    attacker.health += amount
    attacker.power_heal += amount
    attacker.power_hits += 1


# --- Healer: bubble ---------------------------------------------------------------------------------------

def bubble(world, f):
    if not f.human and (f.health >= BUBBLE_BELOW*f.max_health or world.time-f.last_damage_time > UNDER_FIRE): return
    f.bubble = BUBBLE_TIME
    spend(world, f, 'Bubble up')


# --- Assault: thruster ------------------------------------------------------------------------------------

def in_danger(world, f):
    if world.time-f.last_damage_time <= THRUST_HIT: return True
    # A lunging Melee also sets it off. Not incoming grenades: dodging those with a bubble left Grenadiers
    # with less damage in every powers sweep.
    return any(p.alive and p.team != f.team and p.lunge_target is f and p.state == 'drifting'
               and (p.pos-f.pos).length() < THRUST_DANGER for p in world.fighters)


def thrust_heading(world, f):
    """The heading to the safest surface in reach: out of sight of the known threats, away from them,
    not too far, and not a hard reversal."""
    from rifle import clear_line
    from tactics import threat_positions
    threats = threat_positions(world, f)
    going = f.vel.normalize() if f.vel.length_squared() > 1 else V(f.direction, 0)
    best = None
    for i in range(THRUST_HEADINGS):
        heading = V(1, 0).rotate(i*360/THRUST_HEADINGS)
        spot, distance = world.ray_surface(f.pos, heading)
        if distance < 40: continue
        exposed = sum(clear_line(world, spot, p) for p in threats)
        nearest = min(((p-spot).length() for p in threats), default=600)
        score = -exposed*300+min(nearest, 600)*.4-distance*.15+heading.dot(going)*40
        if best is None or score > best[0]: best = (score, heading, spot)
    return best


def thruster(world, f):
    if f.state != 'drifting' or not (f.human or in_danger(world, f)): return
    if f.human:     # the player steers the burst toward the mouse pointer
        toward = f.aim_point-f.pos
        if not toward.length_squared(): return
        best = (0, toward.normalize(), world.ray_surface(f.pos, toward.normalize())[0])
    else:
        best = thrust_heading(world, f)
    if best is None: return
    _, heading, spot = best
    f.vel = heading*world.settings.power*f.launch_multiplier
    f.goal = spot
    f.planned_route = []
    f.cooldown = .13
    f.spin *= .3
    f.bubble = THRUST_BUBBLE
    f.reload, f.ammo = 0, f.magazine       # v0.70.1: lands with a full magazine, ready to fire back
    spend(world, f, 'Thruster burst')


# --- Tank: shield charge ----------------------------------------------------------------------------------

def shield_charge(world, f):
    from abilities import shield_ready
    from melee import intercept
    from rifle import segment_circle, facing
    if f.state not in ('anchored', 'sliding') or f.intention in NO_CHARGE or f.desperate == 'bolt': return
    if not shield_ready(f): return
    speed = world.settings.power*f.launch_multiplier*CHARGE_SPEED
    allies = [p for p in world.fighters if p is not f and p.alive and p.team == f.team]
    best = None
    if f.human:     # the player charges toward the mouse pointer
        toward = f.aim_point-f.pos
        if not toward.length_squared() or toward.normalize().dot(f.normal) < .1: return
        best = (0, None, toward.normalize())
    for p in ([] if f.human else known_enemies(world, f, CHARGE_REACH)):
        heading = intercept(f, p, speed)
        if heading.dot(f.normal) < .1: continue
        end = f.pos+heading*(p.pos-f.pos).length()
        if any(segment_circle(f.pos, end, q.pos, 20) is not None for q in allies): continue
        gap = (p.pos-f.pos).length()
        if f.role == 'Flank' and facing(p).dot(heading) > -.5: gap -= 150     # v1.13: from the side or behind first
        if best is None or gap < best[0]: best = (gap, p, heading)
    if best is None: return
    _, target, heading = best
    f.goal, _ = world.ray_surface(f.pos+f.normal*.4, heading)
    f.pos += f.normal*.5
    f.vel = heading*speed
    f.state = 'drifting'
    f.cooldown = .13
    f.planned_route = []
    f.launches += 1
    f.spin = 0
    f.angle = math.degrees(math.atan2(heading.y, heading.x)) % 360
    f.shield_wanted, f.shield_raise, f.shield_up = True, 1, f.shield_hp > 0
    f.ram = RAM_TIME
    spend(world, f, 'Shield charge'+(' at '+target.short_name if target is not None else ''))


def ram(world, tank, victim, speed):
    """A charging Tank runs into an enemy (simulation.collide_players): a strike, as a Melee's."""
    from fighter_classes import STRIKE_REF, STRIKE_SCALE, STRIKE_MIN
    from grenades import shielded_by
    from melee import absorb_strike, SHIELD_LOOK
    import sling
    if speed < STRIKE_MIN or not victim.alive: return
    tank.ram = 0
    damage = RAM_DAMAGE*max(STRIKE_SCALE[0], min(STRIKE_SCALE[1], speed/STRIKE_REF))
    offset = tank.pos-victim.pos
    origin = victim.pos+(offset.normalize()*SHIELD_LOOK if offset.length_squared() else V())
    guard = shielded_by(world, origin, victim)
    if guard is not None and guard is not tank:
        damage = absorb_strike(world, guard, tank, damage)
        if damage <= 0: return
    if protected(victim): return
    tank.power_hits += 1
    before = victim.health
    world.emit('hit', (tank.pos+victim.pos)*.5, 1.4)
    world.damage_fighter(victim, tank, damage)
    dealt = before-max(0, victim.health)
    tank.power_damage += dealt
    if tank.alive and dealt > 0:          # v1.13.0: the ram heals the Tank by the damage it did
        amount = min(dealt, tank.max_health-tank.health)
        tank.health += amount
        tank.power_heal += amount
    if victim.alive:
        victim.cooldown = max(victim.cooldown, RAM_STAGGER)
        victim.stagger = max(victim.stagger, RAM_STAGGER)
        victim.last = 'Rammed by '+tank.short_name


def ram_reach(world, tank):
    """v1.1.0: the raised shield is wider than the Tank's body. The nearest enemy within RAM_REACH in front of a
    charging Tank is rammed without touching (at the closing speed along the line between them) and pushed off
    its rock as by a blast's centre. A miss by a hair no longer wastes the charge."""
    from grenades import push
    if tank.vel.length_squared() <= 1: return
    going = tank.vel.normalize()
    best = None
    for p in world.fighters:
        if not p.alive or p.team == tank.team: continue
        offset = p.pos-tank.pos
        gap = offset.length()
        if gap > RAM_REACH or gap < 1e-6 or offset.dot(going) <= 0: continue
        if best is None or gap < best[0]: best = (gap, p, offset/gap)
    if best is None: return
    _, victim, along = best
    before = victim.health
    ram(world, tank, victim, (tank.vel-victim.vel).dot(along))
    if victim.alive and victim.health < before: push(victim, along, RAM_PUSH)


# --- Sniper: proximity mine -------------------------------------------------------------------------------

def place_mine(world, f):
    if f.state != 'anchored': return
    old = next((m for m in world.mines if m['owner'] is f), None)
    if old is not None:
        if (old['pos']-f.pos).length() < MINE_MOVE: return       # the mine already guards this spot
        world.mines.remove(old)
    world.mines.append(dict(pos=f.pos.copy(), owner=f, team=f.team, armed=world.time+MINE_ARM))
    spend(world, f, 'Mine laid')


def mine_patient(world, m):
    """v1.13.0: a teammate in reach who can use the whole heal sets the mine off (a scratch does not waste it)."""
    from rifle import clear_line
    return any(p.alive and p.team == m['team'] and p is not m['owner'] and p.max_health-p.health >= MINE_HEAL
               and (p.pos-m['pos']).length() <= MINE_REACH and clear_line(world, m['pos'], p.pos)
               for p in world.fighters)


def mine_heal(world, m):
    """v1.13.0: the mine goes off: every hurt teammate in reach gets MINE_HEAL, counted as the Sniper's healing."""
    from rifle import clear_line
    owner, healed = m['owner'], False
    for p in world.fighters:
        if not p.alive or p.team != m['team'] or p.health >= p.max_health: continue
        if (p.pos-m['pos']).length() > MINE_REACH+11 or not clear_line(world, m['pos'], p.pos): continue
        amount = min(MINE_HEAL, p.max_health-p.health)
        p.health += amount
        p.healing_received += amount
        owner.healing_done += amount
        if p is not owner: p.last = 'Healed by '+owner.short_name+"'s mine"
        healed = True
    if healed: world.emit('mine_heal', m['pos'], 2)


def update_mines(world):
    from rifle import clear_line
    from grenades import push
    from fighter_classes import BLAST_PUSH
    if not world.mines or not on(world): return
    live = []
    for m in world.mines:
        near = [p for p in world.fighters if p.alive and p.team != m['team'] and (p.pos-m['pos']).length() <= MINE_REACH]
        if world.time < m['armed'] or not (near or mine_patient(world, m)):
            live.append(m)
            continue
        owner = m['owner']
        if near: world.emit('mine', m['pos'], 2)
        mine_heal(world, m)
        for p in world.fighters:
            if not p.alive or p.team == m['team'] or protected(p): continue
            offset = p.pos-m['pos']
            if offset.length() > MINE_REACH+11 or not clear_line(world, m['pos'], p.pos): continue
            owner.power_hits += 1
            before = p.health
            world.damage_fighter(p, owner, MINE_DAMAGE, blast=True)
            owner.power_damage += before-max(0, p.health)
            if not p.alive: continue
            if p.fighter_class == 'Healer': p.beam_jam = max(p.beam_jam, MINE_OUT)
            if p.fighter_class == 'Shock': p.shorted = max(p.shorted, MINE_OUT)
            push(p, offset.normalize() if offset.length_squared() else V(1, 0), MINE_PUSH/BLAST_PUSH)
    world.mines = live


# --- Grenadier: concussion grenade ------------------------------------------------------------------------

def crowd(world, f, p):
    return sum(q.alive and q.team != f.team and (q.pos-p.pos).length() <= DAZE_RADIUS for q in world.fighters)


def concussion_rank(world, f, p):
    """v1.15 (the user): a Melee first, unless it is dazed already; then the biggest crowd, then the nearest."""
    return (p.fighter_class != 'Melee' or p.daze > 0, -crowd(world, f, p), (p.pos-f.pos).length_squared())


def concussion(world, f):
    from fighter_classes import GRENADE_FUSE
    from grenades import Grenade
    order = sorted(known_enemies(world, f, f.weapon_range),
                   key=lambda p: pointer_rank(f, p) if f.human else concussion_rank(world, f, p))
    target, direction = aimed(world, f, order)
    if target is None: return
    fuse = max(GRENADE_FUSE[0], min(GRENADE_FUSE[1], (target.pos-f.pos).length()/f.bullet_speed+.05))
    world.grenades.append(Grenade(f.pos.copy(), direction*f.bullet_speed+f.vel, f, fuse, concussion=True))
    f.aim = direction
    f.muzzle = .07
    spend(world, f, 'Concussion grenade at '+target.short_name)


def concuss(world, g, blast):
    """A concussion grenade bursts (grenades.explode): enemies close by are dazed and take a light blast
    (a raised shield takes the damage, not the daze). No push, no friendly fire."""
    from rifle import clear_line
    from grenades import shielded_by, absorb_blast
    owner = g.owner
    world.emit('concussion', blast, 2)
    for p in world.fighters:
        if not p.alive or p.team == owner.team or protected(p): continue
        if (p.pos-blast).length() > DAZE_RADIUS+11 or not clear_line(world, blast, p.pos): continue
        p.daze = DAZE_MELEE if p.fighter_class == 'Melee' else DAZE_TIME     # v1.1.0
        owner.power_hits += 1
        before = p.health
        tank = shielded_by(world, blast, p)
        if tank is not None: absorb_blast(world, tank, owner, DAZE_DAMAGE)
        else: world.damage_fighter(p, owner, DAZE_DAMAGE, blast=True)
        owner.power_damage += before-max(0, p.health)


# --- Shock: drain arc -------------------------------------------------------------------------------------

def drain_arc(world, f):
    if not f.human and not known_enemies(world, f, f.weapon_range): return
    f.drain = DRAIN_WINDOW
    spend(world, f, 'Drain arc')


def drain_hit(world, f, victim):
    """The arc that hit carries the drain (shock.fire_arc): extra damage, and the Shock heals what it took."""
    f.drain = 0
    f.power_hits += 1
    before = victim.health
    world.damage_fighter(victim, f, DRAIN_DAMAGE, arc=True)
    taken = before-max(0, victim.health)
    f.power_damage += taken
    amount = min(taken, f.max_health-f.health)
    f.health += amount
    f.power_heal += amount


USE = {'Slinger': knockout, 'Melee': blood_blade, 'Healer': bubble, 'Assault': thruster, 'Tank': shield_charge,
       'Sniper': place_mine, 'Grenadier': concussion, 'Shock': drain_arc}
