"""Fixed-step zero-gravity movement, independent of display and wall clock."""
from dataclasses import dataclass, field
import math
import random
from pygame import Vector2 as V
from rifle import update_rifles, update_bullets
from grenades import update_grenades
import melee
import shock
import sling
import powers
from characters import load_roster, apply_character
from personality import anchor_wait
from arena_maps import make_map, MAP_SIZES, POLYGONS
from tactics import assess, destination_score, observe_all, nearby_allies, register_hit
from roles import preset_roles, preset_partners, preset_sides, home_spot, flank_lanes
import focus
import team_call
from navigation import choose_route
from tactical_metrics import new_metrics, accumulate
from terrain import Rock, key, first_hit
from teams import draft_teams
from fighter_classes import DEFAULT_CLASS, RANDOM_MODES, ANCHOR_HOLD, lineup_classes, apply_class, MELEE_ARMOUR
from abilities import update_healing, update_shields
import core_mode

WIDTH, HEIGHT = 1060, 700
STEP = 1 / 120
SURE_GRIP = 90      # v0.61: px/s; slower contacts always grab the surface
RADIUS = 11


@dataclass
class Settings:
    power: float = 300
    grip: float = 0.72
    bounce: float = 0.65
    traffic: float = 0.65
    shooting: bool = True


@dataclass
class Fighter:
    number: int
    team: int
    pos: V
    vel: V = field(default_factory=V)
    normal: V = field(default_factory=V)
    state: str = 'anchored'
    wait: float = 0
    direction: int = 1
    skill: float = 0.7
    precision: float = 0.8
    goal: V = field(default_factory=V)
    angle: float = 0
    spin: float = 0
    cooldown: float = 0
    flash: float = 0
    last: str = 'Ready to launch'
    launches: int = 0
    catches: int = 0
    laps: int = 0
    trail: list = field(default_factory=list)
    accuracy: float = .8
    aim: V = field(default_factory=lambda: V(1, 0))
    ammo: int = 30
    reload: float = 0
    gun_timer: float = .5
    burst: int = 0
    muzzle: float = 0
    shots: int = 0
    hits: int = 0
    hits_taken: int = 0
    character_id: str = ''
    name: str = 'Test fighter'
    short_name: str = 'TST'
    fighter_class: str = DEFAULT_CLASS
    weapon: str = 'Rifle'
    magazine: int = 30
    hit_damage: float = 12
    burst_size: int = 3
    burst_interval: float = .16
    burst_pause: float = 1.1
    weapon_range: float = 760
    heal_rate: float = 0
    heal_pool: float = 0
    heal_pool_max: float = 0
    heal_target: object = None
    beam_target: object = None
    beam_wanted: bool = False
    healing_done: float = 0
    healing_received: float = 0
    heal_regen: float = 0
    heal_idle: float = 0
    healing_self: float = 0
    medkit_regenerated: float = 0
    medkit_restocking: bool = False  # v0.22.1: emptied medkit locked until RESTOCK_UNTIL refilled
    restock_time: float = 0          # seconds spent restocking
    restock_still_time: float = 0    # ... of which anchored out of enemy sight (double refill)
    restocks: int = 0                # times the medkit ran empty
    beam_time: float = 0
    heal_saves: int = 0
    rescue_by: object = None       # Healer whose beam reached this fighter while in danger
    rescue_since: float = 0
    mass: float = 1.0
    shield_hp: float = 0
    shield_max: float = 0
    shield_wanted: bool = False
    shield_raise: float = 0       # 0 lowered .. 1 fully raised
    shield_up: bool = False       # fully raised with HP left: blocks enemy bullets
    shield_lockout: float = 0
    shield_idle: float = 0        # seconds fully lowered, for recharge
    shield_flash: float = 0
    shield_hit_time: float = -10
    damage_blocked: float = 0
    shield_breaks: int = 0
    shield_time: float = 0
    shield_lockout_time: float = 0
    blocked_for_ward: float = 0    # blocked while shielding a teammate
    braced_bumps: int = 0
    shots_blocked: int = 0         # this fighter's rounds stopped by enemy shields
    damage_taken: float = 0
    last_damage_time: float = -10
    intention_time: dict = field(default_factory=dict)
    kills_by_class: dict = field(default_factory=dict)
    ratings: dict = field(default_factory=dict)
    source_attributes: dict = field(default_factory=dict)
    max_health: float = 200
    health: float = 200
    alive: bool = True
    death_age: float = 0
    kills: int = 0
    damage: float = 0
    died_at: float = 0
    reload_duration: float = 7.5
    launch_multiplier: float = 1
    judgment: float = .5
    aggression: float = .5
    patience: float = .5           # v0.32 personality (see personality.py)
    steadiness: float = .5         # discipline + composure
    cornered: bool = False         # under 20% health with an enemy close; one panic roll per spell
    desperate: str = ''            # '', 'bolt' or 'charge' while panicking
    desperate_since: float = -9.0
    trait_note: str = ''           # 'Bold', 'Cautious', 'Patient' or 'Impatient' in the reason line
    anchor_stretch: float = 0      # v0.32 telemetry: seconds on the current anchor
    human: bool = False
    move_input: V = field(default_factory=V)
    aim_point: V = field(default_factory=V)
    trigger: bool = False
    launch_requested: bool = False
    reload_requested: bool = False
    intention: str = 'Reposition'
    reason: str = 'Assessing the arena'
    think_timer: float = 0
    intent_since: float = -10
    known_threats: list = field(default_factory=list)
    hold_anchor: bool = False
    been_home: bool = False      # v1.13: has reached its role's spot this round (for the reason line)
    side: str = 'Auto'           # v1.13: the lane picked for a Flanker (roles.SIDES)
    last_contact: float = 0        # v0.64: when this fighter last saw an enemy ...
    watch_point: object = None     # ... where the fight is while it moves up to see it (within its role) ...
    watch_launches: int = -1       # ... its launch count when it decided to ...
    watch_moved: float = -99.0     # ... and when it last did
    direct_contacts: dict = field(default_factory=dict)
    threat_memory: dict = field(default_factory=dict)
    noticed: dict = field(default_factory=dict)
    last_hit_time: float = -10
    last_hit_by: object = None
    surprised_until: float = -10
    surprise_hits: int = 0
    local_allies: list = field(default_factory=list)
    radio_allies: list = field(default_factory=list)
    support_target: object = None
    regroup_target: object = None
    reload_wait_since: object = None
    reload_waiting: bool = False
    fire_lane_blocked: bool = False
    exposed: bool = False
    isolated: bool = False
    planned_route: list = field(default_factory=list)
    regroup_pending: bool = False
    regroup_contact: float = 0
    tactical: dict = field(default_factory=new_metrics)
    role: str = 'Free'             # v0.28 team role (responsibility); class stays the equipment
    home: object = None            # Hold: centre of the home zone
    partner: object = None         # v0.29 Escort: the teammate it guards
    lane: int = 0                  # v0.29 Flank: -1 top lane, 1 bottom lane
    call_swayed: bool = False      # v0.30: the team call tipped the current intention
    shot_target: object = None     # v0.31 telemetry: the enemy this fighter last fired at...
    shot_time: float = -9.0        # ...and when (crossfire between teammates on one target)
    core_time: float = 0           # v0.35 Core mode: seconds inside the open Core
    bullet_speed: float = 1050     # v0.38: the Sniper's long rifle fires faster rounds
    long_hits: int = 0             # v0.38 telemetry: hits from beyond the rifle's reach (760)
    blasts: int = 0                # v0.39 Grenadier telemetry: grenades that went off ...
    blast_hits: int = 0            # ... enemies they damaged ...
    friendly_damage: float = 0     # ... and damage done to its own team (itself included)
    lunges: int = 0                # v0.40 Melee telemetry: lunges launched ...
    strikes: int = 0               # ... blade strikes (contacts with an enemy at strike speed) ...
    strike_hits: int = 0           # ... that hurt the enemy (not fully stopped by a shield) ...
    strikes_blocked: int = 0       # ... that met a raised shield ...
    strike_damage: float = 0       # ... and the damage the blade did
    lunge_timer: float = 0         # v0.40 Melee: seconds until the next lunge ...
    strike_timer: float = 0        # ... and the next strike
    lunge_target: object = None
    strike_flash: float = 0        # drawing only: the slash arc ...
    strike_dir: V = field(default_factory=V)   # ... and its direction
    arcs: int = 0                  # v0.41 Shock telemetry: arcs fired ...
    arc_hits: int = 0              # ... that hit an enemy body (not a shield) ...
    jolts: int = 0                 # ... jolts given ...
    jolt_time: float = 0           # ... and the enemy seconds they took away (JOLT_TIME each)
    jolt: float = 0                # v0.41: seconds left of a jolt (no firing, launching or raising a shield) ...
    jolt_guard: float = 0          # ... and until this fighter can be jolted again
    times_jolted: int = 0          # telemetry for every class: jolts taken ...
    jolted_time: float = 0         # ... and seconds spent jolted
    slugs: int = 0                 # v0.42 Slinger telemetry: slugs fired ...
    slug_hits: int = 0             # ... that hit an enemy body ...
    knock_offs: int = 0            # ... and enemies pried off their anchors
    times_knocked: int = 0         # telemetry for every class: times pried off an anchor by a slug
    stagger: float = 0             # v0.42: seconds left before a pried fighter can catch a surface again
    grab_blocks: int = 0           # v0.42.1 Slinger telemetry: drifting enemies staggered by a slug ...
    beam_cuts: int = 0             # ... and Healer beams cut
    beam_jam: float = 0            # v0.42.1: seconds left before a Healer hit by a slug can heal again ...
    medkit_spilled: float = 0      # ... and medkit HP it lost to slugs
    slam_by: object = None         # v0.46: the Slinger whose slug staggered this fighter (a wall slam pending) ...
    exposed_by: object = None      # v1.13.1: the Slinger who knocked this fighter loose, while its teammates hit it harder ...
    set_up_left: float = 0         # ... for this many more seconds (v1.13.2) ...
    set_up_damage: float = 0       # ... and the extra damage teammates did through that (part of the Slinger's damage)
    slams: int = 0                 # ... Slinger telemetry: enemies slammed into rock ...
    slam_damage: float = 0         # ... and the damage the slams did
    still_time: float = 0          # v0.42: seconds anchored in one spot (a Slinger breaks up held spots)
    bounce_normal: object = None   # v0.61: the surface of the last missed grip ...
    bounce_time: float = -10       # ... and when (a recovery pulse never points back into it)
    power_charge: float = 0        # v0.70 powers (powers.py): seconds of charge, full at CHARGE_TIME ...
    power_seen: float = 0          # ... damage and healing counted toward it so far ...
    power_requested: bool = False  # ... the player pressed W ...
    power_uses: int = 0            # ... telemetry: powers used, effects landed, their damage and healing
    power_hits: int = 0
    power_damage: float = 0
    power_heal: float = 0
    power_flash: float = 0         # drawing only: the burst when a power fires
    bubble: float = 0              # seconds left of a Healer's or Assault's bubble (invulnerable)
    blood: float = 0               # seconds left of a Melee's blood blade
    ram: float = 0                 # seconds left of a Tank's shield charge
    daze: float = 0                # seconds left dazed by a concussion grenade
    shorted: float = 0             # seconds left a Shock cannot arc (a Sniper's mine)
    drain: float = 0               # seconds left for a Shock's drain arc to land


class World:
    def __init__(self, seed=42, settings=None, map_index=0, teams=None, random_classes='assault', personality=True,
                 draft_seed=None, mode=core_mode.ELIMINATION, powers=True):
        self.seed = seed
        # v0.70: class powers (powers.py). Off plays exactly as v0.69.
        self.powers = powers
        self.mines = []             # v0.70 Sniper mines on the rocks
        # v0.35 match mode: Elimination (as before) or Core (a zone to control; see core_mode.py).
        self.mode = core_mode.normal(mode)
        self.core_control = [0., 0.]   # seconds of sole control per team
        self.core_holder = None        # None, 0, 1 or 'contested' while the Core is open
        self.core_counts = [0, 0]
        self.core_history = []
        # v0.32: personality in decisions (patience, panic). Off plays exactly as v0.31.
        self.personality = personality
        self.mind_rng = random.Random(f'mind-{seed}')   # panic rolls only; never touches the other streams
        self.random_classes = random_classes if random_classes in RANDOM_MODES else 'assault'
        # v0.34: rounds of one match share the draft seed, so a random side keeps its players.
        self.series = None     # dict(id, format, round, rounds) when part of a match series
        self.rng = random.Random(seed)
        self.combat_rng = random.Random(seed+9137)
        self.bullets = []
        self.grenades = []          # v0.39 Grenadier grenades in flight
        self.arcs = []              # v0.41 Shock arcs on screen (drawing only)
        self.rifle_hits = 0
        self.attacks = 0            # v0.61: shots, lunges and blade strikes so far ...
        self.last_attack = 0.0      # ... and when the last one happened (a long quiet sends waiting players hunting)
        self.round_over = False
        self.result = ''
        self.winner = None
        self.kill_feed = []
        self.kill_log = []     # v0.36: every elimination in order, for the match report
        self.mentalities = [0, 0]  # -1 defensive, 0 balanced, +1 aggressive
        self.spacing = [1, 1]
        self.support = [1, 1]
        self.order_history = []
        # v0.30 team call: Hold is today's behaviour; Off teams always hold.
        self.calls = ['Hold', 'Hold']
        self.call_mode = [team_call.OFF, team_call.OFF]
        self.call_since = [-team_call.MIN_HOLD]*2
        self.call_reason = ['', '']
        self.call_history = []
        # v0.31 telemetry: seconds in each call and own fighters lost under it, per team.
        self.call_seconds = [dict.fromkeys(team_call.CALLS, 0.) for _ in range(2)]
        self.call_losses = [dict.fromkeys(team_call.CALLS, 0) for _ in range(2)]
        # v1.13 focus fire: the saved rule, its current pick, and the viewer's order (focus.py).
        self.focus_rule, self.focus_pick, self.focus_order = ['Off', 'Off'], [None, None], [None, None]
        self.focus_since = [0., 0.]
        self.sense_timer = 0
        self.settings = settings or Settings()
        self.time = 0
        self.ticks = 0
        self.collisions = 0
        self.slips = 0
        self.terrain_hits = 0
        self.damaged_terrain = {}
        self.events = []
        self.map_index = map_index
        self.width, self.height = MAP_SIZES[map_index]
        self.map_name, self.islands = make_map(map_index)
        for (center, radius), points in zip(self.islands, POLYGONS.get(map_index, ())):
            self.damaged_terrain[key(center, radius)] = Rock.polygon(center, radius, points)
        self.fighters = []
        for team in range(2):
            for i in range(5):
                f = Fighter(i+1, team, V(RADIUS if team == 0 else self.width-RADIUS, (125+i*112)*self.height/HEIGHT))
                f.normal = V(1 if team == 0 else -1, 0)
                f.direction = 1 if team == 0 else -1
                f.wait = 0.25+i*.19+team*.12
                f.skill = self.rng.uniform(.6, 1)
                f.precision = self.rng.uniform(.7, 1)
                f.accuracy = self.combat_rng.uniform(.65, .95)
                f.gun_timer = .4+i*.13+team*.07
                f.aim = f.normal.copy()
                f.angle = 0 if team == 0 else 180
                self.fighters.append(f)
        roster, self.team_presets = draft_teams(load_roster(), seed if draft_seed is None else draft_seed, teams)
        for f, character in zip(self.fighters, roster):
            apply_character(f, character)
        # Classes never touch the RNG streams, so all-Assault matches replay exactly as before.
        for side in (0, 1):
            classes = lineup_classes(self.team_presets[side], roster[side*5:side*5+5], self.random_classes)
            for f, cls in zip(self.fighters[side*5:side*5+5], classes):
                apply_class(f, cls)
            # Roles do not touch the RNG either; Free (the default) is the pre-v0.28 behaviour.
            for f, role, lane in zip(self.fighters[side*5:side*5+5], preset_roles(self.team_presets[side]),
                                     preset_sides(self.team_presets[side])):
                f.role, f.side = role, lane
                f.home = home_spot(self, side, f.pos.y)
            team = self.fighters[side*5:side*5+5]
            by_id = {f.character_id: f for f in team}
            for f, partner in zip(team, preset_partners(self.team_presets[side], [f.fighter_class for f in team])):
                f.partner = by_id.get(partner) if f.role == 'Escort' else None
            self.focus_rule[side] = focus.preset_rule(self.team_presets[side])
            self.call_mode[side] = team_call.default_mode(self.team_presets[side])

        for side in (0, 1): flank_lanes(self, side)      # v1.13: after both sides have their roles

    def emit(self, kind, pos, strength=1):
        self.events.append((kind, tuple(pos), strength))

    def set_order(self, team, field, value):
        allowed = {'mentalities': (-1, 0, 1), 'spacing': (0, 1, 2), 'support': (0, 1, 2), 'call_mode': (0, 1)}
        if team not in (0, 1) or field not in allowed or value not in allowed[field]:
            raise ValueError('Invalid team instruction')
        if getattr(self, field)[team] == value: return
        if field == 'call_mode': team_call.set_mode(self, team, value)
        else: getattr(self, field)[team] = value
        self.order_history.append(dict(t=self.time, team=team, instruction=field, value=value))
        self.sense_timer = 0
        for f in self.fighters:
            if f.team == team:
                f.think_timer, f.intent_since = 0, -10
                f.planned_route = []

    def chip_terrain(self, index, impact, blast_radius=6):
        center, radius = self.islands[index]
        rock_key = key(center, radius)
        rock = self.damaged_terrain.get(rock_key)
        if rock is None:
            rock = self.damaged_terrain[rock_key] = Rock(center, radius)
        removed, flakes = rock.carve(impact, blast_radius)
        if not rock.mask.count():
            self.islands.pop(index)
        self.terrain_hits += 1
        self.emit('terrain', impact, max(.3, min(3, removed/40)))
        for point, area in flakes:
            self.emit('flake', point, max(3, min(35, math.sqrt(area/math.pi))))
        for f in self.fighters:
            if f.alive and f.state in ('anchored', 'sliding'):
                wall = min(f.pos.x-RADIUS, self.width-RADIUS-f.pos.x,
                           f.pos.y-RADIUS, self.height-RADIUS-f.pos.y) < 1
                supported = wall or self.terrain_support(f.pos)
                if not supported:
                    f.state = 'drifting'
                    f.last = 'Anchor chipped away'

    def terrain_support(self, point):
        for center, radius in self.islands:
            rock = self.damaged_terrain.get(key(center, radius))
            if rock:
                if (point-center).length() < radius+RADIUS+3 and rock.overlap(point, RADIUS+2): return True
            elif abs((point-center).length()-radius-RADIUS) < 2: return True
        return False

    def take_control(self, index=None):
        for f in self.fighters:
            f.human = False
            f.move_input.update(0, 0)
            f.trigger = f.launch_requested = f.reload_requested = False
            f.shield_wanted = False
            f.think_timer = 0
            f.hold_anchor = False
        if index is not None and not self.round_over and self.fighters[index].alive:
            f = self.fighters[index]
            f.human = True
            f.aim_point = f.pos+V(1, 0).rotate(f.angle)*150

    def ray_surface(self, origin, direction):
        """First contact of the fighter center with expanded solid geometry."""
        best = math.hypot(self.width, self.height)+1
        for axis, limit in ((0, self.width), (1, self.height)):
            if abs(direction[axis]) > 1e-8:
                edge = limit-RADIUS if direction[axis] > 0 else RADIUS
                t = (edge-origin[axis])/direction[axis]
                if t > .1:
                    best = min(best, t)
        fraction, _ = first_hit(self, origin, origin+direction*best, RADIUS)
        if fraction is not None and fraction*best > .1:
            best *= fraction
        return origin+direction*best, best

    def launch(self, f, manual_heading=None):
        if manual_heading is not None:
            if manual_heading.length_squared() < 1 or manual_heading.normalize().dot(f.normal) < .1:
                f.last = 'Aim away from the surface to launch'
                return
        if f.pos.x < 45 and f.direction == -1:
            f.direction = 1
            f.laps += 1
        elif f.pos.x > self.width-45 and f.direction == 1:
            f.direction = -1
            f.laps += 1
        best = None
        candidates = []
        for i in range(60 if manual_heading is None else 0):
            heading = V(1, 0).rotate(i*6+self.rng.uniform(-3, 3))
            if heading.dot(f.normal) < .23:
                continue
            target, distance = self.ray_surface(f.pos+f.normal*.3, heading)
            progress = (target.x-f.pos.x)*f.direction
            lane = abs(target.y-self.height/2)
            score = progress*.9+min(distance, 450)*.15-lane*self.settings.traffic*(.15+.6*f.aggression)
            tactical_score = destination_score(self, f, target, distance) if self.settings.shooting else None
            if tactical_score is not None:
                score = tactical_score+progress*.08
            score += self.rng.uniform(-1, 1)*(160-100*f.judgment)
            candidates.append((score, heading, target, distance))
            if best is None or score > best[0]:
                best = score, heading, target
        f.planned_route = []
        if manual_heading is None and candidates and self.settings.shooting:
            best, f.planned_route = choose_route(self, f, candidates)
        heading = manual_heading.normalize() if manual_heading is not None else (best[1] if best else f.normal.copy())
        heading = heading.rotate(self.rng.uniform(-1, 1)*(1-f.precision)*16)
        if heading.dot(f.normal) < .1:
            heading = f.normal.copy()
        f.goal, _ = self.ray_surface(f.pos+f.normal*.4, heading)
        f.pos += f.normal*.5
        f.vel = heading*self.settings.power*f.launch_multiplier*self.rng.uniform(.82, 1.12)
        f.state = 'drifting'
        f.cooldown = .13
        f.launches += 1
        f.last = ('Two-leg route; reassess after landing' if len(f.planned_route) > 1 else
                  ('Push-off: '+f.intention if self.settings.shooting else 'Pushing toward the far side'))
        f.spin = self.rng.uniform(-55, 55)
        self.emit('launch', f.pos, .7)

    def surface_hit(self, f, normal):
        if f.slam_by is not None and sling.slam(self, f, normal): return     # v0.46: slammed down, no catch
        inward = -f.vel.dot(normal)
        if inward <= 0:
            return
        speed = f.vel.length()
        incidence = inward/max(speed, 1)
        tangent = f.vel+inward*normal
        grip = self.settings.grip*f.skill
        chance = max(.03, min(.97, .13+grip*.99+incidence*.30-speed/1150))
        # v0.61: a slow bump (a drifter nudged by a recovery pulse) always grabs the surface, so a fighter can
        # no longer jitter in a crater or against a wall, bouncing off and pulsing back into it.
        if speed < SURE_GRIP or (f.cooldown <= 0 and self.rng.random() < chance):
            f.normal = normal
            f.vel = tangent*(1-grip)*.6
            f.state = 'sliding' if f.vel.length() > 23 else 'anchored'
            f.wait = anchor_wait(self, f, self.rng.uniform(.24, .65)*(1.3-.6*f.aggression))
            f.catches += 1
            f.last = f'Catch: {speed:.0f} px/s, {math.degrees(math.acos(min(1, incidence))):.0f} deg'
            self.emit('catch', f.pos, .65)
            if f.state == 'anchored':
                f.vel.update(0, 0)
        else:
            f.vel = tangent*.97+normal*inward*self.settings.bounce
            f.state = 'drifting'
            f.spin += self.rng.uniform(-160, 160)
            f.last = 'Missed grip / ricochet'
            f.cooldown = .10
            f.bounce_normal, f.bounce_time = normal.copy(), self.time
            self.slips += 1
            self.emit('slip', f.pos, min(1.5, speed/300))

    def constrain(self, f, respond=True):
        contacts = []
        for axis, bound in ((0, self.width), (1, self.height)):
            if f.pos[axis] < RADIUS:
                f.pos[axis] = RADIUS
                n = V(); n[axis] = 1
                contacts.append(n)
            elif f.pos[axis] > bound-RADIUS:
                f.pos[axis] = bound-RADIUS
                n = V(); n[axis] = -1
                contacts.append(n)
        for center, radius in self.islands:
            delta = f.pos-center
            rock = self.damaged_terrain.get(key(center, radius))
            if rock:
                if delta.length_squared() < (radius+RADIUS+2)**2:
                    n = rock.resolve(f.pos, RADIUS)
                    if n is not None: contacts.append(n)
                continue
            if delta.length_squared() < (radius+RADIUS)**2:
                n = delta.normalize() if delta.length_squared() else V(1, 0)
                f.pos = center+n*(radius+RADIUS)
                contacts.append(n)
        if respond:
            for n in contacts:
                self.surface_hit(f, n)

    def slide(self, f, dt):
        f.vel *= math.exp(-(4+7*self.settings.grip)*dt)
        f.pos += f.vel*dt
        for center, radius in self.islands:
            if key(center, radius) in self.damaged_terrain:
                continue
            delta = f.pos-center
            if abs(delta.length()-(radius+RADIUS)) < 4:
                f.normal = delta.normalize()
                f.pos = center+f.normal*(radius+RADIUS)
                f.vel -= f.normal*f.vel.dot(f.normal)
                break
        self.constrain(f, False)
        wall = min(f.pos.x-RADIUS, self.width-RADIUS-f.pos.x, f.pos.y-RADIUS, self.height-RADIUS-f.pos.y) < 2
        if not wall and not self.terrain_support(f.pos):
            f.state = 'drifting'
            return
        if f.vel.length() < 12:
            f.vel.update(0, 0)
            f.state = 'anchored'

    def collide_players(self):
        for i, a in enumerate(self.fighters):
            for b in self.fighters[i+1:]:
                if not a.alive or not b.alive:
                    continue
                delta = b.pos-a.pos
                if abs(delta.x) >= 2*RADIUS or abs(delta.y) >= 2*RADIUS: continue
                dist = delta.length()
                if dist >= 2*RADIUS:
                    continue
                n = delta/dist if dist > 1e-8 else V(0, 1)
                overlap = 2*RADIUS-dist
                closing = (b.vel-a.vel).dot(n)
                # A braced heavy Tank shrugs off weak bumps and acts as a wall for that contact.
                a_held = a.mass > 1 and a.state != 'drifting' and -closing < ANCHOR_HOLD
                b_held = b.mass > 1 and b.state != 'drifting' and -closing < ANCHOR_HOLD
                if a_held and b_held: a_held = b_held = False
                inv_a = 0 if a_held else 1/a.mass
                inv_b = 0 if b_held else 1/b.mass
                # Inverse-mass split; equal masses give exactly the old 50/50 result.
                share = inv_a/(inv_a+inv_b)
                if not a_held: a.pos -= n*(overlap*share+.01)
                if not b_held: b.pos += n*(overlap*(1-share)+.01)
                for f, held in ((a, a_held), (b, b_held)):
                    if f.state != 'drifting' and not held:
                        f.state = 'drifting'
                        f.last = 'Dislodged from anchor'
                if closing >= 0:
                    continue
                impulse = -(1+self.settings.bounce)*closing/(inv_a+inv_b)
                a.vel -= n*(impulse*inv_a)
                b.vel += n*(impulse*inv_b)
                for f, sign, inv in ((a, -1, inv_a), (b, 1, inv_b)):
                    f.flash = .24
                    if not inv:
                        f.last = 'Braced against a body collision'
                        f.braced_bumps += 1
                        continue
                    f.state = 'drifting'
                    f.cooldown = .16
                    f.spin += sign*min(350, impulse*inv*1.2)
                    f.last = 'Body collision - recovering'
                if 'Melee' in (a.fighter_class, b.fighter_class) and a.team != b.team and self.settings.shooting:
                    melee.strike_contact(self, a, b, -closing)      # v0.40: a blade strike (after the bounce)
                if (a.ram > 0 or b.ram > 0) and a.team != b.team and self.settings.shooting:
                    for tank, victim in ((a, b), (b, a)):        # v0.70: a Tank's shield charge lands
                        if tank.ram > 0: powers.ram(self, tank, victim, -closing)
                if -closing > 18:
                    self.collisions += 1
                    self.emit('collision', (a.pos+b.pos)*.5, min(2, -closing/250))

    def step(self, dt=STEP):
        if self.round_over:
            self.events = []
            return
        self.time += dt
        self.ticks += 1
        self.events = []
        self.sense_timer -= dt
        if self.settings.shooting and self.sense_timer <= 0:
            observe_all(self)
            self.sense_timer = .35
        team_call.update(self)
        focus.update(self)
        previous_positions = {id(f): f.pos.copy() for f in self.fighters}
        for f in self.fighters:
            if not f.alive:
                f.death_age += dt
                f.pos += f.vel*dt
                f.angle += f.spin*dt
                continue
            f.cooldown = max(0, f.cooldown-dt)
            f.flash = max(0, f.flash-dt)
            if f.jolt_guard > 0: shock.tick(f, dt)     # v0.41: a jolt stops launching and thrusters
            if f.stagger > 0 or f.beam_jam > 0: sling.tick(f, dt)   # v0.42: hit by a slug
            if f.exposed_by is not None: sling.tick_set_up(f, dt)   # v1.13.1: a Slinger's teammates hit it harder
            assess(self, f, dt, observed=True)
            if f.fighter_class == 'Melee':     # v0.40: lunge timers, and a lunge if one is on
                melee.tick(f, dt)
                melee.try_lunge(self, f)
            if self.powers: powers.update(self, f, dt)       # v0.70: charge, timers, and a power if one is due
            if f.human:
                if f.launch_requested and f.state in ('anchored', 'sliding') and f.jolt <= 0:
                    self.launch(f, f.aim_point-f.pos)
                f.launch_requested = False
                if f.state == 'drifting' and f.move_input.length_squared() and f.jolt <= 0:
                    thrust = f.move_input.normalize()*90*dt
                    # A small correction thruster, not instant velocity steering.
                    if f.vel.length() < 600 or thrust.dot(f.vel) < 0:
                        f.vel += thrust
            if f.state == 'anchored':
                f.wait -= dt
                if f.wait <= 0 and not f.human and not f.hold_anchor and f.jolt <= 0:
                    self.launch(f)
            elif f.state == 'sliding':
                self.slide(f, dt)
            else:
                f.pos += f.vel*dt
                self.constrain(f)
                if not f.human and f.state == 'drifting' and f.vel.length() < 65 and f.cooldown <= 0 and f.jolt <= 0:
                    # Small explicit recovery pulse prevents endless low-energy drifts.
                    heading = V(f.direction, (self.height/2-f.pos.y)/self.height).normalize()
                    # v0.61: never back into the surface just bounced off.
                    n = f.bounce_normal
                    if n is not None and self.time-f.bounce_time < 1 and heading.dot(n) < 0:
                        heading -= 2*heading.dot(n)*n
                    f.vel += heading*75
                    f.cooldown = 1.8
                    f.last = 'Small recovery thruster pulse'
                    self.emit('launch', f.pos, .35)
            f.angle += f.spin*dt
            f.still_time = f.still_time+dt if f.state == 'anchored' else 0
            if f.state != 'drifting':
                f.spin *= math.exp(-8*dt)
            if self.ticks % 5 == 0:
                f.trail.append(tuple(f.pos))
                f.trail = f.trail[-24:]
        for _ in range(3):
            self.collide_players()
            for f in self.fighters:
                if f.alive:
                    self.constrain(f)
        accumulate(self, dt)
        if self.mines: powers.update_mines(self)
        update_shields(self, dt)
        update_bullets(self, dt, previous_positions)
        if self.grenades: update_grenades(self, dt, previous_positions)
        update_healing(self, dt)
        update_rifles(self, dt)
        attacks = sum(f.shots+f.lunges+f.strike_hits for f in self.fighters)
        if attacks != self.attacks: self.attacks, self.last_attack = attacks, self.time
        if self.arcs: shock.fade_arcs(self, dt)
        if self.settings.shooting:
            alive = [sum(f.alive and f.team == t for f in self.fighters) for t in (0, 1)]
            taker = core_mode.update(self, dt) if self.mode == core_mode.CORE and 0 not in alive else None
            if taker is not None:
                self.round_over, self.winner = True, taker
                self.result = ('CYAN' if taker == 0 else 'CORAL')+' TAKES THE CORE'
                return
            # Let already-fired bullets settle, allowing a final trade or draw.
            if (0 in alive and not self.bullets and not self.grenades) or self.time >= 120:
                self.round_over = True
                core_win = core_mode.time_winner(self) if self.mode == core_mode.CORE else None
                if 0 in alive and alive[0] != alive[1]:
                    self.winner = 0 if alive[0] else 1
                    self.result = ('CYAN' if self.winner == 0 else 'CORAL')+' WINS'
                elif self.time >= 120 and 0 not in alive and core_win is not None:
                    self.winner = core_win
                    self.result = ('CYAN' if core_win == 0 else 'CORAL')+' WINS ON CORE TIME'
                elif self.mode == core_mode.CORE and self.time >= 120 and 0 not in alive:
                    self.result = 'DRAW / CORE LEVEL'
                else:
                    self.result = 'DRAW / TIME LIMIT' if self.time >= 120 else 'DRAW / DOUBLE ELIMINATION'

    def friendly_damage(self, victim, attacker, damage):
        """v0.39: a teammate's blast (or the Grenadier's own). It hurts and can eliminate, but is no kill
        and reveals nothing; the kill log marks it friendly."""
        if not victim.alive or victim.bubble > 0: return        # v0.70: a bubble takes nothing
        applied = min(victim.health, damage)
        victim.health -= applied
        victim.damage_taken += applied
        victim.last_damage_time = self.time
        attacker.friendly_damage += applied
        if victim.health <= 0:
            victim.rescue_by = None
            self.call_losses[victim.team][self.calls[victim.team]] += 1
            victim.alive = False
            victim.state = 'dead'
            victim.last = 'Caught in own blast' if victim is attacker else 'Caught in '+attacker.short_name+"'s blast"
            victim.died_at = self.time
            victim.muzzle = 0
            victim.spin += 120
            self.kill_feed.append((attacker.short_name, victim.short_name+' (own team)'))
            self.kill_feed = self.kill_feed[-4:]
            self.kill_log.append(dict(t=round(self.time, 2), killer=attacker.character_id, victim=victim.character_id,
                                      team=attacker.team, friendly=True))
            self.emit('death', victim.pos, 2)

    def damage_fighter(self, victim, attacker, damage, blade=False, arc=False, slug=False, blast=False):
        if not victim.alive:
            return
        if victim.bubble > 0:
            self.emit('shield', victim.pos, .5)        # v0.70: the bubble takes the hit
            return
        # v0.40.1 armour: not against blades or (v1.13.0, the user) blasts.
        if victim.fighter_class == 'Melee' and not (blade or blast): damage *= MELEE_ARMOUR
        plain = min(victim.health, damage)
        damage *= sling.set_up(victim, attacker)       # v1.13.1: more from a Slinger's teammates
        applied = min(victim.health, damage)
        extra = applied-plain if applied > plain else 0
        if extra:                                      # the extra counts as the Slinger's own damage (the user)
            victim.exposed_by.set_up_damage += extra
            victim.exposed_by.damage += extra
        register_hit(self, victim, attacker)
        if victim.reload > 0: victim.tactical['reload_damage'] += applied
        victim.health -= applied
        victim.damage_taken += applied
        victim.last_damage_time = self.time
        attacker.damage += applied-extra
        if victim.health <= 0:
            victim.rescue_by = None
            attacker.kills_by_class[victim.fighter_class] = attacker.kills_by_class.get(victim.fighter_class, 0)+1
            if not nearby_allies(self, victim): victim.tactical['isolated_deaths'] += 1
            self.call_losses[victim.team][self.calls[victim.team]] += 1
            victim.alive = False
            victim.state = 'dead'
            victim.last = ('Cut down by ' if blade else 'Shocked down by ' if arc else 'Flattened by ' if slug
                           else 'Eliminated by ')+attacker.short_name
            victim.died_at = self.time
            victim.muzzle = 0
            victim.spin += 120
            attacker.kills += 1
            self.kill_feed.append((attacker.short_name, victim.short_name))
            self.kill_feed = self.kill_feed[-4:]
            self.kill_log.append(dict(t=round(self.time, 2), killer=attacker.character_id, victim=victim.character_id,
                                      team=attacker.team, **({'blade': True} if blade else {}),
                                      **({'arc': True} if arc else {}), **({'slug': True} if slug else {})))
            self.emit('death', victim.pos, 2)
