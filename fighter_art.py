"""Fighter bodies seen from above (v0.25.0). Drawing only: nothing here touches the simulation.

A fighter is a helmet with a visor, shoulders in the team colour, arms and a weapon that follow
the aim, class gear on the back, and legs that show the physics: towards the wall when anchored,
trailing in flight, spread in a tumble, limp when down. Reactions (v0.27): a flinch away from a
hit, the reload with a spent magazine drifting off, and a blinking amber cross on an empty medkit.

Coordinates inside a body: x = forward (where the fighter aims), y = the fighter's left.
Angles in that frame: 0 forward, 90 left, 180 back, -90 right. Lengths are arena units; the hit
circle has radius 11. Each body is drawn supersampled on a small surface and scaled down,
which gives smooth edges at any window size.
"""
import math
import pygame as pg

SS = 3                     # supersampling factor
BODY = 1.0                 # size A, agreed 2026-12-02: shoulders about the width of the hit circle

OUTLINE = (8, 12, 22)
VISOR = (14, 22, 36)
GLINT = (210, 245, 255)
MAG = (150, 164, 186)
SPARK = (255, 240, 190)
EMPTY_ON, EMPTY_OFF = (255, 190, 80), (120, 110, 96)   # Healer cross while the medkit restocks
GUN = (92, 106, 126)
GUN_HI = (196, 208, 220)
GLOVE = (30, 38, 52)
DARK = (24, 32, 46)
GRAY = (22, 28, 40)
FLASH = (240, 246, 252)
PLATE_ALT = (196, 208, 226)   # Tank plates on a team coloured like the usual gold plates

# Each pose: default leg direction, leg length, spread between the legs, and what the arms do.
POSES = {
    'anchored': dict(legs=(-90, 6.5, 26), arms='rifle'),
    'pushoff':  dict(legs=(180, 13.0, 8), arms='tuck'),
    'drifting': dict(legs=(180, 9.5, 30), arms='rifle'),
    'catch':    dict(legs=(-90, 4.5, 40), arms='reach'),
    'skid':     dict(legs=(-120, 7.5, 34), arms='drag'),
    'tumble':   dict(legs=(160, 10.0, 80), arms='spread'),
    'down':     dict(legs=(170, 9.0, 55), arms='loose'),
}
GROUNDED = ('anchored', 'catch', 'skid')

BUILD = {   # shoulder half-width, shoulder radius, helmet radius, weapon length, shoulder plate radius
    'Assault': dict(sw=5.4, sr=3.1, hr=4.9, rifle=15.0, pad=0),
    'Healer':  dict(sw=5.3, sr=3.1, hr=4.9, rifle=11.0, pad=0),
    'Tank':    dict(sw=6.8, sr=3.7, hr=5.0, rifle=13.0, pad=3.3),
    'Sniper':  dict(sw=5.2, sr=3.0, hr=4.8, rifle=20.0, pad=0),     # v0.38: long rifle with a scope
    'Grenadier': dict(sw=5.8, sr=3.3, hr=4.9, rifle=11.5, pad=0),   # v0.39: short, fat launcher
    'Melee':   dict(sw=5.9, sr=3.4, hr=4.9, rifle=14.0, pad=0),     # v0.40: a blade, no gun
    'Shock':   dict(sw=5.5, sr=3.1, hr=4.9, rifle=12.5, pad=0),     # v0.41: a stubby arc projector
    'Slinger': dict(sw=5.7, sr=3.2, hr=4.9, rifle=12.0, pad=0),     # v0.42: a thick, short sling gun
}
SCOPE = (58, 68, 86)
SHELL = (96, 104, 84)
LENS = (150, 196, 255)
STEEL = (214, 224, 236)
HILT = (70, 58, 52)
CELL = (64, 58, 92)        # v0.41 Shock: the power cell on the back ...
ARC_GLOW = (214, 190, 255)  # ... and the arc's glow at the emitter
POUCH = (92, 84, 62)       # v0.42 Slinger: the slug pouch on the back ...
SLUG = (150, 154, 160)     # ... and the slugs in it
PATTERNS = ('stripe', 'split', 'chevron', 'band', 'dots', 'plain', 'cross', 'ring', 'quarters', 'twin', 'cap', 'spot')


def mix(a, b, t):
    return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))


def kit_for(color, trim=None, pattern='stripe'):
    """The team kit: main colour, trim colour (None: a darker shade of the main colour), helmet pattern."""
    return dict(primary=tuple(color), trim=tuple(trim) if trim else mix(color, (12, 18, 30), .62), pattern=pattern)


def unit(angle, length=1.0):
    r = math.radians(angle)
    return pg.Vector2(math.cos(r), math.sin(r))*length


def angle_of(vector):
    return math.degrees(math.atan2(vector.y, vector.x))


def local_angle(screen_angle, facing):
    """A screen direction expressed in the body frame (screen y points down, so it flips)."""
    return -(((screen_angle-facing+180) % 360)-180)


class Pen:
    def __init__(self, surf, center, facing, scale, pad=0.0):
        self.s = surf
        self.c = pg.Vector2(center)
        self.F = unit(facing)
        self.L = self.F.rotate(-90)
        self.k = scale*SS
        self.pad = pad

    def p(self, q):
        return self.c+(self.F*q[0]+self.L*q[1])*self.k

    def disc(self, col, a, r):
        pg.draw.circle(self.s, col, self.p(a), max(1, (r+self.pad)*self.k))

    def cap(self, col, a, b, r):
        A, B = self.p(a), self.p(b)
        R = (r+self.pad)*self.k
        pg.draw.circle(self.s, col, A, R)
        pg.draw.circle(self.s, col, B, R)
        if (B-A).length_squared() > 0.0001:
            n = (B-A).normalize().rotate(90)*R
            pg.draw.polygon(self.s, col, [A+n, B+n, B-n, A-n])

    def poly(self, col, pts):
        pg.draw.polygon(self.s, col, [self.p(q) for q in pts])

    def box(self, col, center, w, h, radius):
        """A rounded box aligned with the body."""
        cx, cy = center
        r = min(radius, w/2, h/2)
        hw, hh, pad = w/2-r, h/2-r, self.pad
        for q in ((cx+hw, cy+hh), (cx+hw, cy-hh), (cx-hw, cy-hh), (cx-hw, cy+hh)):
            self.disc(col, q, r)
        self.poly(col, [(cx+w/2+pad, cy+hh), (cx+w/2+pad, cy-hh), (cx-w/2-pad, cy-hh), (cx-w/2-pad, cy+hh)])
        self.poly(col, [(cx+hw, cy+h/2+pad), (cx+hw, cy-h/2-pad), (cx-hw, cy-h/2-pad), (cx-hw, cy+h/2+pad)])


def elbow(a, b, l1, l2, bend):
    d = b-a
    dist = max(0.01, min(l1+l2-0.01, d.length()))
    turn = math.degrees(math.acos(max(-1, min(1, (l1*l1+dist*dist-l2*l2)/(2*l1*dist)))))
    return a+d.normalize().rotate(turn*bend)*l1


def figure(pen, cls, kit, pose, legs=None, action=None, outline=False, dead=False, flash=False,
           class_color=(220, 231, 241), recoil=0.0, react=None):
    """Draw one body. `legs` overrides the leg direction (body-frame degrees); `action` is
    None, 'fire', 'heal' or 'shield'. `react` (v0.27) may hold reload (phase 0..1), empty
    (medkit restocking), blink, and from draw(): push (head offset) and hit (strength, side)."""
    V = pg.Vector2
    P, B = POSES[pose], BUILD.get(cls, BUILD['Assault'])
    prim, trim, pattern = kit['primary'], kit['trim'], kit.get('pattern', 'stripe')
    if dead:
        prim, trim = mix(prim, GRAY, .6), mix(trim, GRAY, .6)
    suit = mix(prim, DARK, .55)
    leg_col = mix(suit, (8, 12, 20), .25)
    plate = class_color
    if sum((a-b)**2 for a, b in zip(prim, plate))**.5 < 45:    # Gold team: gold plates would vanish
        plate = PLATE_ALT
    if dead: plate = mix(plate, GRAY, .6)
    C = (lambda c: OUTLINE) if outline else (lambda c: c)
    o = outline
    sw, sr, hr = B['sw'], B['sr'], B['hr']
    arms = P['arms']
    if action == 'heal' and arms == 'rifle': arms = 'heal'
    if action == 'shield' and arms == 'rifle': arms = 'shield'
    R = react or {}
    if R.get('reload') is not None and arms == 'rifle' and not dead: arms = 'reload'

    ldir, llen, spread = P['legs']
    if legs is not None:
        ldir = legs-30 if pose == 'skid' else legs
    for side in (1, -1):
        hip = V(-1.8, side*2.4)
        foot = hip+unit(ldir+side*spread/2, llen)
        knee = hip+(foot-hip)*0.5+unit(ldir+side*90, 1.2 if llen < 8 else 0.4)
        pen.cap(C(leg_col), hip, knee, 2.1)
        pen.cap(C(leg_col), knee, foot, 1.9)
        pen.disc(C(GLOVE), foot, 2.2)

    # Class gear on the back.
    if cls == 'Healer':
        pen.box(C((228, 238, 234) if not dead else (72, 80, 86)), (-5.2, 0), 5.6, 8.4, 1.4)
        if not o:
            cross = plate if not R.get('empty') else (EMPTY_ON if R.get('blink') else EMPTY_OFF)
            pen.box(cross, (-5.2, 0), 1.4, 5.0, 0.5)
            pen.box(cross, (-5.2, 0), 5.0, 1.4, 0.5)
    elif cls == 'Tank':
        pen.box(C(mix(plate, (46, 38, 26), .5)), (-4.8, 0), 4.6, 9.6, 1.8)
    elif cls == 'Grenadier':
        # Three grenades in a rack on the back, class-coloured caps.
        for dy in (-3.4, 0, 3.4):
            pen.disc(C(SHELL if not dead else (50, 54, 50)), (-4.8, dy), 1.9)
            if not o: pen.disc(plate, (-4.8, dy), 0.8)
    elif cls == 'Melee':
        # An empty sheath slung diagonally across the back, class-coloured at the mouth.
        pen.cap(C((60, 52, 50) if not dead else (44, 44, 48)), V(-6.6, 4.2), V(-2.6, -4.6), 1.5)
        if not o: pen.disc(plate, (-2.6, -4.6), 1.0)
    elif cls == 'Shock':
        # A squat power cell on the back with a class-coloured charge light.
        pen.box(C(CELL if not dead else (44, 44, 54)), (-4.8, 0), 4.4, 8.0, 1.4)
        if not o: pen.box(plate if not dead else (60, 60, 70), (-4.8, 0), 1.6, 4.6, 0.5)
    elif cls == 'Slinger':
        # A heavy pouch of slugs on the back, with a class-coloured flap and two slugs showing.
        pen.box(C(POUCH if not dead else (50, 50, 46)), (-4.9, 0), 4.8, 8.6, 2.0)
        if not o:
            pen.box(plate, (-3.3, 0), 1.4, 7.0, 0.6)
            for dy in (-2.2, 2.2): pen.disc(SLUG, (-5.6, dy), 1.3)
    elif cls == 'Sniper':
        # A slim case across the back, with a class-coloured strap.
        pen.box(C((54, 62, 74) if not dead else (40, 46, 56)), (-4.4, 0), 3.2, 9.6, 1.2)
        if not o: pen.box(mix(plate, (54, 62, 74), .35), (-4.4, 0), 3.4, 1.2, 0.4)
    else:
        pen.box(C((50, 60, 76) if not dead else (40, 46, 56)), (-4.6, 0), 4.0, 7.0, 1.6)
        if not o: pen.box(mix(trim, (50, 60, 76), .3), (-4.6, 0), 1.2, 5.0, 0.6)

    # Hands and weapon.
    sh_l, sh_r = V(0.6, sw*0.78), V(0.6, -sw*0.78)
    kick = -1.4*recoil
    hand_l, hand_r = V(8.6+kick, -0.4), V(4.6+kick, -1.6)
    gun = (V(2.4+kick, -1.3), V(2.4+kick+B['rifle'], -1.3))
    reach = legs if legs is not None else -90
    if arms == 'tuck':
        hand_l, hand_r = V(3.0, 3.2), V(3.4, -3.6)
        gun = (V(-1.0, -2.6), V(8.0, -3.4))
    elif arms == 'reach':                        # free hand reaching for the wall
        hand_r, hand_l = unit(reach, 11.0), V(7.2, -0.6)
        gun = (V(1.6, -1.0), V(1.6+B['rifle'], -0.4))
    elif arms == 'drag':                         # trailing hand dragging along the wall
        hand_r, hand_l = unit(reach-35, 11.0), V(7.6, -0.6)
        gun = (V(1.6, -1.2), V(1.6+B['rifle'], -1.0))
    elif arms == 'spread':
        hand_l, hand_r, gun = V(3.0, 11.5), V(-2.0, -11.0), None
    elif arms == 'loose':
        hand_l, hand_r, gun = V(6.0, 9.5), V(-3.0, -10.0), None
    elif arms == 'heal':                         # arm out to the patient with the emitter
        hand_l, hand_r = V(11.5, 1.2), V(3.0, -5.6)
        gun = (V(-1.0, -6.2), V(-1.0+B['rifle']*0.9, -7.4))
    elif arms == 'reload':                       # rifle across the chest, free hand busy with the magazine
        ph = R['reload']
        g0 = V(1.6, -3.4)
        g1 = g0+unit(62, B['rifle']*0.85)
        gun = (g0, g1)
        hand_r = g0+(g1-g0)*0.18
        mag = g0+(g1-g0)*0.42
        pouch = V(-1.5, 6.4)
        if ph < 0.10: hand_l = mag+(pouch-mag)*(ph/0.10)*0.3                  # pull the old one
        elif ph < 0.70: hand_l = pouch                                         # fetch a fresh one
        elif ph < 0.85: hand_l = pouch+(mag-pouch)*((ph-0.70)/0.15)            # bring it up
        else: hand_l = mag+V(-0.4*math.sin((ph-0.85)*40), 0)                  # seat it
    elif arms == 'shield':
        hand_l, hand_r = V(8.0, 2.0), V(5.0, -2.6)
        gun = (V(2.0, -2.4), V(2.0+B['rifle'], -2.4))

    if gun and not dead and cls == 'Melee':
        # v0.40: a blade. A strike ('fire') sweeps it across the front.
        g0, g1 = gun
        if action == 'fire': g1 = g0+(g1-g0).rotate(-55)
        guard = g0+(g1-g0)*0.18
        side = (g1-g0).normalize().rotate(90)*2.2
        pen.cap(C(HILT), g0, guard, 1.1)
        pen.cap(C(STEEL), guard, g1, 1.0)
        if not o:
            pen.cap(plate, guard+side, guard-side, 0.7)
            pen.cap((255, 255, 255), guard+(g1-guard)*0.3, g1, 0.35)
        gun = None
    if gun and not dead:
        pen.cap(C(GUN), gun[0], gun[1], 1.9 if cls == 'Grenadier' else 1.6 if cls == 'Slinger' else 1.15)
        if cls == 'Grenadier' and not o:     # the wide muzzle of the launcher
            pen.disc(mix(plate, GUN, .45), gun[1], 1.5)
            pen.disc(DARK, gun[1], 0.8)
        if cls == 'Slinger' and not o:
            # A class-coloured band near the breech and a wide, flared muzzle.
            pen.disc(plate, gun[0]+(gun[1]-gun[0])*0.3, 1.7)
            pen.disc(mix(plate, GUN, .6), gun[1], 2.0)
            pen.disc(DARK, gun[1], 1.1)
        if cls == 'Shock' and not o:
            # Two class-coloured coils along the barrel and a forked emitter at the front.
            for t in (0.35, 0.6): pen.disc(plate, gun[0]+(gun[1]-gun[0])*t, 1.35)
            tip = (gun[1]-gun[0]).normalize()
            side = tip.rotate(90)*1.5
            pen.cap(C(GUN), gun[1]+side, gun[1]+side+tip*2.2, 0.5)
            pen.cap(C(GUN), gun[1]-side, gun[1]-side+tip*2.2, 0.5)
        if cls == 'Sniper':
            # Scope on top of the barrel: a short dark tube with a lens at the front.
            s0, s1 = gun[0]+(gun[1]-gun[0])*0.22, gun[0]+(gun[1]-gun[0])*0.48
            pen.cap(C(SCOPE), s0, s1, 1.55)
            if not o: pen.disc(LENS if not R.get('blink') else GLINT, s1, 0.9)
        if not o:
            pen.cap(GUN_HI, gun[0]+(gun[1]-gun[0])*0.5, gun[1], 0.45)
            if arms == 'reload' and (R['reload'] < 0.10 or R['reload'] >= 0.85):
                m = gun[0]+(gun[1]-gun[0])*0.42
                pen.box(MAG, (m.x-1.6, m.y-0.9), 2.2, 3.0, 0.5)
            if action == 'fire' and arms in ('rifle', 'reach', 'drag') and cls == 'Shock':
                pen.disc(ARC_GLOW, gun[1]+(gun[1]-gun[0]).normalize()*2.4, 2.2)   # v0.41: arc glow, no flash
            elif action == 'fire' and arms in ('rifle', 'reach', 'drag'):
                t = gun[1]
                k = 1.5 if cls in ('Sniper', 'Grenadier', 'Slinger') else 1.0
                pen.poly((255, 231, 145), [(t.x, t.y+2.0*k), (t.x+6.5*k, t.y), (t.x, t.y-2.0*k)])
    if arms == 'heal' and not dead:
        pen.cap(C((214, 224, 232)), hand_l, hand_l+V(3.0, 0), 0.9)
        pen.disc(C(plate), hand_l+V(3.4, 0), 1.4)

    if arms == 'reload' and 0.55 <= R['reload'] < 0.85 and not o:     # the fresh magazine in hand
        pen.box(MAG, (hand_l.x+1.2, hand_l.y), 2.2, 3.0, 0.5)
    for sh, hand, bend in ((sh_r, hand_r, 1), (sh_l, hand_l, -1)):
        el = elbow(sh, hand, 5.2, 5.6, bend)
        pen.cap(C(suit), sh, el, 1.75)
        pen.cap(C(suit), el, hand, 1.55)
        pen.disc(C(GLOVE), hand, 1.6)

    # Shoulders: the main team-colour shape seen from above.
    body = FLASH if flash and not o else prim
    pen.cap(C(body), V(0, sw), V(0, -sw), sr)
    if not o:
        pen.cap(trim, V(-sr*0.62, sw*0.92), V(-sr*0.62, -sw*0.92), 0.55)
        if pattern == 'split':
            pen.cap(trim, V(0, -0.2), V(0, -sw), sr*0.98)
        elif pattern == 'quarters':                 # v1.3.0: the other shoulder, so the quarters read as a block
            pen.cap(trim, V(0, 0.2), V(0, sw), sr*0.98)
    if B['pad']:
        for side in (1, -1):
            pen.disc(C(mix(plate, (70, 56, 30), .2)), V(-0.2, side*(sw+0.8)), B['pad'])
            if not o: pen.disc(mix(plate, (255, 255, 255), .35), V(0.6, side*(sw+0.8)), B['pad']*0.38)
        el = elbow(sh_l, hand_l, 5.2, 5.6, -1)
        mid = el+(hand_l-el)*0.5
        n = (hand_l-el).normalize().rotate(90) if (hand_l-el).length_squared() else V(0, 1)
        span = 4.4 if arms == 'shield' else 3.4
        pen.cap(C(plate), mid+n*span, mid-n*span, 1.1)

    # Helmet: team colour, a trim pattern, a highlight and the visor at the front.
    head = V(0.8, 0)+R.get('push', V(0, 0))
    pen.disc(C(body), head, hr)
    if not o:
        if pattern == 'stripe':
            pen.cap(trim, head+V(-hr*0.85, 0), head+V(hr*0.55, 0), hr*0.26)
        elif pattern == 'split':
            pen.poly(trim, [head+unit(a, hr*0.97) for a in range(0, 181, 12)])
        elif pattern == 'chevron':
            pen.cap(trim, head+V(-hr*0.7, hr*0.55), head+V(-hr*0.05, 0), hr*0.18)
            pen.cap(trim, head+V(-hr*0.7, -hr*0.55), head+V(-hr*0.05, 0), hr*0.18)
        elif pattern == 'band':
            pen.cap(trim, head+V(-hr*0.15, hr*0.9), head+V(-hr*0.15, -hr*0.9), hr*0.22)
        elif pattern == 'dots':
            for q in ((-0.35, 0.42), (-0.35, -0.42), (-0.7, 0)):
                pen.disc(trim, head+V(hr*q[0], hr*q[1]), hr*0.2)
        # v1.3.0: six more patterns.
        elif pattern == 'cross':
            pen.cap(trim, head+V(-hr*0.85, 0), head+V(hr*0.55, 0), hr*0.2)
            pen.cap(trim, head+V(-hr*0.3, hr*0.9), head+V(-hr*0.3, -hr*0.9), hr*0.2)
        elif pattern == 'ring':
            pen.disc(trim, head, hr*0.98)
            pen.disc(body, head, hr*0.66)
        elif pattern == 'quarters':
            pen.poly(trim, [head]+[head+unit(a, hr*0.97) for a in range(90, 181, 10)])
            pen.poly(trim, [head]+[head+unit(a, hr*0.97) for a in range(-90, 1, 10)])
        elif pattern == 'twin':
            for side in (1, -1):
                pen.cap(trim, head+V(-hr*0.85, side*hr*0.4), head+V(hr*0.35, side*hr*0.4), hr*0.15)
        elif pattern == 'cap':
            pen.poly(trim, [head+unit(a, hr*0.97) for a in range(90, 271, 12)])
        elif pattern == 'spot':
            pen.disc(trim, head+V(-hr*0.36, 0), hr*0.42)
        pen.disc(mix(body, (255, 255, 255), .28), head+V(-0.6, 1.4), hr*0.34)
        outer = [head+unit(a, hr*0.92) for a in range(-62, 63, 8)]
        inner = [head+V(hr*0.18, 0)+unit(a, hr*0.52) for a in range(62, -63, -8)]
        pen.poly(VISOR if not dead else (44, 50, 60), outer+inner)
        if not dead:
            pen.cap(GLINT, head+unit(-18, hr*0.70), head+unit(-40, hr*0.70), 0.32)
        if R.get('hit') and not dead:               # impact spark on the side that was hit
            a, side = R['hit']
            pt = V(0, sw*0.9*side)
            for k in range(5):
                pen.cap(SPARK, pt, pt+unit(side*90+(k-2)*28, 1.8+2.6*a), 0.28)


def draw(surface, center, facing, scale, cls, kit, pose, legs=None, action=None, dead=False,
         flash=False, class_color=(220, 231, 241), recoil=0.0, alpha=255, react=None, squash=None):
    """Draw a body centred on `center` (screen pixels); `scale` is screen pixels per arena unit.
    `react` may hold flinch=(strength 0..1, side +1 left / -1 right of the body), reload, empty, blink.
    `squash` (v0.63): (screen angle, along, across) presses or stretches the body along that direction."""
    react = dict(react or {})
    if react.get('flinch') and not dead:
        # Twist away from the shot, shift a little away from it, and snap the head back.
        a, side = react['flinch']
        away = unit(facing+90*side)          # screen direction away from the hit side (left = facing-90)
        facing += -side*16*a
        center = (center[0]+away[0]*1.6*a*scale*BODY, center[1]+away[1]*1.6*a*scale*BODY)
        react['push'] = pg.Vector2(-0.6*a, -side*1.3*a)
        react['hit'] = (a, side)
    scale *= BODY
    size = max(8, int(56*scale))
    tmp = pg.Surface((size*SS, size*SS), pg.SRCALPHA)
    mid = (size*SS/2, size*SS/2)
    args = dict(legs=legs, action=action, dead=dead, flash=flash, class_color=class_color, recoil=recoil, react=react)
    if squash:
        # v0.63: drawn turned so the squash direction lies along the surface's x axis, scaled along and
        # across it, then turned back: the whole body (helmet included) presses or stretches.
        axis, along, across = squash
        figure(Pen(tmp, mid, facing-axis, scale, pad=0.65), cls, kit, pose, outline=True, **args)
        figure(Pen(tmp, mid, facing-axis, scale), cls, kit, pose, **args)
        small = pg.transform.rotate(pg.transform.smoothscale(tmp, (max(1, round(size*along)), max(1, round(size*across)))), -axis)
        if alpha < 255: small.set_alpha(alpha)
        surface.blit(small, small.get_rect(center=(round(center[0]), round(center[1]))))
        return
    figure(Pen(tmp, mid, facing, scale, pad=0.65), cls, kit, pose, outline=True, **args)
    figure(Pen(tmp, mid, facing, scale), cls, kit, pose, **args)
    small = pg.transform.smoothscale(tmp, (size, size))
    if alpha < 255:
        small.set_alpha(alpha)
    surface.blit(small, (center[0]-size/2, center[1]-size/2))


def draw_mag(surface, center, angle, scale, alpha=255):
    """A spent magazine drifting away after a reload starts (drawing only)."""
    w, h = max(2, round(2.4*scale*BODY)), max(3, round(3.4*scale*BODY))
    mag = pg.Surface((w+2, h+2), pg.SRCALPHA)
    pg.draw.rect(mag, OUTLINE, mag.get_rect(), border_radius=1)
    pg.draw.rect(mag, MAG, (1, 1, w, h), border_radius=1)
    mag = pg.transform.rotate(mag, angle)
    if alpha < 255: mag.set_alpha(alpha)
    surface.blit(mag, mag.get_rect(center=(round(center[0]), round(center[1]))))


class PoseTracker:
    """Remembers, for drawing only, when each fighter last changed movement state, so a launch
    shows a push-off and a landing shows a catch, and (v0.27) which reloads have started, for the
    spent magazines. Reads the world; never writes to it."""
    PUSHOFF = 0.35
    CATCH = 0.28
    FLINCH = 0.30          # seconds a hit flinch lasts
    MAG_LIFE = 2.5         # seconds a spent magazine stays visible
    MAG_SPEED = 46         # arena units per second, thrown back and to the right

    def __init__(self):
        self.world = None
        self.memory = {}
        self.reloading = {}
        self.mags = []         # [x, y, vx, vy, spin, start time]

    def reactions(self, world, f, facing):
        """Reaction hints for fighter_art.draw: flinch, reload phase, empty medkit blink."""
        if world is not self.world:
            self.world, self.memory = world, {}
        if self.reloading.get('world') is not world:
            self.reloading, self.mags = {'world': world}, []
        react = {}
        if not f.alive: return react
        age = world.time-f.last_hit_time
        if 0 <= age < self.FLINCH and f.last_hit_by is not None:
            to_shooter = f.last_hit_by.pos-f.pos
            side = 1 if local_angle(angle_of(to_shooter), facing) >= 0 else -1    # +1: shot from the left
            react['flinch'] = (1-age/self.FLINCH, side)
        if f.reload > 0 and f.reload_duration > 0:
            phase = max(0.0, min(1.0, 1-f.reload/f.reload_duration))
            react['reload'] = phase
            if not self.reloading.get(id(f)) and phase < 0.2:
                throw = unit(facing+140, self.MAG_SPEED)
                self.mags.append([f.pos.x, f.pos.y, f.vel.x*0.6+throw.x, f.vel.y*0.6+throw.y,
                                  300 if f.number % 2 else -300, world.time])
        self.reloading[id(f)] = f.reload > 0
        if getattr(f, 'medkit_restocking', False):
            react['empty'] = True
            react['blink'] = int(world.time*2.5) % 2 == 0
        return react

    def spent_mags(self, world):
        """(position, angle, alpha) of each spent magazine still drifting."""
        self.mags = [m for m in self.mags if 0 <= world.time-m[5] < self.MAG_LIFE]
        out = []
        for x, y, vx, vy, spin, t0 in self.mags:
            age = world.time-t0
            out.append((pg.Vector2(x+vx*age, y+vy*age), spin*age, int(255*min(1, 3*(1-age/self.MAG_LIFE)))))
        return out

    CROUCH = 0.18          # v0.63: seconds before an automatic launch that the body crouches ...
    LAND = 0.14            # ... seconds a landing squash lasts ...
    FAST = 320             # ... and the flight speed above which the body stretches

    def squash(self, world, f):
        """v0.63 (drawing only): (screen angle, along, across) for fighter_art.draw, or None.
        A crouch toward the wall just before an automatic launch, a short squash on landing, a stretch
        along the flight in fast flight."""
        if not f.alive: return None
        last = self.memory.get(id(f))
        if f.state == 'anchored' and f.normal.length_squared():
            axis = angle_of(f.normal)
            age = world.time-last[1] if last and last[0] == 'anchored' else 99
            if age < self.LAND:                                     # landing: pressed flat, springing back
                k = age/self.LAND
                return axis, .72+.28*k, 1.12-.12*k
            if (not f.human and not f.hold_anchor and f.jolt <= 0 and 0 < f.wait < self.CROUCH):
                k = 1-f.wait/self.CROUCH                            # crouch deepens until the push-off
                return axis, 1-.26*k, 1+.1*k
            return None
        if f.state == 'drifting':
            speed = f.vel.length()
            if speed > self.FAST:
                k = min(.16, (speed-self.FAST)/1500)
                return angle_of(f.vel), 1+k, 1-k*.6
        return None

    def pose(self, world, f):
        """Returns (pose, facing, legs) for a living or fallen fighter."""
        if world is not self.world:
            self.world, self.memory = world, {}
        state = f.state if f.alive else 'down'
        last = self.memory.get(id(f))
        if last is None or last[0] != state:
            last = (state, world.time if last is not None else -99.0)
            self.memory[id(f)] = last
        age = world.time-last[1]
        aim = f.aim if f.aim.length_squared() else pg.Vector2(1, 0).rotate(f.angle)
        facing = angle_of(aim)
        speed = f.vel.length()
        if not f.alive:
            return 'down', f.angle, None
        if state in ('anchored', 'sliding'):
            legs = local_angle(angle_of(-f.normal), facing) if f.normal.length_squared() else None
            if state == 'sliding':
                return 'skid', facing, legs
            return ('catch' if age < self.CATCH else 'anchored'), facing, legs
        # In flight.
        if age < self.PUSHOFF and speed > 1:
            return 'pushoff', angle_of(f.vel), None
        if abs(f.spin) > 140:
            return 'tumble', f.angle, None
        trail = angle_of(-f.vel) if speed > 40 else f.angle+180
        return 'drifting', facing, local_angle(trail, facing)
