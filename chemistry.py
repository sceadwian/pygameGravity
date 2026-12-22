"""Career C6 (v0.59): familiarity between pairs of players, and the small attribute boost it gives in matches.

The user's design (2026-12-08): familiar players get a small boost to one relevant attribute.
- Familiarity (0-1) belongs to a pair of players and lives only in the career save (career.py grows and fades it).
- Every pair has one bond attribute, coordination, tactical awareness or composure, fixed for that pair (drawn
  from the pair's ids, so it never changes and needs no saving).
- In a career match, each player in the matchday squad gets +round(BOND_MAX x familiarity) to the bond attribute
  of their most familiar teammate among the starters. It goes through the team's 'boosts', like training camps
  and growth (capped at 99). The match code itself has no familiarity rules: other matches play as before.
"""
import zlib

PAIR_SEP = '|'
BOND_ATTRIBUTES = ('coordination', 'tactical_awareness', 'composure')
BOND_MAX = 5


def pair(a, b):
    """The key for a pair of character ids, the same either way round."""
    return PAIR_SEP.join(sorted((a, b)))


def bond_attribute(a, b):
    """The pair's one attribute, the same for every career and either way round."""
    return BOND_ATTRIBUTES[zlib.crc32(pair(a, b).encode('utf-8')) % len(BOND_ATTRIBUTES)]


def best_partner(familiar, character_id, starters):
    """(partner, familiarity) of the most familiar starter (not themselves), or (None, 0)."""
    best = (None, 0.0)
    for other in sorted(starters):
        if other == character_id: continue
        k = familiar(character_id, other)
        if k > best[1]: best = (other, k)
    return best


def bond_boost(familiar, character_id, starters):
    """{attribute: +n} for one player in a match, or {}."""
    other, k = best_partner(familiar, character_id, starters)
    n = round(BOND_MAX*k)
    return {bond_attribute(character_id, other): n} if other and n > 0 else {}
