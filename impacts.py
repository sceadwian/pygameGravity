"""v0.62 impacts: what the screen shows when something happens. Drawing only: built from the world's
events after each step, never read by the simulation, so matches, replays and sweeps are unchanged.

Each event kind has its own look:
- hit: a spray of sparks out of the far side of the body, away from the shot, and a small bright pop
- spark: a few small sparks (a bullet glancing off something)
- terrain: a dust puff and stone chips thrown out of the crater, away from the rock
- blast: a fast shockwave ring, a glow, burning debris and smoke; an optional small screen shake
- shield: a quick ripple where the shot met the shield; shield_break: the shield shatters into shards
- death: a burst, slow-fading embers and a dim ring left behind
- jolt, knock and the movement events keep the earlier ring-and-puff look, smaller

Settings (saved with the team presets): Effects Full, Light (fewer pieces) or Off (no impact effects),
and Screen shake on blasts, off by default. Hard caps keep a pile-up cheap: at most MAX_PIECES pieces and
MAX_RINGS rings at once, the oldest dropped first.
"""
import math
import random
from pygame import Vector2 as V

LEVELS = ('full', 'light', 'off')
LEVEL_NAMES = dict(full='Full', light='Light', off='Off')
DEFAULT_LEVEL = 'full'
MAX_PIECES = {'full': 360, 'light': 160, 'off': 0}
MAX_RINGS = {'full': 48, 'light': 24, 'off': 0}
BG = (12, 19, 32)          # the arena floor: pieces fade toward it

COLORS = {'launch': (104, 168, 227), 'catch': (98, 240, 182), 'slip': (255, 193, 103),
          'collision': (255, 235, 196), 'hit': (255, 90, 105), 'spark': (244, 207, 134),
          'death': (255, 75, 94), 'terrain': (173, 153, 121), 'shield': (240, 196, 110),
          'shield_break': (255, 226, 160), 'blast': (255, 150, 70), 'jolt': (190, 150, 255),
          'knock': (214, 232, 92), 'power': (255, 236, 150), 'mine': (150, 196, 255), 'mine_heal': (120, 235, 160),
          'concussion': (255, 138, 92)}
HOT = (255, 244, 214)       # bright cores
SMOKE = (112, 116, 124)
DUST = (176, 158, 126)
CHIP = (112, 124, 136)


def fade(color, k):
    """color at strength k (1 = full, 0 = the arena floor)."""
    k = max(0.0, min(1.0, k))
    return tuple(int(b+(c-b)*k) for c, b in zip(color, BG))


def next_level(level):
    return LEVELS[(LEVELS.index(level)+1) % len(LEVELS)] if level in LEVELS else DEFAULT_LEVEL


class Piece:
    """One moving bit: kind 'spark' (a streak), 'dust' (a growing soft dot), 'chip' (a tumbling square),
    'ember' (a glowing dot that cools)."""
    __slots__ = ('pos', 'vel', 'life', 'span', 'color', 'kind', 'size', 'drag')

    def __init__(self, pos, vel, span, color, kind, size=2.0, drag=0.0):
        self.pos, self.vel, self.life, self.span = V(pos), V(vel), span, span
        self.color, self.kind, self.size, self.drag = color, kind, size, drag


class Effects:
    def __init__(self, level=DEFAULT_LEVEL, shake=False, seed=8):
        self.level = level if level in LEVELS else DEFAULT_LEVEL
        self.shake_on = bool(shake)
        self.rng = random.Random(seed)       # visual only; never the world's random numbers
        self.pieces = []
        self.rings = []                      # [pos, age, span, color, start radius, growth px/s, width]
        self.shake = 0.0                     # seconds of shake left
        self.shake_power = 0.0

    def clear(self):
        self.pieces.clear()
        self.rings.clear()
        self.shake = 0.0

    # ---- spawning -------------------------------------------------------------------------------
    def count(self, n):
        """How many pieces to make: all of them on Full, about half on Light (at least one)."""
        if self.level == 'off': return 0
        return int(n) if self.level == 'full' else max(1, int(n*.45))

    def ring(self, pos, color, span=.4, radius=8, growth=65, width=1):
        if self.level != 'off': self.rings.append([V(pos), 0.0, span, color, radius, growth, width])

    def spray(self, pos, n, color, kind, speed, span, direction=None, cone=180, size=2.0, drag=0.0):
        r = self.rng
        for _ in range(self.count(n)):
            heading = (direction.rotate(r.uniform(-cone, cone)) if direction is not None
                       else V(1, 0).rotate(r.uniform(0, 360)))
            self.pieces.append(Piece(pos, heading*r.uniform(*speed), span*r.uniform(.7, 1.15), color, kind,
                                     size*r.uniform(.7, 1.3), drag))

    def add(self, world, kind, pos, strength=1.0):
        """Effects for one world event."""
        if self.level == 'off' or kind == 'flake': return
        pos = V(pos)
        color = COLORS.get(kind, HOT)
        if kind == 'hit':
            away = self.away_from_shot(world, pos)
            exit_at = pos+away*22 if away is not None else pos      # the far side of the body (radius 11)
            self.ring(pos, HOT, .16, 3, 55*strength, 2)
            self.spray(exit_at, 9*strength, color, 'spark', (90, 260), .3, away, 32)
            self.spray(exit_at, 4*strength, HOT, 'spark', (60, 160), .2, away, 50)
        elif kind == 'spark':
            self.spray(pos, 4, color, 'spark', (70, 190), .2)
        elif kind == 'terrain':
            out = self.out_of_rock(world, pos)
            self.spray(pos, 5+3*strength, DUST, 'dust', (15, 55), .7, out, 70, 3.0, 2.2)
            self.spray(pos, 3+2*strength, CHIP, 'chip', (80, 210), .55, out, 45, 2.5, .8)
        elif kind in ('blast', 'mine'):      # v0.70: a Sniper's mine bursts like a small blast
            self.ring(pos, HOT, .32, 10, 420, 3)                 # the shockwave
            self.ring(pos, color, .5, 6, 170, 2)
            self.spray(pos, 16, color, 'ember', (60, 300), .75, size=2.6, drag=1.6)
            self.spray(pos, 10, SMOKE, 'dust', (20, 90), 1.2, size=5.0, drag=1.8)
            self.spray(pos, 6, CHIP, 'chip', (120, 330), .6, size=3.0, drag=.6)
            if self.shake_on: self.shake, self.shake_power = .32, 4.0*min(1.5, strength/3)
        elif kind == 'mine_heal':            # v1.13.0: a mine that heals: soft green, no smoke, no shake
            self.ring(pos, color, .6, 10, 150, 2)
            self.ring(pos, HOT, .3, 6, 90, 1)
            self.spray(pos, 12, color, 'ember', (30, 120), .8, size=2.4, drag=1.6)
        elif kind == 'shield':
            self.ring(pos, color, .22, 4, 70, 2)
            self.ring(pos, HOT, .14, 2, 40, 1)
            self.spray(pos, 3, color, 'spark', (40, 120), .18)
        elif kind == 'shield_break':
            self.ring(pos, color, .5, 14, 140, 2)
            self.spray(pos, 12, color, 'chip', (90, 260), .7, size=3.2, drag=1.0)
            self.spray(pos, 6, HOT, 'spark', (120, 280), .3)
        elif kind == 'death':
            self.ring(pos, HOT, .3, 6, 160, 2)
            self.ring(pos, color, 1.1, 10, 35, 1)                # the dim ring left behind
            self.spray(pos, 14, color, 'ember', (30, 150), 1.0, size=2.4, drag=1.4)
            self.spray(pos, 6, HOT, 'spark', (80, 220), .3)
        else:      # jolt, knock and the movement events: the earlier ring-and-puff look
            self.ring(pos, color, .4, 8, 65*strength, 1)
            self.spray(pos, 5*strength, color, 'spark', (25, 130), .3)
        if len(self.pieces) > MAX_PIECES[self.level]: del self.pieces[:len(self.pieces)-MAX_PIECES[self.level]]
        if len(self.rings) > MAX_RINGS[self.level]: del self.rings[:len(self.rings)-MAX_RINGS[self.level]]

    @staticmethod
    def away_from_shot(world, pos):
        """A hit lands on the body's surface facing the shooter: the spray leaves through the far side."""
        body = min((f for f in world.fighters if f.alive or f.death_age < .1),
                   key=lambda f: (f.pos-pos).length_squared(), default=None)
        if body is None: return None
        d = body.pos-pos
        return d.normalize() if d.length_squared() > 1 else None

    @staticmethod
    def out_of_rock(world, pos):
        """Dust and chips fly out of the crater, away from the rock's centre."""
        best = min(world.islands, key=lambda cr: (V(cr[0])-pos).length()-cr[1], default=None)
        if best is None: return None
        d = pos-V(best[0])
        return d.normalize() if d.length_squared() > 1 else None

    # ---- time and drawing -----------------------------------------------------------------------
    def update(self, dt):
        if dt <= 0: return
        kept = []
        for p in self.pieces:
            p.life -= dt
            if p.life <= 0: continue
            if p.drag: p.vel *= math.exp(-p.drag*dt)
            p.pos += p.vel*dt
            kept.append(p)
        self.pieces = kept
        for r in self.rings: r[1] += dt
        self.rings = [r for r in self.rings if r[1] < r[2]]
        self.shake = max(0.0, self.shake-dt)

    def offset(self):
        """The screen-shake offset for this frame (none unless shake is on and a blast just went off)."""
        if not self.shake_on or self.shake <= 0: return V()
        k = self.shake/.32*self.shake_power
        return V(self.rng.uniform(-k, k), self.rng.uniform(-k, k))

    def draw_rings(self, canvas, offset):
        for pos, age, span, color, radius, growth, width in self.rings:
            k = 1-age/span
            canvas.circle(fade(color, k), offset+pos, max(1, int(radius+age*growth)), max(1, round(width*k+.4)))

    def draw_pieces(self, canvas, offset):
        for p in self.pieces:
            k = p.life/p.span
            at = offset+p.pos
            if p.kind == 'spark':
                canvas.line(fade(p.color, k), at, at-p.vel*.04, 2 if k > .5 else 1)
            elif p.kind == 'dust':
                canvas.circle(fade(p.color, .25+.6*k), at, max(1, int(p.size*(1.8-k))))
            elif p.kind == 'chip':
                s = max(1, int(p.size*(.5+.5*k)))
                canvas.rect(fade(p.color, .4+.6*k), (at.x-s/2, at.y-s/2, s, s))
            else:     # ember: hot when new, cooling to its colour, then fading
                color = tuple(int(h+(c-h)*min(1, (1-k)*2.5)) for h, c in zip(HOT, p.color))
                canvas.circle(fade(color, k), at, max(1, int(p.size*(.5+.5*k))))
