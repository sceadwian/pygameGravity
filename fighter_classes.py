"""Fighter classes (Stage 2): Assault, Healer, Tank.

A class is equipment and abilities; a role (Stage 3) is a responsibility. The manager
chooses classes freely: duplicates and unusual lineups are allowed, fit is advisory only.
v0.17 added the class itself; v0.18 gives the Healer a sidearm and a healing beam;
v0.19 gives the Tank a one-way front shield and a heavier body (it keeps the rifle).
"""

CLASSES = ('Assault', 'Healer', 'Tank')
DEFAULT_CLASS = 'Assault'
FIT_RATING = {'Assault': 'assault_fit', 'Healer': 'healer_fit', 'Tank': 'tank_fit'}
SHORT = {'Assault': 'A', 'Healer': 'H', 'Tank': 'T'}
COLORS = {'Assault': (220, 231, 241), 'Healer': (120, 235, 160), 'Tank': (240, 196, 110)}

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
}
CLASS_WEAPON = {'Assault': 'Rifle', 'Healer': 'Sidearm', 'Tank': 'Rifle'}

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


def fit(character, cls):
    return character.ratings[FIT_RATING[cls]]


def best_fit(character):
    return max(CLASSES, key=lambda cls: fit(character, cls))


def valid_classes(classes):
    return isinstance(classes, list) and len(classes) == 5 and all(c in CLASSES for c in classes)


def mixed_classes(characters):
    """Seeded-draft mix: best healer fit heals, best remaining tank fit tanks, rest Assault."""
    classes = [DEFAULT_CLASS]*len(characters)
    healer = max(range(len(characters)), key=lambda i: fit(characters[i], 'Healer'))
    classes[healer] = 'Healer'
    rest = [i for i in range(len(characters)) if i != healer]
    classes[max(rest, key=lambda i: fit(characters[i], 'Tank'))] = 'Tank'
    return classes


def lineup_classes(preset, characters, random_mode='assault'):
    """Classes for one side: a saved preset's choices, else the random-draft mode."""
    if preset is not None:
        classes = preset.get('classes')
        return classes[:] if valid_classes(classes) else [DEFAULT_CLASS]*5
    return mixed_classes(characters) if random_mode == 'mixed' else [DEFAULT_CLASS]*5
