"""Fighter classes (Stage 2, Stage 6): Assault, Healer, Tank, Sniper, Grenadier, Melee, Shock, Slinger.

A class is equipment and abilities; a role (Stage 3) is a responsibility. The manager
chooses classes freely: duplicates and unusual lineups are allowed, fit is advisory only.
v0.17 added the class itself; v0.18 gives the Healer a sidearm and a healing beam;
v0.19 gives the Tank a one-way front shield and a heavier body (it keeps the rifle).
v0.38 (Stage 6a) adds the Sniper: a long rifle with slow, heavy single shots and long reach.
v0.39 (Stage 6b) adds the Grenadier: a launcher whose grenades bounce and burst (see grenades.py).
v0.40 (Stage 6c) adds the Melee: a blade only (no gun), a lunge and a strike on contact (see melee.py).
v0.41 (Stage 6d) adds the Shock: a short arc projector whose arcs jolt the target (see shock.py).
v0.42 (Stage 6e) adds the Slinger: a sling gun whose heavy slugs pry fighters off their anchors (see sling.py).
"""

CLASSES = ('Assault', 'Healer', 'Tank', 'Sniper', 'Grenadier', 'Melee', 'Shock', 'Slinger')
DEFAULT_CLASS = 'Assault'
FIT_RATING = {'Assault': 'assault_fit', 'Healer': 'healer_fit', 'Tank': 'tank_fit', 'Sniper': 'sniper_fit',
              'Grenadier': 'grenadier_fit', 'Melee': 'melee_fit', 'Shock': 'shock_fit',
              'Slinger': 'slinger_fit'}
SHORT = {'Assault': 'A', 'Healer': 'H', 'Tank': 'T', 'Sniper': 'S', 'Grenadier': 'G', 'Melee': 'M', 'Shock': 'X',
         'Slinger': 'L'}
COLORS = {'Assault': (220, 231, 241), 'Healer': (120, 235, 160), 'Tank': (240, 196, 110), 'Sniper': (150, 196, 255),
          'Grenadier': (255, 138, 92), 'Melee': (232, 92, 112), 'Shock': (176, 130, 255),
          'Slinger': (214, 232, 92)}

# How random (unsaved) sides get classes; the user picks this in the team builder.
RANDOM_MODES = ('assault', 'mixed')
RANDOM_MODE_LABELS = {'assault': 'All Assault', 'mixed': 'Mixed by fit'}


# Weapons. The rifle values are the long-standing constants, so Assault play is unchanged.
WEAPONS = {
    'Rifle': dict(magazine=30, hit_damage=12, burst_size=3, burst_interval=.16, burst_pause=1.1,
                  weapon_range=760, reload_scale=1.0),
    # Weak sidearm: single shots, ~60% of rifle damage per second, shorter reach, quick reload.
    'Sidearm': dict(magazine=12, hit_damage=7, burst_size=1, burst_interval=.45, burst_pause=.45,
                    weapon_range=560, reload_scale=.45),
    # v0.38 Sniper: five heavy single shots, a slow bolt, long reach and a faster round.
    # Damage per hit comes from sniper fit (SNIPER_DAMAGE); hit_damage here is the fit-50 value.
    'Long rifle': dict(magazine=5, hit_damage=45, burst_size=1, burst_interval=2.2, burst_pause=2.2,
                       weapon_range=1150, reload_scale=.8),
    # v0.39 Grenadier: four grenades, one every 1.4 s, a slow reload. hit_damage is the blast's centre
    # damage at fit 50; GRENADE_DAMAGE scales it with grenadier fit.
    'Launcher': dict(magazine=4, hit_damage=59, burst_size=1, burst_interval=1.4, burst_pause=1.4,
                     weapon_range=620, reload_scale=1.15),
    # v0.40 Melee: no gun at all (the user's call). The blade never fires or reloads; weapon_range is the
    # lunge reach, used to pick whom to face. hit_damage is the strike damage at fit 50 and full lunge speed
    # (STRIKE_REF); MELEE_DAMAGE scales it with melee fit.
    'Blade': dict(magazine=1, hit_damage=41, burst_size=1, burst_interval=1, burst_pause=1,
                  weapon_range=380, reload_scale=1.0),
    # v0.41 Shock: six instant arcs per cell, one every 0.9 s, short reach; the cell recharges in about 2 s.
    # hit_damage is the arc damage at fit 50; SHOCK_DAMAGE scales it with shock fit.
    'Arc': dict(magazine=6, hit_damage=17, burst_size=1, burst_interval=.9, burst_pause=.9,
                weapon_range=300, reload_scale=.27),
    # v0.42 Slinger: eight heavy slugs, one every 1.2 s, a reload of about 4 s. hit_damage is the slug
    # damage at fit 50; SLING_DAMAGE scales it with slinger fit.
    'Sling': dict(magazine=8, hit_damage=18.5, burst_size=1, burst_interval=1.2, burst_pause=1.2,
                  weapon_range=650, reload_scale=.55),
}
CLASS_WEAPON = {'Assault': 'Rifle', 'Healer': 'Sidearm', 'Tank': 'Rifle', 'Sniper': 'Long rifle',
                'Grenadier': 'Launcher', 'Melee': 'Blade', 'Shock': 'Arc',
                'Slinger': 'Sling'}

# Sniper (v0.38). The long rifle wants a steady anchor: anchored shots are very tight, and the AI
# does not fire it while drifting unless an enemy is close. Up close it is slow and turns slowly.
SNIPER_DAMAGE = (38, 52)      # damage per hit at sniper fit 1 and 99 (measured: 40-55 too strong, 35-48 too weak)
SNIPER_SPEED = 1700           # round speed (the rifle's is 1050)
SNIPER_SPREAD = .3            # share of the normal anchored spread
SNIPER_DRIFT_SPREAD = 4.0     # degrees added while drifting (the rifle adds 1.6)
SNIPER_KNOCK = 20             # push on a drifting target (the rifle's is 9)
SNIPER_TURN = .8              # turning speed with the scope up
SNIPER_CLOSE = 320            # closer than this, an enemy is too close: snap shots allowed, the AI backs off
LONG_SHOT = 760               # hits from further than the rifle's reach count as long hits

# Grenadier (v0.39). Grenades fly straight, bounce off rock and walls, and burst on a fuse or on touching
# an enemy. Friendly fire (teammates and the Grenadier itself) does a third of the damage (user's call).
GRENADE_DAMAGE = (51, 68)     # blast centre damage at grenadier fit 1 and 99 (46-62 before v1.13.0: +10%, the user)
GRENADE_SPEED = 560           # launch speed (the shooter's own velocity is added)
GRENADE_FUSE = (.3, 1.8)      # shortest and longest fuse; the Grenadier sets it to reach the target
GRENADE_BOUNCE = .55          # rebound off rock and walls
BLAST_RADIUS = 85             # blast reach from the centre (to the body's edge)
BLAST_EDGE = .35              # share of the centre damage at the edge of the blast
FRIENDLY_SHARE = 1/3          # teammates and the Grenadier take this share of a blast's damage
BLAST_PUSH = 240              # speed given to a fighter at the centre (less further out; divided by mass)
BLAST_LOOSEN = 110            # a push this strong knocks a light fighter off its anchor (braced Tanks hold)
CRATER = 40                   # radius of rock carved by a blast (a rifle round chips 6; 26 before v1.13.0)
GRENADE_SAFE = 150            # the AI does not lob a grenade at an enemy closer than this

# Melee (v0.40). A blade and no gun. It lunges straight at a nearby enemy and strikes on body contact;
# the strike's damage grows with the closing speed. A raised enemy Tank shield facing it takes the blow.
MELEE_DAMAGE = (34, 48)       # strike damage at melee fit 1 and 99, at the reference speed below
STRIKE_REF = 300              # closing speed (px/s) of a x1.0 strike ...
STRIKE_SCALE = (.6, 1.4)      # ... scaled by closing speed / STRIKE_REF, kept inside these bounds
STRIKE_MIN = 150              # slower contacts are bumps, not strikes
STRIKE_COOLDOWN = .8          # at most one strike this often
LUNGE_RANGE = 380             # lunges at an enemy this close with a clear line
LUNGE_SPEED = 1.4             # lunge launch speed (x normal launch speed: about 420 px/s instead of 300)
LUNGE_COOLDOWN = 2.0          # seconds between lunges (4.0 before v0.45); ordinary launches are not limited
CHAIN_READY = 1.0             # v0.45: a strike that lands readies the next lunge within this many seconds
MELEE_RANGE = 250             # the distance a Melee likes to land at (Balanced), before a lunge
MELEE_ARMOUR = .7             # v0.40.1: a Melee takes this share of gun damage (30% less); blasts hurt in full (v1.13.0)

# Shock (v0.41). An arc projector: instant arcs at close range. A hit jolts the enemy: no firing, launching
# or raising a shield for JOLT_TIME. Then it cannot be jolted again for JOLT_GUARD (damage still lands).
# A raised enemy Tank shield facing the Shock takes the arc, damage and jolt.
SHOCK_DAMAGE = (14, 20)       # arc damage at shock fit 1 and 99
ARC_RANGE = 300               # the arc's reach (the weapon_range of the Arc)
ARC_WIDTH = 19                # an arc hits a body whose centre is this close to its line (body radius 11)
JOLT_TIME = .8                # seconds a jolted fighter cannot fire, launch or raise a shield
JOLT_GUARD = 1.2              # after a jolt ends, seconds before that fighter can be jolted again
SHOCK_RANGE = 250             # the distance a Shock likes to land at (Balanced)

# Slinger (v0.42). Heavy, slow slugs. A hit pries a light fighter off its anchor: the push points out of the
# surface and sideways along the slug's travel (a straight push would only press it into its own rock).
# A pried fighter cannot catch a surface again for STAGGER. Braced Tanks hold, as against blasts; a raised
# shield stops slugs like bullets. A slug that hits a drifting fighter shoves it along the slug's line.
# v0.42.1: every slug hit staggers (a shoved fighter cannot catch a surface either), slugs are faster, and a
# slug that hits a Healer cuts its beam for BEAM_CUT and spills MEDKIT_SPILL from its medkit.
SLING_DAMAGE = (15, 22)       # slug damage at slinger fit 1 and 99
SLUG_SPEED = 1000             # slug speed (the rifle's round is 1050; 800 in v0.42.0)
SLING_RANGE = 650             # the sling's reach
PRY_SPEED = 200               # speed given to a pried fighter (divided by mass)
PRY_SIDE = .8                 # how much of the slug's sideways travel goes into the pry (the rest is outward)
SLUG_SHOVE = 70               # push on a drifting fighter (a rifle round's is 9, a sniper round's 20)
STAGGER = .6                  # seconds a fighter hit by a slug cannot catch a surface
BEAM_CUT = 1.5                # v0.42.1: seconds a Healer hit by a slug cannot heal anyone ...
MEDKIT_SPILL = 30             # ... and medkit HP it loses (the refill timer is not restarted)
SLAM_MIN = 120                # v0.46: a staggered fighter hitting rock or a wall this fast (inward px/s) is slammed ...
SLAM_FULL = 400               # ... for full damage at this speed ...
SLAM_DAMAGE = (15, 30)        # ... from the least to the most; once per slug that staggered it
SET_UP = 1.2                  # v1.13.1: a fighter a slug knocked loose takes this much more from the Slinger's teammates ...
SET_UP_TIME = 7.0             # ... for this many seconds after the slug (v1.13.2; until its next grip before)
SLING_CLOSE = 200             # closer than this, an enemy is too close: the AI moves back to range
SLINGER_RANGE = 500           # the distance a Slinger likes to fight from (Balanced)

# Healing beam: needs line of sight and the patient inside the healer's front 180 degrees.
HEAL_RANGE = 280
HEAL_RATE = (16, 32)     # HP per second at healer fit 1 and 99
HEAL_POOL = (200, 400)   # medkit HP per round at healer fit 1 and 99 (about 300 at fit 50)
HEAL_REGEN = (3, 5)      # medkit HP per second refilled at healer fit 1 and 99 (v0.20) ...
HEAL_REGEN_DELAY = 3.0   # ... once the medkit has not been used for this long
HEAL_SELF = .25          # a Healer heals itself at this fraction of its beam rate, from the medkit ...
SELF_HEAL_CALM = 2.0     # ... but only after this long without taking damage (v0.20.1)
RESTOCK_UNTIL = .30      # v0.22.1: an emptied medkit locks (no beam, no self-heal) until refilled to this share
RESTOCK_STILL = 2.0      # ... and refills this many times faster while anchored where no enemy can see the Healer
SAVE_BELOW = .35         # beaming a teammate under this health fraction starts a possible "save"
SAVE_SECONDS = 10.0      # the save counts if that teammate is still alive this long afterwards

# Tank shield: a one-way arc in front of the Tank. Enemy bullets stop on it; allies shoot through.
SHIELD_HP = (130, 270)        # shield HP at tank fit 1 and 99 (about 200 at fit 50)
SHIELD_RADIUS = 30            # arc distance from the Tank's centre (covers one teammate tucked behind)
SHIELD_HALF_ANGLE = 60        # degrees either side of facing
SHIELD_RAISE_TIME = .3        # seconds to raise or lower; no firing until fully lowered
SHIELD_RECHARGE = 50          # HP per second once lowered for SHIELD_RECHARGE_DELAY
SHIELD_RECHARGE_DELAY = 2.0
SHIELD_LOCKOUT = 5.0          # a broken shield cannot be raised for this long
SHIELD_MIN_RAISE = 40         # too little HP left to be worth raising
SHIELD_TURN = .5              # turning speed while the shield is up
# Heavier body: mass from strength, slower launches, and a braced Tank shrugs off weak bumps.
TANK_MASS = (1.6, 2.0)        # at strength 1 and 99 (everyone else has mass 1)
TANK_LAUNCH = .85             # launch speed multiplier
ANCHOR_HOLD = 250             # closing speed (px/s) needed to knock a braced Tank loose


def scaled(bounds, rating):
    low, high = bounds
    return low+(high-low)*(rating-1)/98


def apply_class(f, cls):
    """Equip a fighter for its class; ability strength comes from the character's fit."""
    f.fighter_class = cls
    weapon = CLASS_WEAPON[cls]
    stats = WEAPONS[weapon]
    f.weapon = weapon
    for name in ('magazine', 'hit_damage', 'burst_size', 'burst_interval', 'burst_pause', 'weapon_range'):
        setattr(f, name, stats[name])
    f.ammo = f.magazine
    f.reload_duration *= stats['reload_scale']
    if cls == 'Healer':
        rating = f.ratings.get('healer_fit', 50)
        f.heal_rate = scaled(HEAL_RATE, rating)
        f.heal_pool = f.heal_pool_max = scaled(HEAL_POOL, rating)
        f.heal_regen = scaled(HEAL_REGEN, rating)
    else:
        f.heal_rate = f.heal_pool = f.heal_pool_max = f.heal_regen = 0
    if cls == 'Tank':
        f.shield_hp = f.shield_max = scaled(SHIELD_HP, f.ratings.get('tank_fit', 50))
        f.mass = scaled(TANK_MASS, f.source_attributes.get('strength', 50))
        f.launch_multiplier *= TANK_LAUNCH
    else:
        f.shield_hp = f.shield_max = 0
        f.mass = 1.0
    if cls == 'Sniper':
        f.hit_damage = scaled(SNIPER_DAMAGE, f.ratings.get('sniper_fit', 50))
        f.bullet_speed = SNIPER_SPEED
    if cls == 'Grenadier':
        f.hit_damage = scaled(GRENADE_DAMAGE, f.ratings.get('grenadier_fit', 50))
        f.bullet_speed = GRENADE_SPEED
    if cls == 'Melee':
        f.hit_damage = scaled(MELEE_DAMAGE, f.ratings.get('melee_fit', 50))
    if cls == 'Shock':
        f.hit_damage = scaled(SHOCK_DAMAGE, f.ratings.get('shock_fit', 50))
    if cls == 'Slinger':
        f.hit_damage = scaled(SLING_DAMAGE, f.ratings.get('slinger_fit', 50))
        f.bullet_speed = SLUG_SPEED


def fit(character, cls):
    return character.ratings.get(FIT_RATING[cls], 50)


def best_fit(character):
    return max(CLASSES, key=lambda cls: fit(character, cls))


def valid_classes(classes):
    return isinstance(classes, list) and len(classes) == 5 and all(c in CLASSES for c in classes)


ATTACK_CLASSES = ('Assault', 'Sniper', 'Grenadier', 'Melee', 'Shock', 'Slinger')


def mixed_classes(characters):
    """Seeded-draft mix (v0.43: all classes). The best healer fit heals and the best remaining tank fit tanks.
    The others take their best attack class, at most one of each class but Assault: the strongest single
    fit (character and class) is settled first, ties to the earlier character and the earlier class."""
    classes = [DEFAULT_CLASS]*len(characters)
    healer = max(range(len(characters)), key=lambda i: fit(characters[i], 'Healer'))
    classes[healer] = 'Healer'
    rest = [i for i in range(len(characters)) if i != healer]
    tank = max(rest, key=lambda i: fit(characters[i], 'Tank'))
    classes[tank] = 'Tank'
    open_slots = [i for i in rest if i != tank]
    pairs = sorted(((fit(characters[i], cls), -i, -k, i, cls) for i in open_slots
                    for k, cls in enumerate(ATTACK_CLASSES)), reverse=True)
    placed, taken = set(), set()
    for _, _, _, i, cls in pairs:
        if i in placed or (cls != DEFAULT_CLASS and cls in taken): continue
        classes[i] = cls
        placed.add(i)
        taken.add(cls)
    return classes


def lineup_classes(preset, characters, random_mode='assault'):
    """Classes for one side: a saved preset's choices, else the random-draft mode."""
    if preset is not None:
        classes = preset.get('classes')
        return classes[:] if valid_classes(classes) else [DEFAULT_CLASS]*5
    return mixed_classes(characters) if random_mode == 'mixed' else [DEFAULT_CLASS]*5
