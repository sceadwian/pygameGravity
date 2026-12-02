"""Read-only adapter from the universal roster to arena-specific ratings."""
import csv
from dataclasses import dataclass
from pathlib import Path

ROSTER_PATH = Path(__file__).resolve().parent / 'lbs_references' / 'universal_characters_master.csv'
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
    # Class fit (v0.17): advisory suitability, and later the strength of each class ability.
    'assault_fit': {'dexterity': .25, 'perception': .20, 'composure': .15, 'agility': .15,
                    'courage': .10, 'aggression': .15},
    'healer_fit': {'empathy': .35, 'technical_aptitude': .25, 'focus': .20, 'composure': .20},
    'tank_fit': {'strength': .30, 'resilience': .30, 'courage': .20, 'loyalty': .20},
}


@dataclass(frozen=True)
class Character:
    character_id: str
    name: str
    short_name: str
    ratings: dict
    source_attributes: dict


def derive(row):
    values = {}
    for key in {k for weights in WEIGHTS.values() for k in weights}:
        raw = row.get(key, '').strip()
        value = 50 if not raw else int(raw)
        if not 1 <= value <= 99:
            raise ValueError(f'{row.get("character_id")}: {key} must be 1..99')
        values[key] = value
    ratings = {name: sum(values[k]*w for k, w in weights.items())
               for name, weights in WEIGHTS.items()}
    return Character(row['character_id'], row.get('display_name') or row['character_id'],
                     row.get('short_name') or row['character_id'][-3:], ratings, values)


def load_roster(path=ROSTER_PATH):
    with Path(path).open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        required = {'character_id'} | {k for weights in WEIGHTS.values() for k in weights}
        missing = required-set(reader.fieldnames or [])
        if missing:
            raise ValueError('Roster is missing columns: '+', '.join(sorted(missing)))
        rows = list(reader)
    ids = [row['character_id'] for row in rows]
    if any(not key for key in ids) or len(set(ids)) != len(ids):
        raise ValueError('Character IDs must be present and unique')
    if len(rows) < 10:
        raise ValueError('The arena needs at least ten characters')
    return [derive(row) for row in rows]


def apply_character(f, character):
    f.character_id = character.character_id
    f.name = character.name
    f.short_name = character.short_name
    f.ratings = dict(character.ratings)
    f.source_attributes = dict(character.source_attributes)
    r = character.ratings
    f.max_health = round(150+100*(r['durability']-1)/98)
    f.health = f.max_health
    f.accuracy = .40+.55*(r['aim']-1)/98
    f.skill = .40+.60*(r['grip']-1)/98
    f.precision = .45+.53*(r['launch']-1)/98
    f.launch_multiplier = .85+.30*(r['mobility']-1)/98
    f.reload_duration = 9.0-3.0*(r['handling']-1)/98
    f.judgment = (r['judgment']-1)/98
    f.aggression = (r['aggression']-1)/98
