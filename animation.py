"""v0.63 animation extras drawn in the arena around a fighter (drawing only; the body itself is in
fighter_art.py, whose crouch / landing squash / flight stretch come from PoseTracker.squash).

- a muzzle glow at the weapon's tip for a moment after each shot (bigger for the Sniper, Grenadier
  and Slinger; the Shock keeps its arc glow, the Melee has no gun)
- the Slinger's band whipping forward as the slug leaves
- a Melee lunge leaves fading afterimages along its path, and a landed strike sweeps a filled crescent
  under the existing slash arc

All of it follows the Effects setting: Full and Light draw it, Off leaves only the bodies. Nothing here
reads or writes the simulation's random numbers.
"""
from pygame import Vector2 as V
from fighter_classes import LUNGE_COOLDOWN
from fighter_art import BUILD
from impacts import fade, HOT

MUZZLE = .07                   # the shot timer the rifle sets (seconds)
BIG_MUZZLE = ('Sniper', 'Grenadier', 'Slinger')
LUNGE_TRAIL = .35              # seconds of a lunge that leave afterimages
SWIPE = .22                    # the strike flash time melee.py sets


def aim_of(f):
    a = f.aim if f.aim.length_squared() else V(1, 0).rotate(f.angle)
    return a.normalize()


def tip_of(f):
    """Where the weapon's muzzle is, in arena units (the gun sits slightly right of the aim line)."""
    d = aim_of(f)
    length = BUILD.get(f.fighter_class, BUILD['Assault'])['rifle']
    return f.pos+d*(2.4+length+1.5)+d.rotate(90)*1.3


def over(canvas, offset, f, class_color, level, shooting=True):
    """Extras drawn on top of the body: the muzzle glow and the Slinger's band."""
    if level == 'off' or not f.alive: return
    cls = f.fighter_class
    if shooting and f.muzzle > 0 and cls not in ('Melee', 'Shock'):
        k = min(1.0, f.muzzle/MUZZLE)
        big = 1.6 if cls in BIG_MUZZLE else 1.0
        tip, d = offset+tip_of(f), aim_of(f)
        canvas.circle(fade((255, 206, 110), .8*k), tip, max(1, int(3.2*big*k+.5)))
        canvas.circle(fade(HOT, k), tip, max(1, int(1.6*big*k+.5)))
        if level == 'full':
            for a in (-35, 0, 35):
                canvas.line(fade((255, 226, 150), k), tip+d.rotate(a)*2, tip+d.rotate(a)*(4+4*big)*k, 1)
        if cls == 'Slinger':
            # The band snaps forward: two arms meeting ahead of the muzzle, closing as the timer runs out.
            side = d.rotate(90)*(4.5*k+1)
            front = tip+d*(3+9*(1-k))
            for s in (side, -side):
                canvas.line(fade(class_color, .4+.6*k), tip+s, front, 2 if k > .5 else 1)


def under(canvas, offset, f, class_color, level):
    """Extras drawn under the bodies: Melee lunge afterimages and the strike crescent."""
    if level == 'off' or not f.alive or f.fighter_class != 'Melee': return
    if f.state == 'drifting' and f.lunge_timer > LUNGE_COOLDOWN-LUNGE_TRAIL and f.vel.length_squared() > 400:
        # Afterimages along the lunge: rings fading behind the body.
        back = -f.vel.normalize()
        age = LUNGE_COOLDOWN-f.lunge_timer
        for n in range(1, 4 if level == 'full' else 3):
            k = (1-age/LUNGE_TRAIL)*(1-n*.25)
            canvas.circle(fade(class_color, k*.7), offset+f.pos+back*(9*n+4), max(2, 10-2*n), 1)
    if f.strike_flash > 0:
        # A filled crescent under the slash arc, fading with it.
        p, d = offset+f.pos, f.strike_dir
        k = f.strike_flash/SWIPE
        outer = [p+d.rotate(a)*(23+5*k) for a in range(-70, 71, 14)]
        inner = [p+d.rotate(a)*(15+3*k) for a in range(70, -71, -14)]
        canvas.polygon(fade(class_color, .3*k), outer+inner)
