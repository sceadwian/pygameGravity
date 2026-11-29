"""Fixed-step zero-gravity movement, independent of display and wall clock."""
from dataclasses import dataclass, field
import math
import random
from pygame import Vector2 as V
from rifle import update_rifles, update_bullets
from characters import load_roster, apply_character
from arena_maps import make_map, MAP_SIZES

WIDTH, HEIGHT = 1060, 700
STEP = 1 / 120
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
    ratings: dict = field(default_factory=dict)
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
    human: bool = False
    move_input: V = field(default_factory=V)
    aim_point: V = field(default_factory=V)
    trigger: bool = False
    launch_requested: bool = False
    reload_requested: bool = False


class World:
    def __init__(self, seed=42, settings=None, map_index=0):
        self.seed = seed
        self.rng = random.Random(seed)
        self.combat_rng = random.Random(seed+9137)
        self.bullets = []
        self.rifle_hits = 0
        self.round_over = False
        self.result = ''
        self.winner = None
        self.kill_feed = []
        self.settings = settings or Settings()
        self.time = 0
        self.ticks = 0
        self.collisions = 0
        self.slips = 0
        self.events = []
        self.map_index = map_index
        self.width, self.height = MAP_SIZES[map_index]
        self.map_name, self.islands = make_map(map_index)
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
        roster = random.Random(seed+310).sample(load_roster(), 10)
        for f, character in zip(self.fighters, roster):
            apply_character(f, character)

    def emit(self, kind, pos, strength=1):
        self.events.append((kind, tuple(pos), strength))

    def take_control(self, index=None):
        for f in self.fighters:
            f.human = False
            f.move_input.update(0, 0)
            f.trigger = f.launch_requested = f.reload_requested = False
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
        for center, radius in self.islands:
            offset = origin-center
            b = offset.dot(direction)
            c = offset.length_squared()-(radius+RADIUS)**2
            disc = b*b-c
            if disc >= 0:
                t = -b-math.sqrt(disc)
                if t > .1:
                    best = min(best, t)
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
        for i in range(60 if manual_heading is None else 0):
            heading = V(1, 0).rotate(i*6+self.rng.uniform(-3, 3))
            if heading.dot(f.normal) < .23:
                continue
            target, distance = self.ray_surface(f.pos+f.normal*.3, heading)
            progress = (target.x-f.pos.x)*f.direction
            lane = abs(target.y-self.height/2)
            score = progress*.9+min(distance, 450)*.15-lane*self.settings.traffic*(.15+.6*f.aggression)
            score += self.rng.uniform(-1, 1)*(160-100*f.judgment)
            if best is None or score > best[0]:
                best = score, heading, target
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
        f.last = 'Pushing toward the far side'
        f.spin = self.rng.uniform(-55, 55)
        self.emit('launch', f.pos, .7)

    def surface_hit(self, f, normal):
        inward = -f.vel.dot(normal)
        if inward <= 0:
            return
        speed = f.vel.length()
        incidence = inward/max(speed, 1)
        tangent = f.vel+inward*normal
        grip = self.settings.grip*f.skill
        chance = max(.03, min(.97, .13+grip*.99+incidence*.30-speed/1150))
        if f.cooldown <= 0 and self.rng.random() < chance:
            f.normal = normal
            f.vel = tangent*(1-grip)*.6
            f.state = 'sliding' if f.vel.length() > 23 else 'anchored'
            f.wait = self.rng.uniform(.24, .65)*(1.3-.6*f.aggression)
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
            delta = f.pos-center
            if abs(delta.length()-(radius+RADIUS)) < 4:
                f.normal = delta.normalize()
                f.pos = center+f.normal*(radius+RADIUS)
                f.vel -= f.normal*f.vel.dot(f.normal)
                break
        self.constrain(f, False)
        if f.vel.length() < 12:
            f.vel.update(0, 0)
            f.state = 'anchored'

    def collide_players(self):
        for i, a in enumerate(self.fighters):
            for b in self.fighters[i+1:]:
                if not a.alive or not b.alive:
                    continue
                delta = b.pos-a.pos
                dist = delta.length()
                if dist >= 2*RADIUS:
                    continue
                n = delta/dist if dist > 1e-8 else V(0, 1)
                overlap = 2*RADIUS-dist
                a.pos -= n*(overlap*.5+.01)
                b.pos += n*(overlap*.5+.01)
                for f in (a, b):
                    if f.state != 'drifting':
                        f.state = 'drifting'
                        f.last = 'Dislodged from anchor'
                closing = (b.vel-a.vel).dot(n)
                if closing >= 0:
                    continue
                impulse = -(1+self.settings.bounce)*closing*.5
                a.vel -= n*impulse
                b.vel += n*impulse
                for f, sign in ((a, -1), (b, 1)):
                    f.state = 'drifting'
                    f.cooldown = .16
                    f.flash = .24
                    f.spin += sign*min(350, impulse*1.2)
                    f.last = 'Body collision - recovering'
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
        previous_positions = {id(f): f.pos.copy() for f in self.fighters}
        for f in self.fighters:
            if not f.alive:
                f.death_age += dt
                f.pos += f.vel*dt
                f.angle += f.spin*dt
                continue
            f.cooldown = max(0, f.cooldown-dt)
            f.flash = max(0, f.flash-dt)
            if f.human:
                if f.launch_requested and f.state in ('anchored', 'sliding'):
                    self.launch(f, f.aim_point-f.pos)
                f.launch_requested = False
                if f.state == 'drifting' and f.move_input.length_squared():
                    thrust = f.move_input.normalize()*90*dt
                    # A small correction thruster, not instant velocity steering.
                    if f.vel.length() < 600 or thrust.dot(f.vel) < 0:
                        f.vel += thrust
            if f.state == 'anchored':
                f.wait -= dt
                if f.wait <= 0 and not f.human:
                    self.launch(f)
            elif f.state == 'sliding':
                self.slide(f, dt)
            else:
                f.pos += f.vel*dt
                self.constrain(f)
                if not f.human and f.state == 'drifting' and f.vel.length() < 65 and f.cooldown <= 0:
                    # Small explicit recovery pulse prevents endless low-energy drifts.
                    heading = V(f.direction, (self.height/2-f.pos.y)/self.height).normalize()
                    f.vel += heading*75
                    f.cooldown = 1.8
                    f.last = 'Small recovery thruster pulse'
                    self.emit('launch', f.pos, .35)
            f.angle += f.spin*dt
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
        update_bullets(self, dt, previous_positions)
        update_rifles(self, dt)
        if self.settings.shooting:
            alive = [sum(f.alive and f.team == t for f in self.fighters) for t in (0, 1)]
            # Let already-fired bullets settle, allowing a final trade or draw.
            if (0 in alive and not self.bullets) or self.time >= 120:
                self.round_over = True
                if 0 in alive and alive[0] != alive[1]:
                    self.winner = 0 if alive[0] else 1
                    self.result = ('CYAN' if self.winner == 0 else 'CORAL')+' WINS'
                else:
                    self.result = 'DRAW / TIME LIMIT' if self.time >= 120 else 'DRAW / DOUBLE ELIMINATION'

    def damage_fighter(self, victim, attacker, damage):
        if not victim.alive:
            return
        applied = min(victim.health, damage)
        victim.health -= applied
        attacker.damage += applied
        if victim.health <= 0:
            victim.alive = False
            victim.state = 'dead'
            victim.last = 'Eliminated by '+attacker.short_name
            victim.died_at = self.time
            victim.muzzle = 0
            victim.spin += 120
            attacker.kills += 1
            self.kill_feed.append((attacker.short_name, victim.short_name))
            self.kill_feed = self.kill_feed[-4:]
            self.emit('death', victim.pos, 2)
