"""Read-only adapter from the universal roster to arena-specific ratings."""
import csv
from dataclasses import dataclass, field, replace
from pathlib import Path

ROSTER_PATH = Path(__file__).resolve().parent / 'lbs_references' / 'universal_characters_master.csv'
# v0.51: 100 extra characters made for careers (the user asked 2026-12-08), in a file of their own so the shared
# master roster is never written. Loaded after the master; random sides and sweeps still draw from the master only.
EXTRA_PATH = ROSTER_PATH.with_name('gravity_extra_characters.csv')
STAR = 90   # v0.47: each attribute above this adds 1 health
# v0.52 (careers C2): every attribute column of the universal roster, kept on each Character as read (prices and
# the charisma bonus use some that no rating uses). A blank or missing value counts as 50, as for the ratings.
ATTRIBUTES = ('strength', 'stamina', 'speed', 'agility', 'coordination', 'dexterity', 'balance', 'recovery',
              'resilience', 'metabolism', 'lifespan', 'intelligence', 'perception', 'focus', 'memory', 'creativity',
              'learning', 'technical_aptitude', 'tactical_awareness', 'willpower', 'faith', 'courage', 'composure',
              'discipline', 'determination', 'adaptability', 'patience', 'risk_assessment', 'charisma', 'empathy',
              'conversation', 'deception', 'loyalty', 'aggression')
# Weighted scores remain 1..99, not success probabilities.
WEIGHTS = {
    'durability': {'resilience': .55, 'stamina': .30, 'strength': .15},
    'aim': {'dexterity': .30, 'perception': .25, 'focus': .25, 'composure': .20},
    'grip': {'strength': .30, 'coordination': .25, 'balance': .25, 'composure': .20},
    'launch': {'coordination': .40, 'agility': .25, 'balance': .20, 'focus': .15},
    'mobility': {'speed': .45, 'agility': .30, 'strength': .25},
    'handling': {'dexterity': .45, 'technical_aptitude': .30, 'discipline': .25},
    'judgment': {'tactical_awareness': .40, 'risk_assessment': .35, 'perception': .25},
    'aggression': {'aggression': 1.0},
    # Personality (v0.32): patience keeps plans a little longer; steadiness guards against panic.
    'patience': {'patience': 1.0},
    'steadiness': {'discipline': .5, 'composure': .5},
    # Class fit (v0.17): advisory suitability, and later the strength of each class ability.
    # v0.47 (the user's attribute review, 2026-12-08): fits share almost nothing, so a character good at one
    # class is not simply good at all of them. Shared on purpose: stamina (Assault, Tank), focus (Sniper,
    # Grenadier), aggression (Melee, Shock), creativity (Healer, Slinger).
    'assault_fit': {'dexterity': .35, 'discipline': .25, 'stamina': .20, 'determination': .20},
    'healer_fit': {'empathy': .40, 'intelligence': .25, 'learning': .20, 'creativity': .15},
    'tank_fit': {'resilience': .40, 'loyalty': .20, 'recovery': .20, 'stamina': .20},
    'sniper_fit': {'perception': .35, 'focus': .25, 'patience': .25, 'memory': .15},
    'grenadier_fit': {'technical_aptitude': .35, 'tactical_awareness': .30, 'coordination': .20, 'focus': .15},
    'melee_fit': {'strength': .30, 'agility': .30, 'courage': .20, 'aggression': .20},
    'shock_fit': {'composure': .30, 'speed': .25, 'deception': .25, 'aggression': .20},
    # v0.42 Slinger: bracing against the kick, seeing odd angles to pry with, picking whom to move, and
    # adjusting as the fight shifts (unchanged in v0.47).
    'slinger_fit': {'balance': .30, 'creativity': .25, 'risk_assessment': .25, 'adaptability': .20},
}


@dataclass(frozen=True)
class Character:
    character_id: str
    name: str
    short_name: str
    ratings: dict
    source_attributes: dict
    extra: bool = False     # v0.51: from gravity_extra_characters.csv
    attributes: dict = field(default_factory=dict, compare=False, repr=False)   # v0.52: all ATTRIBUTES
    description: str = field(default='', compare=False, repr=False)            # v0.52: the roster's text


def derive(row, extra=False):
    values = {}
    for key in {k for weights in WEIGHTS.values() for k in weights}:
        raw = row.get(key, '').strip()
        value = 50 if not raw else int(raw)
        if not 1 <= value <= 99:
            raise ValueError(f'{row.get("character_id")}: {key} must be 1..99')
        values[key] = value
    ratings = {name: sum(values[k]*w for k, w in weights.items())
               for name, weights in WEIGHTS.items()}
    attributes = {}
    for key in ATTRIBUTES:
        raw = (row.get(key) or '').strip()
        attributes[key] = values[key] if key in values else (50 if not raw else max(1, min(99, int(raw))))
    return Character(row['character_id'], row.get('display_name') or row['character_id'],
                     row.get('short_name') or row['character_id'][-3:], ratings, values, extra,
                     attributes, (row.get('description') or '').strip())


def boosted(character, boosts):
    """v0.55 (careers C2d): the character with attributes raised by a training camp, {attribute: +points}, capped at
    99; the ratings that use them are worked out again. No boosts: the same character."""
    if not boosts: return character
    attributes, values = dict(character.attributes), dict(character.source_attributes)
    for key, plus in boosts.items():
        if key not in attributes: continue
        attributes[key] = max(1, min(99, attributes[key]+plus))
        if key in values: values[key] = attributes[key]
    ratings = {name: sum(values[k]*w for k, w in weights.items()) for name, weights in WEIGHTS.items()}
    return replace(character, ratings=ratings, source_attributes=values, attributes=attributes)


def read_rows(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        required = {'character_id'} | {k for weights in WEIGHTS.values() for k in weights}
        missing = required-set(reader.fieldnames or [])
        if missing:
            raise ValueError(f'{Path(path).name} is missing columns: '+', '.join(sorted(missing)))
        return list(reader)


def load_roster(path=ROSTER_PATH, extra_path=None):
    """The master roster, then (v0.51) the extra characters. extra_path None means: the extras file next to the
    default roster when reading the default roster; pass False for the master alone."""
    rows = read_rows(path)
    if extra_path is None: extra_path = EXTRA_PATH if Path(path) == ROSTER_PATH else False
    extra_rows = read_rows(extra_path) if extra_path and Path(extra_path).exists() else []
    ids = [row['character_id'] for row in rows+extra_rows]
    if any(not key for key in ids) or len(set(ids)) != len(ids):
        raise ValueError('Character IDs must be present and unique')
    if len(rows) < 10:
        raise ValueError('The arena needs at least ten characters')
    return [derive(row) for row in rows]+[derive(row, True) for row in extra_rows]


def master_only(roster):
    """v0.51: the master roster's characters (random sides and sweeps draw only from these)."""
    return [c for c in roster if not c.extra]


def health_bonus(character):
    """v0.47 (the user's call): +1 health for every attribute the game uses that is above STAR."""
    return sum(v > STAR for v in character.source_attributes.values())


def apply_character(f, character):
    f.character_id = character.character_id
    f.name = character.name
    f.short_name = character.short_name
    f.ratings = dict(character.ratings)
    f.source_attributes = dict(character.source_attributes)
    r = character.ratings
    f.max_health = round(150+100*(r['durability']-1)/98)+health_bonus(character)
    f.health = f.max_health
    f.accuracy = .40+.55*(r['aim']-1)/98
    f.skill = .40+.60*(r['grip']-1)/98
    f.precision = .45+.53*(r['launch']-1)/98
    f.launch_multiplier = .85+.30*(r['mobility']-1)/98
    f.reload_duration = 9.0-3.0*(r['handling']-1)/98
    f.judgment = (r['judgment']-1)/98
    f.aggression = (r['aggression']-1)/98
    f.patience = (r['patience']-1)/98
    f.steadiness = (r['steadiness']-1)/98
