"""Career mode, step C1 (v0.50): one save = one league of clubs over seasons; the player manages one club.

Pure bookkeeping (no drawing): creating a league, the fair draft, fixtures, results, the table and seasons.
Matches are played elsewhere (watched in the arena, or headless in background processes by career_runner)
and reported back with `record()`.

Agreed with the user (2026-12-08):
- 8 to 16 clubs; the player picks the club they control. The user's saved team presets join as clubs (their
  starters and classes kept); new clubs made here (CLUB_KITS) fill the league.
- Squads are 5 starters + 3 bench (v1.2: + 5 bench). A league gets a full bench while clubs x (5 + BENCH) fits
  the roster; otherwise benches hold one fewer.
- Everyone left after the draft is a free agent (used from C2 on: money, contracts, signing).
- Each club meets every other once (single league) or twice with sides swapped (double). Win 3, draw 1, loss 0;
  then survivor difference (point difference in three-round matches), then damage difference, then name.
- Saves live in careers/ next to team_presets.json, one JSON file per career. The roster CSV is only read.

Step C2 (v0.52, agreed with the user 2026-12-08): money and contracts.
- A contract runs 1-4 seasons. Its fee is paid once per season (every season, also on a long contract); longer
  contracts get a lower yearly fee (DISCOUNT). The club is bound to the player until the contract ends: no release.
- The price comes from the mean of the 8 attributes the user picked (PRICE_ATTRIBUTES): the season fee is
  FEE_PER_MATCHDAY x matchdays x 1.06 per point above 50, so smaller leagues pay (and earn) less.
- Squads hold 6 to 8 players (v1.2: SQUAD_MIN to SQUAD_MAX, 8 to 10). Signing is allowed before and during the season; contracts end only when a season
  closes. A mid-season signing pays only the share of the season that is left.
- The player has first pick: computer clubs sign only when the player starts the next season (worst finisher
  first, one signing per club per round). A club still under SQUAD_MIN then gets the cheapest free agents on one-season
  deals from the league, even if that puts it in debt; a club in debt cannot sign.
- v0.54 (C2c, the user's rules 2026-12-08): a new career defaults to two leagues of 8, League A and League B.
  At the end of a season the top MOVERS of League B go up and the bottom MOVERS of League A go down. Prize money
  and income are the same in both leagues. The strongest 8 clubs start in League A; the player may pick a club in
  either; both leagues play the same matchday. A single league of 8-16 stays available.
- Money in: per match a league share and tickets, a win or draw bonus, and a charisma bonus from the highest
  charisma among the club's players who played (CHARISMA_RATE per point above CHARISMA_FLOOR); prize money by
  final place. Clubs start with START_CASH; season 1 fees are covered by the league. v1.5.1 (the user: too much
  money about): league matches pay MATCH_REVENUE (70%) of all that; prizes and cup money are unchanged.

Step C2d (v0.55, details confirmed by the user 2026-12-08): uses for spare money, for the club you manage.
- Training camp: +CAMP_BOOST to one attribute of one player (max 99) for half the season's matchdays (cut at the
  season's end). The player still plays, with the boost. One camp per player at a time. Price: CAMP_SHARE of the
  player's season fee, at least CAMP_MIN. The boost exists only in the career (matches get it through the team's
  'boosts'); prices are unchanged. A charisma camp also counts for the charisma bonus.
- Scouts: other clubs' player attributes, class fits, ratings, values, fees and strength are hidden until you pay
  SCOUT_FEE for a report on that club, which lasts the rest of the season. Free agents and your own players are
  always shown; match stats are public.

Step C3 (v0.56, rules agreed with the user 2026-12-08): transfers between clubs.
- The standard fee for a player under contract is the fees still owed on it (at least one season's fee). Any
  club can put players on the transfer list; you set your asking price at 80-150% of the standard fee.
- Computer clubs bid only for listed players. Offers come in rounds (each Next matchday; in the pre-season when
  you list someone, and once when the season starts); every interested club bids in the same round. A club bids
  only if the player makes its starting five stronger (or it has fewer than DEPTH_SQUAD players), it keeps CPU_RESERVE after
  the fee and the wage, and never above what the player is worth to it: the standard fee x (0.8 + 0.04 per
  strength point over its weakest starter, + 0.1 when fighting relegation or chasing the title), at most 1.4.
  A bid at or above the asking price offers that price; 80-100% of it offers what the player is worth to the club.
- Computer clubs sell a listed player for the best bid of 90%+ of their price. You may buy any other club's
  player: a listed one at its price, an unlisted one at the standard fee (1.5x for that club's best two).
  Nobody may leave a club with fewer than SQUAD_MIN; a player moves at most once a season. Computer clubs put
  a player they buy straight into their starting five (the weakest starter drops to the bench). A full computer
  club (SQUAD_MAX) buys only a clear upgrade (FULL_GAIN strength points) and makes room by releasing its weakest bench
  player, paying that contract out as you would.
- Computer clubs list players (pre-season or the first half of the season only; at most 2; never leaving
  fewer than KEEP_AFTER_LISTING): when short of money, the most expensive at 90%; after 4+ matches in the bottom 3 or under 30%
  wins, the starter in the worst form at 100%.
- Form compares a player with others of the same class: contribution per minute = (damage + healing + shield
  damage blocked + 50 per kill + 100 per heal save) / minutes played, ranked as a percentile among everyone whose
  most-played class this season is the same (3+ matches).
- Releasing a player costs all the fees still to be paid on the contract, at once.

Step C4 (v0.57, my proposal approved by the user 2026-12-08, with their change: players who do not play lose
growth). When a season closes, every player who played at least a quarter of the season's matchdays grows:
(GROWTH_BASE + GROWTH_LEARNING x learning / 99) x the share of matchdays they played, rounded, in points spread
over the attributes of the class they played most (in that class fit's proportions). Each attribute grows at most
GROWTH_CAP over the roster value in a career, never above 99. Players who played less (free agents included) lose
1 point of earlier growth, 2 if they did not play at all, from their largest gains; never below the roster.
Growth lives in the save only (data['growth']); `Career.people` holds the grown characters, so prices, strength,
fits and matches all use them (matches through the team's 'boosts', with any camp on top). No ageing.

Step C5 (v0.58, the user's rules 2026-12-08): injuries (a new-career setting, on by default).
- A club can have only one injured player at a time; while one is injured it cannot get another.
  v1.2 (the user, 2026-12-17: injuries more prominent): up to INJURY_CAP (2) at a time, and a higher rate.
- After each match, a club that had players killed may get an injury: the chance is INJURIES_PER_SEASON /
  matchdays (so about 2 a season whatever the league's length or the match format), times the killed players'
  mean resilience factor (1.5 - resilience/99: low resilience, more injuries); who is hurt is drawn among the
  killed, weighted the same way.
- Recovery sets the length: 1-4 matchdays (about 4 - 3 x recovery/99, +-0.75 at random). Injuries heal over the
  pre-season.
- An injured starter does not play: for each match the fittest healthy bench player (by fit for that class) takes
  the place; the saved lineup is not changed. With nobody healthy on the bench the injured player plays.
- Matchdays missed through injury do not count against growth; computer clubs value an injured player x0.9.
  A club that already has an injured player cannot take on another injured player in a transfer (yours too;
  v1.2: a club with INJURY_CAP injured).

Step C6 (v0.59, the user's design 2026-12-08): familiarity between pairs. Every pair of players who play a
match for the same club gains FAM_STEP (full after about 20 matches together); a pair that did not play together
in a season loses FAM_FADE when it closes. Stored per pair in data['familiarity'] (the save only). In a match each
player gets up to +5 to one attribute, the bond attribute of their most familiar starter (see chemistry.py),
through the team's 'boosts' with growth and camps. A starter's chemistry is their mean familiarity with the
other four starters (shown on the squad page).
"""
import copy
import json
import os
import random
import tempfile
import time
import uuid
from pathlib import Path

from fighter_classes import CLASSES, FIT_RATING, fit, best_fit, mixed_classes
from characters import ATTRIBUTES, WEIGHTS, boosted
from teams import preset_classes, preset_bench, validate_members
import chemistry
from roles import auto_roles, valid_roles, valid_sides, ROLES, SIDES
from focus import RULES as FOCUS_RULES

SCHEMA = 2      # v0.52: money and contracts (older career files are refused; the user had none)
CLUB_COUNTS = (8, 10, 12, 14, 16)
TIER_SIZE, MOVERS = 8, 2                  # v0.54: leagues of 8; 2 go up, 2 go down
TIER_NAMES = ('League A', 'League B', 'League C', 'League D')     # v1.4: up to four leagues (32 clubs)
TIER_COUNTS = (1, 2, 3, 4)
TIER_PRIZE = (.8, .7, .6, .5)             # v1.4 (the user): season prizes are 80/70/60/50% of PRIZE_TOP..BOTTOM
# v1.4 (the user): not every unused character is on the market from season 1. FA_START free agents to begin with
# (an empty-squads start also gets enough for every squad), the rest wait; each season FA_TRICKLE more arrive,
# plus one for every player who retired.
FA_START, FA_TRICKLE = 64, 16
# v1.7 (the user): when a season starts, once everyone has signed, the market keeps FA_CAP free agents. Those
# longest without a club leave first (the weakest first among equals) and wait again; they may come back later.
FA_CAP = 64
# --- C2 money (credits) ---------------------------------------------------------------------------------
SQUAD_MIN, SQUAD_MAX = 8, 10        # v1.2 (was 6, 8): more cover when injuries come
CONTRACT_SEASONS = (1, 2, 3, 4)
DISCOUNT = {1: 1.0, 2: .9, 3: .8, 4: .7}            # share of the base fee paid per season
PRICE_ATTRIBUTES = ('strength', 'perception', 'composure', 'charisma', 'determination', 'deception',
                    'intelligence', 'balance')       # picked by the user, equal weight
FEE_PER_MATCHDAY, FEE_GROWTH = 2_000, 1.06
START_CASH = 500_000
EMPTY_CASH = 1_100_000      # v0.65: an empty-squads start: all a club has to build its squad (season 1 fees not covered)
EMPTY_TARGET = 9            # v1.2 (was 7) ... computer clubs draft toward this many players (one Tank and one Healer first)
STARTS = ('drafted', 'empty')
LEAGUE_SHARE, TICKETS = 30_000, 7_500                 # per match played
WIN_BONUS, DRAW_BONUS = 8_000, 3_000
MATCH_REVENUE = .7          # v1.5.1: league matches pay 70% of the amounts above and of the charisma bonus
PRIZE_TOP, PRIZE_BOTTOM = 400_000, 40_000
# v0.54: a season's money does not depend on its length. Fees and prizes are set for a REFERENCE_DAYS season;
# match income is multiplied by REFERENCE_DAYS / matchdays, so a 14-matchday league earns as much per season.
REFERENCE_DAYS = 30
CHARISMA_FLOOR, CHARISMA_RATE = 60, 250
CPU_RESERVE = 150_000                                 # computer clubs keep this much after next season's fees
CAMP_BOOST, CAMP_SHARE, CAMP_MIN = 5, .30, 20_000     # v0.55 (C2d): training camps
GROWTH_BASE, GROWTH_LEARNING, GROWTH_CAP = 2, 4, 10   # v0.57 (C4): points a season, cap per attribute
DECLINE_SHARE, DECLINE_LOW, DECLINE_IDLE = .25, 1, 2  # v0.57: under a quarter of the matchdays: lose 1 (none: 2)
FAM_STEP, FAM_FADE = .05, .25            # v0.59 (C6): +1/20 per match together; -1/4 after a season apart
INJURIES_PER_SEASON, INJURY_DAYS, INJURED_VALUE = 5.0, (1, 4), .9   # v0.58 (C5); v1.2: 5.0 (was 3.4, ~2 a season)
INJURY_CAP = 2                                        # v1.2: injured players a club can have at once (was 1)
SCOUT_FEE = 40_000                                    # v0.55 (C2d): one club's scout report for the season
# --- C3 transfers (v0.56) -------------------------------------------------------------------------------
LIST_PCTS = (80, 100, 120, 150)              # your asking price, % of the standard fee
STAR_MARKUP = 1.5                            # an unlisted player among their club's best two
VALUE_BASE, VALUE_PER_POINT, VALUE_PRESSURE, VALUE_CAP = .8, .04, .1, 1.4
LOWBALL = .8                                 # a club bids below the asking price only down to 80% of it
CPU_ACCEPT = .9                              # computer clubs sell a listed player for 90%+ of their price
MONEY_ASK, FORM_ASK = .9, 1.0                # computer clubs' asking prices (share of the standard fee)
MAX_LISTED, KEEP_AFTER_LISTING = 2, 9         # v1.2 (was 7)
SETUP_SLOTS = 3              # v1.14: saved team setups on your squad page
FORM_MIN_MATCHES, FORM_TRIGGER, FORM_WIN_RATE, FORM_BOTTOM = 3, 4, .30, 3
DEPTH_SQUAD = 9                              # v1.2 (was 7); below this a club may buy for depth
FULL_GAIN = 3.0          # a full computer club buys only a clear upgrade, then releases its weakest bench player
KILL_POINTS, SAVE_POINTS = 50, 100
# Attributes a camp can raise: those some rating uses, and charisma (the income bonus). The rest do nothing in
# matches (metabolism, lifespan, willpower, faith, conversation), so a camp on them is refused.
CAMP_ATTRIBUTES = tuple(a for a in ATTRIBUTES if a == 'charisma' or any(a in w for w in WEIGHTS.values()))
STARTERS, BENCH = 5, 5        # v1.2: bench 5 (was 3); every healthy bench player can come on between rounds
ARENAS = (0, 1, 2, 3, 5, 6, 7, 8, 9)    # Expanse (4) is double size and slow, as in tournaments
POINTS = dict(win=3, draw=1, loss=0)
STRENGTH_RATINGS = ('durability', 'aim', 'grip', 'launch', 'mobility', 'handling', 'judgment')
LEAGUE_NAME = 'Morfigo Floater League'     # v0.51.2: the career league's name (shown in the hub and the match HUD)

# New clubs: name, colour, trim, helmet pattern. Every kit is different. v1.3.0: the user's sixteen names
# replace the v0.50 clubs; kits approved 2026-12-17. Their away colour is theme.default_away (the trim here).
CLUB_KITS = (
    ('Big Bay FC', 'Sky', 'White', 'band'), ('Blue Woods', 'Navy', 'Mint', 'chevron'),
    ('Botzinger Valley', 'Olive', 'Sand', 'chevron'), ('AC Dry Falls', 'Sand', 'Maroon', 'split'),
    ('Fuh Qu', 'Orange', 'Black', 'stripe'), ('Furth Forest Ferns', 'Forest', 'Mint', 'twin'),
    ('Eitch Qu Island', 'Mint', 'Navy', 'cap'), ('StX Angels', 'Violet', 'Gold', 'ring'),
    ('White Forest FC', 'Pearl', 'Forest', 'twin'), ('Attica', 'Bronze', 'Black', 'dots'),
    ('La Pichard', 'Plum', 'Peach', 'stripe'), ('Minato', 'Bubblegum', 'Black', 'spot'),
    ('Heidelberg', 'Maroon', 'Sand', 'cross'), ('Kalevipoeg', 'Steel', 'Black', 'band'),
    ('Minecraft IF', 'Teal', 'Bronze', 'quarters'), ('Kent Kno Hau', 'Peach', 'Navy', 'ring'),
)
# v1.3.0, the user's renames of saved teams: a new career shows the new name. Once the saved team itself is
# renamed in the team builder this changes nothing. Saved careers keep the names they were made with.
CAREER_NAMES = {'Poop': 'PoopieMan67', 'Black Glass Village': 'Black Glass Athletics',
                'Spawn Point': 'Spawn Point Derpies', 'Turtle Neck': 'Turtle Neck United', 'Goopie': 'Goopie FC',
                'SRV': 'Sprot SRV'}

# v1.4: reserve clubs (the v0.50 names) fill a career only when saved teams and CLUB_KITS together are too few
# (a 32-club career with fewer than 16 usable saved teams). The user's own careers use their 16 saved teams.
RESERVE_KITS = (
    ('Orbit Wolves', 'Sky', 'White', 'chevron'), ('Nova Rangers', 'Gold', 'Black', 'stripe'),
    ('Comet United', 'Red', 'White', 'split'), ('Drift Kings', 'Magenta', 'Dark', 'band'),
    ('Halo Harriers', 'Ice', 'Black', 'dots'), ('Vacuum Vipers', 'Lime', 'Black', 'chevron'),
    ('Zenith Athletic', 'Teal', 'White', 'band'), ('Ion Storm', 'Cyan', 'Black', 'split'),
    ('Gravity Wells', 'Coral', 'White', 'dots'), ('Meteor Mavericks', 'Rose', 'Black', 'stripe'),
    ('Eclipse City', 'Steel', 'Dark', 'plain'), ('Quasar Rovers', 'Bronze', 'Dark', 'chevron'),
    ('Solar Flare', 'Maroon', 'Black', 'band'), ('Nebula Hawks', 'Plum', 'White', 'stripe'),
    ('Pulsar Town', 'Mint', 'Dark', 'split'), ('Tether Rovers', 'Pearl', 'Dark', 'chevron'),
)


def bench_size(clubs, roster_size):
    """BENCH on every bench while the roster has enough characters, else as many as fit, down to 2 (v1.2; the
    master roster alone, 123 characters, gives 16 clubs a bench of 2 as before)."""
    for bench in range(BENCH, 1, -1):
        if clubs*(STARTERS+bench) <= roster_size: return bench
    raise ValueError(f'The roster has {roster_size} characters: too few for {clubs} clubs.')


def strength(character):
    """A rough 1-99 quality: the mean of the main ratings and the best class fit, averaged."""
    r = character.ratings
    base = sum(r[k] for k in STRENGTH_RATINGS)/len(STRENGTH_RATINGS)
    return round((base+max(fit(character, c) for c in CLASSES))/2, 1)


def price_value(character):
    """The 1-99 value prices are set from: the mean of the user's PRICE_ATTRIBUTES."""
    return round(sum(character.attributes.get(a, 50) for a in PRICE_ATTRIBUTES)/len(PRICE_ATTRIBUTES), 1)


def season_fee(character, seasons=1):
    """The fee paid each season, rounded to 1,000 credits: base x the multi-season discount."""
    base = REFERENCE_DAYS*FEE_PER_MATCHDAY*FEE_GROWTH**(price_value(character)-50)
    return max(1000, int(round(base*DISCOUNT[seasons]/1000))*1000)


def prorated(fee, matchdays, played):
    """A mid-season signing pays the share of the season still to come (rounded to 1,000)."""
    left = max(0, matchdays-played)
    return int(round(fee*left/matchdays/1000))*1000 if matchdays else fee


def charisma_bonus(ids, people):
    """Per match: CHARISMA_RATE per point of the highest charisma among the players who played above the floor."""
    top = max((people[i].attributes.get('charisma', 50) for i in ids if i in people), default=0)
    return CHARISMA_RATE*max(0, top-CHARISMA_FLOOR)


def prize(place, clubs):
    """Prize money for a final place (1 = champion): from PRIZE_TOP down to PRIZE_BOTTOM, scaled by season length."""
    share = (clubs-place)/(clubs-1) if clubs > 1 else 1
    return int(round((PRIZE_BOTTOM+(PRIZE_TOP-PRIZE_BOTTOM)*share)/1000))*1000


def league_prize(place, clubs, tier=0):
    """v1.4: the season prize in a league: prize() times TIER_PRIZE for that league (League A, or the one league:
    80%; B 70%, C 60%, D 50%)."""
    return int(round(prize(place, clubs)*TIER_PRIZE[tier]/1000))*1000


def round_k(value):
    return int(round(value/1000))*1000


def contribution(t):
    """v0.56: a player's contribution per minute from season totals (class-neutral parts: damage, healing and
    shield blocking all count, plus kills and heal saves)."""
    if not t.get('seconds'): return 0.0
    points = t['damage']+t['healing']+t['blocked']+KILL_POINTS*t['kills']+SAVE_POINTS*t['saves']
    return 60*points/t['seconds']


def main_class(t):
    classes = t.get('classes') or {}
    return max(sorted(classes), key=lambda c: classes[c]) if classes else None


def round_robin(ids, double=False):
    """Matchdays of (left, right) pairs: the circle method; a double league repeats it with sides swapped."""
    ids = list(ids)
    if len(ids) % 2: ids.append(None)
    n = len(ids)
    days = []
    order = ids[:]
    for d in range(n-1):
        pairs = []
        for i in range(n//2):
            a, b = order[i], order[n-1-i]
            if a is None or b is None: continue
            pairs.append((a, b) if (d % 2 == 0 if i == 0 else True) else (b, a))   # left/right within one of even
        days.append(pairs)
        order = [order[0], order[-1]]+order[1:-1]
    if double: days += [[(b, a) for a, b in day] for day in days]
    return days


STAT_KEYS = ('kills', 'deaths', 'damage', 'taken', 'healing', 'blocked', 'shots', 'hits', 'saves', 'seconds',
             'rounds', 'survived', 'rwon', 'rcount')       # v0.67: rounds won of the rounds with a known result


def player_stats(rounds):
    """v0.53: per side, each player's totals over the rounds they played. `rounds` is a list of (round time,
    [side 0 fighter lines, side 1 fighter lines]) with lines as match_series.fighter_line gives them; v0.67: a third
    item, the round's winner side (or None), counts the rounds each player's side won (rwon of rcount)."""
    out = [{}, {}]
    for time_, sides, *won in rounds:
        for side, lines in enumerate(sides):
            for f in lines:
                p = out[side].setdefault(f['id'], dict({k: 0 for k in STAT_KEYS}, id=f['id'], classes={}))
                p['rounds'] += 1
                if won:
                    p['rcount'] += 1
                    p['rwon'] += won[0] == side
                p['survived'] += bool(f['alive'])
                p['deaths'] += not f['alive']
                p['seconds'] += time_ if f['alive'] else min(time_, f.get('died_at', time_))
                for k in ('kills', 'damage', 'taken', 'healing', 'blocked', 'shots', 'hits', 'saves'):
                    p[k] += f.get(k, 0)
                p['classes'][f['cls']] = p['classes'].get(f['cls'], 0)+1
    for side in out:
        for p in side.values():
            for k in ('damage', 'taken', 'healing', 'blocked', 'seconds'): p[k] = round(p[k], 1)
    return [list(side.values()) for side in out]


def result_of(world, series=None):
    """The stored result of a finished match, from the left side's view of the fixture: winner side (0, 1 or
    None), survivors, kills, damage, and for three-round matches the survivor points. v0.53: `stats`, each
    player's totals (player_stats)."""
    from match_series import fighter_line
    if series is not None and series.format == 'three':
        if not series.over(): raise ValueError('The match is not finished.')
        totals = [series.totals(s) for s in (0, 1)]
        played = [list(dict.fromkeys(cid for r in series.rounds for cid in r['lineups'][s])) for s in (0, 1)]
        return dict(winner=series.winner(), points=series.points(), survivors=[t['survivors'] for t in totals],
                    kills=[t['kills'] for t in totals], damage=[round(t['damage'], 1) for t in totals],
                    time=round(sum(r['time'] for r in series.rounds), 2), map_name=world.map_name, played=played,
                    stats=player_stats([(r['time'], r['fighters'], r['winner']) for r in series.rounds]))
    if not world.round_over: raise ValueError('The match is not finished.')
    sides = [[f for f in world.fighters if f.team == s] for s in (0, 1)]
    return dict(winner=world.winner, survivors=[sum(f.alive for f in fs) for fs in sides],
                kills=[sum(f.kills for f in fs) for fs in sides],
                damage=[round(sum(f.damage for f in fs), 1) for fs in sides],
                time=round(world.time, 2), map_name=world.map_name,
                played=[[f.character_id for f in fs] for fs in sides],      # v0.52: for the charisma bonus
                stats=player_stats([(world.time, [[fighter_line(f) for f in fs] for fs in sides], world.winner)]))


from cup import CupMixin, CUP_NAME     # v0.68: the I Am'nt Cup
from retirement import LifeMixin                 # v0.69: retirement and contract renewal


class Career(CupMixin, LifeMixin):
    def __init__(self, data, path=None, roster=None):
        self.data, self.path = data, Path(path) if path else None
        self.base = {c.character_id: c for c in roster} if roster is not None else {}     # the roster as read
        self.people = {}            # v0.57: the characters as they are in this career (with growth)
        self.refresh_people()

    def refresh_people(self):
        growth = self.data.get('growth', {})
        self.people = {cid: boosted(ch, growth.get(cid)) for cid, ch in self.base.items()}

    # --- creating --------------------------------------------------------------
    @classmethod
    def create(cls, roster, presets, clubs=12, double=True, mode='elimination', fmt='single', seed=None, name=None,
               tiers=1, injuries=True, start='drafted'):
        """A new league: the user's presets first (those sharing no player with an earlier one), then new
        clubs, then a fair draft fills every squad. Nobody controls a club until pick() is called.
        tiers=2-4 (v0.54, v1.4): leagues of TIER_SIZE each (A, B, C, D); the strongest clubs start in League A.
        start='empty' (v0.65): every squad empty, everyone a free agent and EMPTY_CASH per club; the league opens
        in the pre-season with a draft. v0.65.3 (the user): the same clubs as a drafted start (your saved teams'
        names and kits too), just without players."""
        if start not in STARTS: raise ValueError('Unknown start.')
        if tiers not in TIER_COUNTS: raise ValueError('One to four leagues.')
        if tiers > 1: clubs = tiers*TIER_SIZE
        if tiers == 1 and clubs not in CLUB_COUNTS: raise ValueError('Choose 8, 10, 12, 14 or 16 clubs.')
        seed = int(time.time()) % 1_000_000 if seed is None else seed
        rng = random.Random(seed)
        by_id = {c.character_id: c for c in roster}
        bench = bench_size(clubs, len(roster))
        out, used = [], set()
        for p in presets or []:
            if len(out) == clubs: break
            try:
                validate_members(p.get('members'), roster)
            except ValueError:
                continue
            own_bench = [cid for cid in preset_bench(p)[0] if cid in by_id][:bench]
            players = list(p['members'])+own_bench
            if used.intersection(players): continue
            used.update(players)
            out.append(dict(id=p['id'], name=CAREER_NAMES.get(p['name'], p['name']), color=p.get('color') or 'Cyan',
                            trim=p.get('trim'), pattern=p.get('pattern'), away=p.get('away'),
                            members=list(p['members']), classes=preset_classes(p),
                            bench=own_bench, bench_classes=[best_fit(by_id[c]) for c in own_bench],
                            source='preset', roles=p.get('roles'), partners=p.get('partners'), sides=p.get('sides'),
                            focus=p.get('focus')))
        taken_names = {c['name'] for c in out}
        for name_, color, trim, pattern in CLUB_KITS+RESERVE_KITS:
            if len(out) == clubs: break
            if name_ in taken_names: continue
            out.append(dict(id=uuid.UUID(int=rng.getrandbits(128)).hex, name=name_, color=color, trim=trim,
                            pattern=pattern, away=None, members=[], classes=[], bench=[], bench_classes=[], source='new'))
        if start == 'empty':                     # v0.65.3: the same clubs, no players
            for club in out:
                club.update(members=[], classes=[], bench=[], bench_classes=[])
                club.pop('roles', None)
                club.pop('partners', None)
            used = set()
        pool = sorted((c for c in roster if c.character_id not in used), key=lambda c: c.character_id)
        rng.shuffle(pool)
        if start == 'empty': return cls._create_empty(roster, out, pool, rng, seed, name, clubs, double, mode, fmt,
                                                      bench, tiers, injuries)
        # A random deal (so stars end up spread over starters, benches and free agents), then the new clubs are
        # evened out by swapping starters, then benches are dealt weakest club first.
        new = [c for c in out if c['source'] == 'new']
        for club in new:
            club['members'] = [pool.pop().character_id for _ in range(STARTERS)]
        def mean(ids):
            return sum(strength(by_id[c]) for c in ids)/len(ids)
        for _ in range(400):
            if len(new) < 2: break
            new.sort(key=lambda c: mean(c['members']))
            weak, strong = new[0], new[-1]
            gap = mean(strong['members'])-mean(weak['members'])
            best = None
            for i, a in enumerate(strong['members']):
                for j, b in enumerate(weak['members']):
                    moved = (strength(by_id[a])-strength(by_id[b]))/STARTERS
                    after = abs(gap-2*moved)
                    if after < gap-.05 and (best is None or after < best[0]): best = (after, i, j)
            if best is None: break
            _, i, j = best
            strong['members'][i], weak['members'][j] = weak['members'][j], strong['members'][i]
        for club in new:
            club['classes'] = mixed_classes([by_id[cid] for cid in club['members']])
        while any(len(c['bench']) < bench for c in out):
            club = min((c for c in out if len(c['bench']) < bench), key=lambda c: mean(c['members']+c['bench']))
            pick = pool.pop()
            club['bench'].append(pick.character_id)
            club['bench_classes'].append(best_fit(pick))
        data = dict(schema=SCHEMA, id=uuid.UUID(int=rng.getrandbits(128)).hex, name=name or f'Career {time.strftime("%Y-%m-%d %H:%M")}',
                    created=time.strftime('%Y-%m-%d %H:%M'), seed=seed,
                    settings=dict(clubs=clubs, double=bool(double), mode=mode, format=fmt, bench=bench, tiers=tiers,
                                  injuries=bool(injuries)),
                    control=None, season=1, matchday=0, clubs=out,
                    free_agents=sorted(c.character_id for c in pool[:FA_START]),
                    waiting=sorted(c.character_id for c in pool[FA_START:]), fixtures=[], history=[],
                    phase='season', contracts={}, ledger=[], stats={}, contract_log={}, camps={}, scouted={},
                    listed={}, offers={}, transfers=[], moved={}, growth={}, injuries={}, injury_log=[],
                    familiarity={}, together={}, club_stats={}, awards={}, cup_stats={})
        career = cls(data, roster=roster)
        # v0.54: two leagues: the strongest starting lineups (ties: the earlier club) in League A.
        ranked = sorted(range(len(out)), key=lambda i: (-mean(out[i]['members']), i))
        for k, i in enumerate(ranked): out[i]['tier'] = 0 if tiers == 1 else k//TIER_SIZE
        # v0.52: everyone starts on a random 1-4 season contract (so some end every season); the league covers
        # season 1's fees, and every club starts with START_CASH.
        for club in out:
            club['cash'] = START_CASH
            for cid in club['members']+club['bench']:
                seasons = rng.choice(CONTRACT_SEASONS)
                data['contracts'][cid] = dict(club=club['id'], until=seasons, fee=season_fee(by_id[cid], seasons),
                                              paid=1, seasons=seasons)
                career.log_contract(cid, data['contracts'][cid], 1)
        career.make_fixtures()
        return career

    @classmethod
    def _create_empty(cls, roster, out, pool, rng, seed, name, clubs, double, mode, fmt, bench, tiers, injuries):
        """v0.65: empty squads. Leagues are drawn at random (nobody has players yet). v1.4: the market holds
        enough for every squad plus FA_START; the rest wait."""
        market = clubs*(STARTERS+bench)+FA_START
        data = dict(schema=SCHEMA, id=uuid.UUID(int=rng.getrandbits(128)).hex, name=name or f'Career {time.strftime("%Y-%m-%d %H:%M")}',
                    created=time.strftime('%Y-%m-%d %H:%M'), seed=seed,
                    settings=dict(clubs=clubs, double=bool(double), mode=mode, format=fmt, bench=bench, tiers=tiers,
                                  injuries=bool(injuries), start='empty'),
                    control=None, season=1, matchday=0, clubs=out,
                    free_agents=sorted(c.character_id for c in pool[:market]),
                    waiting=sorted(c.character_id for c in pool[market:]), fixtures=[], history=[],
                    phase='preseason', contracts={}, ledger=[], stats={}, contract_log={}, camps={}, scouted={},
                    listed={}, offers={}, transfers=[], moved={}, growth={}, injuries={}, injury_log=[],
                    familiarity={}, together={}, club_stats={}, awards={}, cup_stats={})
        order = list(range(len(out)))
        rng.shuffle(order)
        for k, i in enumerate(order): out[i]['tier'] = 0 if tiers == 1 else k//TIER_SIZE
        for club in out: club['cash'] = EMPTY_CASH
        return cls(data, roster=roster)

    @property
    def empty_start(self):
        """True in the first pre-season of an empty-squads career (computer clubs draft whole squads)."""
        return self.data['settings'].get('start') == 'empty' and not self.data['history'] and self.phase == 'preseason'

    def make_fixtures(self):
        """This season's fixtures: seeds and arenas from the career seed and the season number. With two leagues
        each plays its own round robin on the same matchdays (fixtures carry their `tier`)."""
        rng = random.Random(self.data['seed']*31+self.data['season'])
        fixtures = []
        for tier in range(self.tiers):
            ids = [c['id'] for c in self.data['clubs'] if self.tier_of(c['id']) == tier]
            rng.shuffle(ids)
            for day, pairs in enumerate(round_robin(ids, self.data['settings']['double'])):
                for k, (left, right) in enumerate(pairs):
                    fixtures.append(dict(matchday=day, left=left, right=right, seed=rng.randrange(1, 10**9),
                                         arena=ARENAS[(day+k+4*tier) % len(ARENAS)], result=None, tier=tier))
        # v0.68: the cup's own matchdays go between league matchdays (league day d moves past the cup days before it).
        league_days = 1+max(fx['matchday'] for fx in fixtures)
        after = self.plan_cup(league_days, random.Random(self.data['seed']*37+self.data['season']))
        for fx in fixtures: fx['matchday'] += sum(a <= fx['matchday'] for a in after)
        fixtures.sort(key=lambda fx: (fx['matchday'], fx['tier']))
        self.data['fixtures'], self.data['matchday'] = fixtures, 0

    def pick(self, club_id):
        """The club the player controls (chosen once, after the league is made)."""
        if self.club(club_id) is None: raise ValueError('Unknown club.')
        self.data['control'] = club_id
        if self.empty_start and self.draft is None: self.begin_draft()     # v0.65.2: you take part in the draft

    # --- reading ----------------------------------------------------------------
    @property
    def clubs(self): return self.data['clubs']

    @property
    def fixtures(self): return self.data['fixtures']

    @property
    def control(self): return self.data['control']

    @property
    def matchday(self): return self.data['matchday']

    @property
    def matchdays(self): return 1+max(fx['matchday'] for fx in self.fixtures) if self.fixtures else 0

    @property
    def league_days(self):
        """v0.68: this season's league matchdays (the matchdays without the cup's own days)."""
        return self.matchdays-len(self.cup['days']) if self.cup else self.matchdays

    @property
    def season_days(self):
        """Matchdays in a season, from the settings (also known before the fixtures are made)."""
        s = self.data['settings']
        per_league = s['clubs']//self.tiers
        return (per_league-1)*(2 if s['double'] else 1)

    @property
    def tiers(self): return self.data['settings'].get('tiers', 1)

    def tier_of(self, club_id):
        return self.club(club_id).get('tier', 0)

    def league_name(self, tier):
        return LEAGUE_NAME if self.tiers == 1 else f'{LEAGUE_NAME} - {TIER_NAMES[tier]}'

    @property
    def phase(self): return self.data['phase']

    @property
    def contracts(self): return self.data['contracts']

    def squad(self, club_id):
        club = self.club(club_id)
        return club['members']+club['bench']

    def committed(self, club_id):
        """Fees still to pay for this season (contracts not yet paid for it)."""
        return sum(k['fee'] for k in self.contracts.values() if k['club'] == club_id and k['paid'] < self.data['season'])

    def signing_cost(self, character, seasons):
        """(season fee, cost now): before the season the full fee, during it the share still to come."""
        fee = season_fee(character, seasons)
        if self.phase == 'preseason': return fee, fee
        return fee, prorated(fee, self.season_days, self.matchday)

    def can_sign(self, club_id, character, seasons=1):
        """None if the club may sign this free agent now, else the reason it cannot."""
        if character.character_id not in self.data['free_agents']: return 'Not a free agent.'
        if self.drafting and club_id == self.control and self.draft_turn() != self.control:
            return 'Wait for your turn in the draft.'
        if seasons not in CONTRACT_SEASONS: return 'Contracts run 1 to 4 seasons.'
        if len(self.squad(club_id)) >= SQUAD_MAX: return f'The squad is full ({SQUAD_MAX}).'
        if self.phase == 'season' and self.season_over(): return 'The season is over; sign in the pre-season.'
        cash = self.club(club_id)['cash']
        if cash < 0: return 'The club is in debt.'
        if self.signing_cost(character, seasons)[1] > cash: return 'Not enough money.'
        return None

    def club(self, club_id):
        return next((c for c in self.clubs if c['id'] == club_id), None)

    def name_of(self, club_id):
        club = self.club(club_id)
        return club['name'] if club else '?'

    def preset(self, club_id, day=None):
        """The club as a team preset for World / Series (a copy). v0.55: players in a training camp on that
        matchday (default: the current one) carry their boost in 'boosts'."""
        c = copy.deepcopy(self.club(club_id))
        team = dict(id=c['id'], name=c['name'], color=c['color'], trim=c['trim'], pattern=c['pattern'],
                    away=c.get('away'), members=c['members'], classes=c['classes'], bench=c['bench'], bench_classes=c['bench_classes'])
        if c.get('partners'): team['partners'] = c['partners']
        self._cover_injuries(team, day)
        # v0.65: every club plays with roles: its saved ones, else Auto roles for the classes it fields.
        team['roles'] = (list(c['roles']) if valid_roles(c.get('roles')) else
                         auto_roles(list(team['classes'])) if len(team['classes']) == STARTERS else ['Free']*STARTERS)
        # v1.13: flank sides go with saved roles; only your club has a focus rule (computer clubs stay Off).
        if valid_roles(c.get('roles')) and valid_sides(c.get('sides')): team['sides'] = list(c['sides'])
        if club_id == self.control and c.get('focus') in FOCUS_RULES: team['focus'] = c['focus']
        boosts = {}
        for cid in team['members']+team['bench']:
            b = dict(self.match_boost(cid, day))
            for a, n in self.bond_boost(cid, team['members']).items(): b[a] = b.get(a, 0)+n   # v0.59
            if b: boosts[cid] = b
        if boosts: team['boosts'] = boosts
        return team

    # --- C6: familiarity (v0.59) ------------------------------------------------
    @property
    def familiarity(self): return self.data.setdefault('familiarity', {})

    def familiar(self, a, b):
        return self.familiarity.get(chemistry.pair(a, b), 0.0) if a != b else 0.0

    def bond_boost(self, character_id, starters):
        """v0.59: {attribute: +n} from the player's most familiar starter (see chemistry.py)."""
        return chemistry.bond_boost(self.familiar, character_id, starters)

    def chemistry(self, club_id, character_id):
        """A starter's mean familiarity with the other starters (a bench player: with all five)."""
        others = [x for x in self.club(club_id)['members'] if x != character_id]
        return sum(self.familiar(character_id, x) for x in others)/len(others) if others else 0.0

    def best_partners(self, character_id, n=3):
        """Their most familiar players anywhere: [(id, familiarity)]."""
        mine = []
        for k, v in self.familiarity.items():
            a, b = k.split(chemistry.PAIR_SEP)
            if character_id in (a, b): mine.append((b if a == character_id else a, v))
        return sorted(mine, key=lambda t: (-t[1], t[0]))[:n]

    def play_together(self, ids):
        """After a match: every pair who played it for the same club grows familiar."""
        ids = sorted(set(ids))
        season = self.data['season']
        together = self.data.setdefault('together', {})
        for i, a in enumerate(ids):
            for b in ids[i+1:]:
                k = chemistry.pair(a, b)
                self.familiarity[k] = round(min(1.0, self.familiarity.get(k, 0.0)+FAM_STEP), 4)
                together[k] = season

    def fade_familiarity(self, season):
        """Season end: pairs who did not play together this season lose FAM_FADE (gone at 0)."""
        together = self.data.setdefault('together', {})
        for k in list(self.familiarity):
            if together.get(k) == season: continue
            v = round(self.familiarity[k]-FAM_FADE, 4)
            if v > 0: self.familiarity[k] = v
            else:
                del self.familiarity[k]
                together.pop(k, None)

    # --- C5: injuries (v0.58) ---------------------------------------------------
    @property
    def injuries(self): return self.data.setdefault('injuries', {})

    def injury(self, character_id, day=None):
        """The player's injury if it keeps them out on that matchday (default: the current one), else None."""
        k = self.injuries.get(character_id)
        day = self.matchday if day is None else day
        if not k or k['season'] != self.data['season'] or self.phase != 'season' or day >= k['back']: return None
        return k

    def club_injured(self, club_id, day=None):
        return [cid for cid in self.squad(club_id) if self.injury(cid, day)]

    def stand_in(self, club_id, character_id, day=None):
        """Who plays for an injured starter: the healthy bench player with the best fit for their class."""
        club = self.club(club_id)
        if character_id not in club['members']: return None
        cls = club['classes'][club['members'].index(character_id)]
        healthy = [b for b in club['bench'] if not self.injury(b, day)]
        return max(healthy, key=lambda b: (fit(self.people[b], cls), b)) if healthy else None

    def _cover_injuries(self, team, day):
        """In a match preset, injured starters are replaced by stand-ins (in the same slot and class) and injured
        players leave the bench."""
        for i, cid in enumerate(list(team['members'])):
            if not self.injury(cid, day): continue
            healthy = [b for b in team['bench'] if not self.injury(b, day)]
            if not healthy: continue
            cls = team['classes'][i]
            b = max(healthy, key=lambda x: (fit(self.people[x], cls), x))
            k = team['bench'].index(b)
            team['members'][i] = b
            del team['bench'][k], team['bench_classes'][k]
        keep = [k for k, b in enumerate(team['bench']) if not self.injury(b, day)]
        team['bench'] = [team['bench'][k] for k in keep]
        team['bench_classes'] = [team['bench_classes'][k] for k in keep]

    def injury_clash(self, buyer, character_id):
        """v0.58: an injured player cannot join a club that already has INJURY_CAP injured (v1.2; was one)."""
        return bool(self.injury(character_id)) and len(self.club_injured(buyer)) >= INJURY_CAP

    def injury_resistance(self, character_id):
        """1.5 - resilience/99: about 1 at resilience 50, 0.6 at 90, 1.2 at 30."""
        return 1.5-self.people[character_id].attributes.get('resilience', 50)/99

    def injure_after(self, fx, side, result):
        """After a recorded match: maybe one injury for that side (see the module notes). Returns the player or None."""
        if not self.data['settings'].get('injuries', True): return None
        club_id = (fx['left'], fx['right'])[side]
        hurt = set(self.club_injured(club_id, fx['matchday'])) | set(self.club_injured(club_id, fx['matchday']+1))
        if len(hurt) >= INJURY_CAP: return None                          # v1.2: up to INJURY_CAP at once
        lines = (result.get('stats') or [[], []])[side]
        killed = sorted(l['id'] for l in lines if l.get('deaths') and l['id'] in self.people and l['id'] not in hurt)
        if not killed: return None
        rng = random.Random(fx['seed']*7+side*3+1)
        factors = [self.injury_resistance(cid) for cid in killed]
        chance = INJURIES_PER_SEASON/max(1, self.season_days)*sum(factors)/len(factors)
        if rng.random() >= chance: return None
        cid = rng.choices(killed, weights=factors)[0]
        recovery = self.people[cid].attributes.get('recovery', 50)
        lo, hi = INJURY_DAYS
        length = max(lo, min(hi, round(hi-(hi-lo)*recovery/99+rng.uniform(-.75, .75))))
        day = fx['matchday']
        self.injuries[cid] = dict(club=club_id, season=self.data['season'], day=day, length=length, back=day+1+length)
        self.data.setdefault('injury_log', []).append(dict(season=self.data['season'], player=cid, club=club_id,
                                                           day=day, length=length))
        return cid

    def missed(self, character_id, season=None):
        """Matchdays a player missed through injury in a season (they do not count against growth)."""
        season = self.data['season'] if season is None else season
        days = self.season_days
        return sum(min(e['length'], max(0, days-1-e['day'])) for e in self.data.get('injury_log', [])
                   if e['season'] == season and e['player'] == character_id)

    # --- C2d: training camps and scouts (v0.55) ---------------------------------
    @property
    def camps(self): return self.data.setdefault('camps', {})

    def camp(self, character_id):
        """The player's camp this season that has not ended yet (it may start later), or None."""
        k = self.camps.get(character_id)
        if not k or k['season'] != self.data['season']: return None
        if self.phase == 'season' and k['end'] <= self.matchday: return None
        return k

    def boost(self, character_id, day=None):
        """{attribute: +points} for a player in camp on that matchday, else {}."""
        k = self.camps.get(character_id)
        day = self.matchday if day is None else day
        if not k or k['season'] != self.data['season'] or self.phase != 'season' or not k['start'] <= day < k['end']:
            return {}
        return {k['attribute']: CAMP_BOOST}

    def match_boost(self, character_id, day=None):
        """v0.57: what a match adds to the roster character: their growth, plus a camp's boost that day."""
        out = dict(self.data.get('growth', {}).get(character_id, {}))
        for k, v in self.boost(character_id, day).items(): out[k] = out.get(k, 0)+v
        return out

    # --- C4: growth (v0.57) ---------------------------------------------------------
    def growth(self, character_id):
        return self.data.get('growth', {}).get(character_id, {})

    def develop(self, season):
        """Growth and decline for a finished season (see the module notes). Returns {player: {attribute: change}}
        and keeps it in data['last_growth'] for the pre-season screen."""
        totals = self.data['stats'].get(str(season), {})
        days = max(1, self.season_days)
        changes = {}
        for cid in sorted(self.base):
            t = totals.get(cid)
            available = max(1, days-self.missed(cid, season))       # v0.58: injury days do not count
            share = min(1.0, t['matches']/available) if t else 0.0
            cls = main_class(t) if t else None
            if share >= DECLINE_SHARE and cls:
                learning = self.people[cid].attributes.get('learning', 50)
                points = round((GROWTH_BASE+GROWTH_LEARNING*learning/99)*share)
                delta = self._grow(cid, WEIGHTS[FIT_RATING[cls]], points)
            elif self.growth(cid):
                delta = self._shrink(cid, DECLINE_IDLE if share == 0 else DECLINE_LOW)
            else:
                delta = {}
            if delta: changes[cid] = delta
        self.refresh_people()
        self.data['last_growth'] = dict(season=season, changes=changes)
        return changes

    def _grow(self, character_id, weights, points):
        """Spread `points` over the weighted attributes (largest remainders), within the caps; what does not fit
        goes to the next attribute by weight."""
        g = self.data.setdefault('growth', {}).setdefault(character_id, {})
        base = self.base[character_id].attributes
        order = sorted(weights, key=lambda a: (-weights[a], a))
        total = sum(weights.values())
        shares = {a: points*w/total for a, w in weights.items()}
        alloc = {a: int(shares[a]) for a in weights}
        for a in sorted(weights, key=lambda a: (-(shares[a]-alloc[a]), -weights[a], a))[:points-sum(alloc.values())]:
            alloc[a] += 1
        delta, spill = {}, 0
        for sweep in range(2):
            for a in order:
                want = (alloc[a] if sweep == 0 else 0)+spill
                room = max(0, min(GROWTH_CAP-g.get(a, 0), 99-base.get(a, 50)-g.get(a, 0)))
                got = min(want, room)
                spill = want-got
                if got:
                    g[a] = g.get(a, 0)+got
                    delta[a] = delta.get(a, 0)+got
        if not g: del self.data['growth'][character_id]
        return delta

    def _shrink(self, character_id, points):
        """Take back up to `points` of earlier growth, from the largest gains first."""
        g = self.data['growth'][character_id]
        delta = {}
        for _ in range(points):
            if not g: break
            a = max(sorted(g), key=lambda k: g[k])
            g[a] -= 1
            delta[a] = delta.get(a, 0)-1
            if g[a] == 0: del g[a]
        if not g: del self.data['growth'][character_id]
        return delta

    def effective(self, character_id, day=None):
        """The character as they play on that matchday (with a camp's boost)."""
        return boosted(self.people[character_id], self.boost(character_id, day))

    def camp_days(self):
        """A camp lasts half the season's matchdays (rounded up)."""
        return max(1, (self.season_days+1)//2)

    def camp_price(self, character_id):
        k = self.contracts.get(character_id)
        fee = k['fee'] if k else season_fee(self.people[character_id])
        return max(CAMP_MIN, int(round(fee*CAMP_SHARE/1000))*1000)

    def camp_window(self):
        """(first, last + 1) matchday of a camp booked now: from the next match your club has not played yet,
        for camp_days() matchdays, cut at the season's end."""
        if self.phase == 'preseason': start = 0
        else:
            own = self.own_fixture()
            start = self.matchday+(1 if own is None or self.fixtures[own]['result'] is not None else 0)
        end = start+self.camp_days()
        if self.phase == 'season': end = min(end, self.matchdays)
        return start, end

    def can_camp(self, character_id, attribute):
        """None if the controlled club may send this player to camp for this attribute now, else the reason."""
        if character_id not in self.squad(self.control): return 'Not in your squad.'
        if attribute not in ATTRIBUTES: return 'Unknown attribute.'
        if attribute not in CAMP_ATTRIBUTES: return 'That attribute does nothing in matches.'
        if self.people[character_id].attributes.get(attribute, 50) >= 99: return 'Already 99.'
        if self.camp(character_id): return 'Already in a camp.'
        start, end = self.camp_window()
        if self.phase == 'season' and (self.season_over() or start >= end):
            return 'No matchdays left this season; book in the pre-season.'
        cash = self.club(self.control)['cash']
        if cash < 0: return 'The club is in debt.'
        if self.camp_price(character_id) > cash: return 'Not enough money.'
        return None

    def book_camp(self, character_id, attribute):
        reason = self.can_camp(character_id, attribute)
        if reason: raise ValueError(reason)
        start, end = self.camp_window()
        price = self.camp_price(character_id)
        self.camps[character_id] = dict(club=self.control, attribute=attribute, season=self.data['season'],
                                        start=start, end=end, price=price)
        self.pay(self.control, -price, 'camp', f'{self.people[character_id].name}: +{CAMP_BOOST} '
                                               f'{attribute.replace("_", " ")}, matchdays {start+1}-{end}')
        return price

    @property
    def scouted(self): return self.data.setdefault('scouted', {})

    def is_scouted(self, club_id):
        """True if you may see this club's players: your own club, a scout report this season, or no club yet."""
        return self.control is None or club_id == self.control or self.scouted.get(club_id) == self.data['season']

    def visible(self, character_id):
        """Attributes, fits, ratings, value and fee are shown for free agents, your players and scouted clubs."""
        club = self.club_of(character_id)
        return club is None or self.is_scouted(club)

    def can_scout(self, club_id):
        if self.club(club_id) is None: return 'Unknown club.'
        if self.is_scouted(club_id): return 'Already scouted this season.'
        if self.phase == 'season' and self.season_over(): return 'The season is over; scout in the pre-season.'
        cash = self.club(self.control)['cash']
        if cash < 0: return 'The club is in debt.'
        if SCOUT_FEE > cash: return 'Not enough money.'
        return None

    def scout(self, club_id):
        reason = self.can_scout(club_id)
        if reason: raise ValueError(reason)
        self.scouted[club_id] = self.data['season']
        self.pay(self.control, -SCOUT_FEE, 'scout', f'Report on {self.name_of(club_id)}, season {self.data["season"]}')
        return SCOUT_FEE

    def day_fixtures(self, day=None):
        day = self.matchday if day is None else day
        return [i for i, fx in enumerate(self.fixtures) if fx['matchday'] == day]

    def own_fixture(self, day=None):
        """Index of the controlled club's fixture on this matchday (None if it has no match). v0.68: a cup tie can
        get a sudden-death round on the same day: the one still to play, else the last."""
        mine = [i for i in self.day_fixtures(day) if self.control in (self.fixtures[i]['left'], self.fixtures[i]['right'])]
        return next((i for i in mine if self.fixtures[i]['result'] is None), mine[-1] if mine else None)

    def day_done(self, day=None):
        return all(self.fixtures[i]['result'] is not None for i in self.day_fixtures(day))

    def season_over(self):
        if self.phase != 'season' or not self.fixtures: return False
        return self.matchday >= self.matchdays-1 and self.day_done(self.matchdays-1)

    def table(self, tier=None):
        """Standings, best first: dicts with club, played, won, drawn, lost, points, sdiff, ddiff. With two
        leagues, `tier` picks one (default: the controlled club's league, else League A)."""
        if tier is None: tier = self.tier_of(self.control) if self.control else 0
        rows = {c['id']: dict(club=c['id'], played=0, won=0, drawn=0, lost=0, points=0, sdiff=0, ddiff=0.0)
                for c in self.clubs if self.tier_of(c['id']) == tier}
        for fx in self.fixtures:
            r = fx['result']
            if r is None or fx.get('tier', 0) != tier: continue
            for side, cid in enumerate((fx['left'], fx['right'])):
                row = rows[cid]
                row['played'] += 1
                outcome = 'draw' if r['winner'] is None else ('win' if r['winner'] == side else 'loss')
                row[{'win': 'won', 'draw': 'drawn', 'loss': 'lost'}[outcome]] += 1
                row['points'] += POINTS[outcome]
                diff = r.get('points', r['survivors'])
                row['sdiff'] += diff[side]-diff[1-side]
                row['ddiff'] += r['damage'][side]-r['damage'][1-side]
        return sorted(rows.values(), key=lambda row: (-row['points'], -row['sdiff'], -row['ddiff'],
                                                      self.name_of(row['club']).casefold()))

    def club_strength(self, club_id, by_id):
        club = self.club(club_id)
        if not club['members']: return 0.0          # v0.65: an empty-squads start
        return round(sum(strength(by_id[c]) for c in club['members'])/len(club['members']), 1)

    # --- changing -----------------------------------------------------------------
    def record(self, index, result):
        """Store a finished fixture's result (from result_of). A result is never overwritten."""
        fx = self.fixtures[index]
        if fx['result'] is not None: return False
        if fx['matchday'] != self.matchday: raise ValueError('That fixture is not on the current matchday.')
        fx['result'] = result
        cup = self.is_cup(fx)                                            # v0.68: cup ties keep their own stats
        fx['income'] = [(self.cup_income if cup else self.match_income)(fx, side) for side in (0, 1)]
        for side, cid in enumerate((fx['left'], fx['right'])):
            parts = fx['income'][side]
            self.pay(cid, sum(parts.values()), 'match', (f'{CUP_NAME}: ' if cup else '') +
                     f'vs {self.name_of((fx["right"], fx["left"])[side])}', parts)
            outcome = 'drawn' if result['winner'] is None else ('won' if result['winner'] == side else 'lost')
            for line in (result.get('stats') or [[], []])[side]:
                if cup: self.add_cup_stats(line, cid, outcome)
                else: self.add_stats(line, cid, outcome)
            if not cup: self.add_club_stats(cid, (result.get('stats') or [[], []])[side])      # v0.66
            self.play_together([l['id'] for l in (result.get('stats') or [[], []])[side] if l['id'] in self.people])
        for side in (0, 1): self.injure_after(fx, side, result)          # v0.58
        if cup: self.cup_after(index)
        return True

    def add_stats(self, line, club_id, outcome):
        """v0.53: add one player's match line to their totals for this season."""
        season = self.data['stats'].setdefault(str(self.data['season']), {})
        t = season.setdefault(line['id'], dict({k: 0 for k in STAT_KEYS}, matches=0, won=0, drawn=0, lost=0, classes={}))
        t['club'] = club_id
        t['matches'] += 1
        t[outcome] += 1
        for k in STAT_KEYS: t[k] = round(t.get(k, 0)+line.get(k, 0), 1)       # v0.67: older saves lack new keys
        for cls, n in line.get('classes', {}).items(): t['classes'][cls] = t['classes'].get(cls, 0)+n

    def add_club_stats(self, club_id, lines):
        """v0.66: a club's own totals for the season, from the lines of the players it fielded (a player who moves
        clubs later still counts for the club they played for)."""
        from league_stats import empty_line, add_line
        season = self.data.setdefault('club_stats', {}).setdefault(str(self.data['season']), {})
        t = season.setdefault(club_id, empty_line())
        for line in lines: add_line(t, dict(line, matches=0, won=0, drawn=0, lost=0))

    # --- v0.66: the stats page --------------------------------------------------------
    def stat_seasons(self):
        """Seasons that have stats, oldest first (the current one always included)."""
        return sorted({int(s) for s in self.data['stats']} | {self.data['season']})

    def season_lines(self, season):
        """{player: totals} for a season number, or for season 'all' (every season added up, club = the latest)."""
        if season != 'all': return self.data['stats'].get(str(season), {})
        from league_stats import empty_line, add_line
        out = {}
        for s in sorted(self.data['stats'], key=int):
            for cid, t in self.data['stats'][s].items():
                add_line(out.setdefault(cid, empty_line()), t)
                out[cid]['club'] = t.get('club')
        return out

    def club_records(self, season):
        """{club: dict(played, won, drawn, lost)} for a season number or 'all'."""
        keys = ('played', 'won', 'drawn', 'lost')
        if season == 'all':
            out = {}
            for s in self.stat_seasons():
                for cid, r in self.club_records(s).items():
                    row = out.setdefault(cid, dict.fromkeys(keys, 0))
                    for k in keys: row[k] += r[k]
            return out
        if season == self.data['season']:
            tables = [self.table(t) for t in range(self.tiers)]
        else:
            h = next((h for h in self.data['history'] if h['season'] == season), None)
            tables = (h.get('tables') or [h['table']]) if h else []
        return {row['club']: {k: row[k] for k in keys} for table in tables for row in table}

    def club_totals(self, season):
        """{club: totals} for a season number or 'all': the club's own totals where kept (v0.66 on), otherwise
        its players' lines added up (by the club they last played for that season)."""
        from league_stats import empty_line, add_line
        seasons = self.stat_seasons() if season == 'all' else [season]
        out = {}
        for s in seasons:
            kept = self.data.get('club_stats', {}).get(str(s))
            if kept is None:
                kept = {}
                for t in self.data['stats'].get(str(s), {}).values():
                    if t.get('club'): add_line(kept.setdefault(t['club'], empty_line()), t)
            for cid, t in kept.items(): add_line(out.setdefault(cid, empty_line()), t)
        return out

    def log_contract(self, character_id, k, season, forced=False):
        self.data['contract_log'].setdefault(character_id, []).append(
            dict(club=k['club'], start=season, until=k['until'], fee=k['fee'], seasons=k['seasons'], fill_in=bool(forced)))

    def player_seasons(self, character_id):
        """[(season number, totals)] for every season the player played in this career, newest first."""
        out = [(int(s), totals[character_id]) for s, totals in self.data['stats'].items() if character_id in totals]
        return sorted(out, reverse=True)

    def career_totals(self, character_id):
        """The player's totals over all seasons (None if they never played)."""
        seasons = self.player_seasons(character_id)
        if not seasons: return None
        out = dict({k: 0 for k in STAT_KEYS}, matches=0, won=0, drawn=0, lost=0, classes={})
        for _, t in seasons:
            for k in STAT_KEYS+('matches', 'won', 'drawn', 'lost'): out[k] = round(out[k]+t.get(k, 0), 1)
            for cls, n in t['classes'].items(): out['classes'][cls] = out['classes'].get(cls, 0)+n
        return out

    def club_of(self, character_id):
        """The club the player is under contract with, or None (free agent)."""
        k = self.contracts.get(character_id)
        return k['club'] if k else None

    def match_income(self, fx, side):
        """What one side earns from a recorded match: league share, tickets, result bonus, charisma bonus."""
        r = fx['result']
        parts = dict(share=LEAGUE_SHARE, tickets=TICKETS)
        if r['winner'] is None: parts['draw'] = DRAW_BONUS
        elif r['winner'] == side: parts['win'] = WIN_BONUS
        played = (r.get('played') or [[], []])[side]
        people = {i: self.effective(i, fx['matchday']) for i in played if i in self.people}   # v0.55: camps count
        parts['charisma'] = charisma_bonus(played, people)
        scale = self.income_scale
        return {k: int(round(v*scale/100))*100 for k, v in parts.items()}

    @property
    def income_scale(self):
        """v0.54: match income per match is scaled so a season earns the same whatever its length."""
        return MATCH_REVENUE*(REFERENCE_DAYS/self.season_days if self.season_days else 1)     # v1.5.1: 30% less

    def pay(self, club_id, amount, kind, note='', parts=None):
        """Change a club's cash; the controlled club's changes go in the ledger."""
        self.club(club_id)['cash'] += amount
        if club_id == self.control:
            entry = dict(season=self.data['season'], matchday=self.matchday, kind=kind, amount=amount, note=note)
            if parts: entry['parts'] = parts
            self.data['ledger'].append(entry)

    def next_matchday(self):
        """Move on a matchday; v0.56: then a transfer round (returns its summary)."""
        if not self.day_done(): raise ValueError('This matchday still has matches to play.')
        if self.matchday >= self.matchdays-1: raise ValueError('The season is over.')
        self.data['matchday'] += 1
        r = self.cup_round_of_day()
        if r is not None: self.make_cup_round(r)                        # v0.68: a cup day
        return self.transfer_round()

    def close_season(self):
        """The season is over: archive the tables, pay prize money (v1.4: less in lower leagues), move the top
        MOVERS of each lower league up and the bottom MOVERS of the league above down, end contracts that run out
        (those players become free agents), bring in new free agents (v1.4) and open the pre-season, where the
        player signs first. Returns the controlled club's players whose contracts ended."""
        if not self.season_over(): raise ValueError('The season is not over.')
        season = self.data['season']
        tables = [self.table(t) for t in range(self.tiers)]
        prizes = {}
        for tier, table in enumerate(tables):
            n = len(table)
            for place, row in enumerate(table, 1):
                prizes[row['club']] = league_prize(place, n, tier)
                where = f' in {TIER_NAMES[tier]}' if self.tiers > 1 else ''
                self.pay(row['club'], prizes[row['club']], 'prize', f'Finished {place}. of {n}{where}')
        moves = [dict(tier=t, up=[row['club'] for row in tables[t+1][:MOVERS]],
                      down=[row['club'] for row in tables[t][-MOVERS:]]) for t in range(self.tiers-1)]
        for m in moves:
            for cid in m['up']: self.club(cid)['tier'] = m['tier']
            for cid in m['down']: self.club(cid)['tier'] = m['tier']+1
        up = [cid for m in moves for cid in m['up']]
        down = [cid for m in moves for cid in m['down']]
        rows = lambda table: [dict(row, name=self.name_of(row['club']), prize=prizes[row['club']]) for row in table]
        from scouting import archive                     # v0.69: results kept for form and head-to-head
        archive(self, season)
        self.data['history'].append(dict(season=season, champion=tables[0][0]['club'], table=rows(tables[0]),
                                         tables=[rows(t) for t in tables], promoted=up, relegated=down, moves=moves))
        if self.cup is not None:                         # v0.68: the cup's final places
            self.data['history'][-1]['cup'] = self.cup['places']
        from awards import season_awards                 # v0.67: the season's awards, shown at the ceremony
        self.data['awards'][str(season)] = season_awards(self, season)
        self.data['ceremony'] = season
        self.develop(season)                     # v0.57: growth and decline from this season's playing time
        self.fade_familiarity(season)            # v0.59: pairs apart this season drift
        self.club_renewals()                     # v1.7: each computer club keeps its best player whose contract ends
        renewed = sorted([cid, k['club']] for cid, k in self.contracts.items() if k.get('renewed') == season)
        ended = []
        for cid, k in list(self.contracts.items()):
            if k['until'] > season: continue
            club = self.club(k['club'])
            if k['club'] == self.control: ended.append(cid)
            self._leave(club, cid)
            del self.contracts[cid]
            self.data['free_agents'].append(cid)
        retiring = set(self.retire_after(season))        # v0.69: careers of 9-12 seasons end here
        ended = [cid for cid in ended if cid not in retiring]
        new = self.arrivals(season, len(retiring))      # v1.4: new free agents arrive
        self.data['history'][-1].update(retired=sorted(retiring), newcomers=new,    # v1.5: for the season news
                                        renewed=renewed)                        # v1.7
        left = self.data.get('leavers') or {}
        if left.get('season') == season: self.data['history'][-1]['leavers'] = left['players']
        self.data['free_agents'].sort()
        self.data['ended'] = ended
        self.data['season'] += 1
        self.data['phase'], self.data['fixtures'], self.data['matchday'] = 'preseason', [], 0
        # v0.55: camps and scout reports last only the season they were bought for.
        season = self.data['season']
        self.data['camps'] = {cid: k for cid, k in self.camps.items() if k['season'] >= season}
        self.data['scouted'] = {cid: n for cid, n in self.scouted.items() if n >= season}
        # v0.56: unsold players come off the transfer list; computer clubs short of money list for the pre-season.
        self.data['listed'], self.data['offers'] = {}, {}
        self.data['injuries'] = {}                    # v0.58: injuries heal over the pre-season
        self.data['moved'] = {cid: n for cid, n in self.moved.items() if n >= season}
        self.cpu_listings()
        return ended

    def arrivals(self, season, retired):
        """v1.4: FA_TRICKLE waiting characters, plus one for each player who retired, join the free agents
        (drawn at random from the career seed and the season). Returns their ids."""
        waiting = self.data.setdefault('waiting', [])
        rng = random.Random(self.data['seed']*41+season)
        new = sorted(rng.sample(waiting, min(len(waiting), FA_TRICKLE+retired)))
        for cid in new:
            waiting.remove(cid)
            self.data['free_agents'].append(cid)
        self.data['newcomers'] = dict(season=season, players=new)
        return new

    def start_season(self, seed=None):
        """End the pre-season: computer clubs sign (worst finisher first, one per club per round), any club under
        SQUAD_MIN gets the cheapest free agents from the league, every unpaid fee is paid, fixtures are made.
        Refused while the controlled club is under SQUAD_MIN but could still afford a signing itself."""
        if self.phase != 'preseason': raise ValueError('The season has already started.')
        if self.drafting: raise ValueError('Finish the draft first.')
        mine = self.control
        if mine and len(self.squad(mine)) < SQUAD_MIN and self.cheapest_affordable(mine) is not None:
            raise ValueError(f'Your squad needs {SQUAD_MIN} players: sign {SQUAD_MIN-len(self.squad(mine))} more first.')
        rng = random.Random((self.data['seed'] if seed is None else seed)*7919+self.data['season'])
        moves = self.transfer_round()            # v0.56: the pre-season's transfer round (you had first pick)
        if self.empty_start: signed = self.cpu_draft()            # v0.65.2: picks made in the draft
        else: signed = self.cpu_signings(rng)
        filled = {}
        for club in self.clubs:
            while len(self.squad(club['id'])) < SQUAD_MIN and self.data['free_agents']:
                cheapest = min((self.people[c] for c in self.data['free_agents']),
                               key=lambda ch: (season_fee(ch), -strength(ch), ch.character_id))
                self.sign(club['id'], cheapest.character_id, 1, forced=True)
                filled[club['id']] = filled.get(club['id'], 0)+1
        season = self.data['season']
        for cid, k in self.contracts.items():
            if k['paid'] < season:
                self.pay(k['club'], -k['fee'], 'fee', f'{self.people[cid].name if cid in self.people else cid} '
                                                       f'(season {season} of contract)')
                k['paid'] = season
        left = self.trim_market()                 # v1.7: at most FA_CAP free agents stay
        self.data['phase'] = 'season'
        self.make_fixtures()
        return dict(signed=signed, filled=filled, transfers=moves, left=left)

    def trim_market(self):
        """v1.7: at the start of a season, free agents over FA_CAP leave the market and wait again (see arrivals):
        longest without a club first, then the weakest. data['idle'] counts the season starts each free agent has
        seen without a club. Returns the ids that left, also kept in data['leavers'] for the hub and the news."""
        agents, was = self.data['free_agents'], self.data.get('idle', {})
        idle = {cid: was.get(cid, 0)+1 for cid in agents}
        order = sorted((cid for cid in agents if cid in self.people),
                       key=lambda cid: (-idle[cid], strength(self.people[cid]), cid))
        left = sorted(order[:max(0, len(agents)-FA_CAP)])
        gone = set(left)
        self.data['free_agents'] = [cid for cid in agents if cid not in gone]
        self.data['waiting'] = sorted(self.data.get('waiting', [])+left)
        self.data['idle'] = {cid: n for cid, n in idle.items() if cid not in gone}
        self.data['leavers'] = dict(season=self.data['season'], players=left)
        return left

    def cheapest_affordable(self, club_id):
        """The cheapest free agent the club could sign now (1 season), or None."""
        options = [self.people[c] for c in self.data['free_agents'] if c in self.people]
        options = [ch for ch in options if self.can_sign(club_id, ch, 1) is None]
        return min(options, key=lambda ch: (self.signing_cost(ch, 1)[1], ch.character_id), default=None)

    def cpu_signings(self, rng):
        """Computer clubs fill their squads toward SQUAD_MAX, keeping CPU_RESERVE after this season's fees. Each
        round every club that wants a player signs one, worst finisher first; each picks the strongest player whose
        fee fits its money per open place (contract length 1-4 at random)."""
        last = self.data['history'][-1] if self.data['history'] else None
        tables = (last.get('tables') or [last['table']]) if last else []
        order = [row['club'] for t in reversed(tables) for row in reversed(t)] or [c['id'] for c in self.clubs]
        order = [cid for cid in order if cid != self.control and self.club(cid)]
        signed = {}
        while True:
            any_signed = False
            for cid in order:
                size = len(self.squad(cid))
                if size >= SQUAD_MAX or not self.data['free_agents']: continue
                club = self.club(cid)
                budget = club['cash']-self.committed(cid)-CPU_RESERVE
                if club['cash'] < 0 or (budget <= 0 and size >= SQUAD_MIN): continue
                seasons = rng.choice(CONTRACT_SEASONS)
                per_place = budget/(SQUAD_MAX-size)
                options = [self.people[c] for c in self.data['free_agents'] if c in self.people]
                options = [ch for ch in options if season_fee(ch, seasons) <= per_place
                           and self.can_sign(cid, ch, seasons) is None]
                if not options: continue
                pick = max(options, key=lambda ch: (strength(ch), ch.character_id))
                self.sign(cid, pick.character_id, seasons)
                signed[cid] = signed.get(cid, 0)+1
                any_signed = True
            if not any_signed: return signed

    # --- v0.65.2: the draft of an empty-squads start (the user takes part) -----------------
    @property
    def draft(self): return self.data.get('draft')

    @property
    def drafting(self):
        """True while the empty-squads draft is under way."""
        d = self.draft
        return d is not None and not d['done']

    def begin_draft(self):
        """Every club, yours included, signs one free agent a round, in a new random order every round (the
        user's rule). Computer clubs pick at once; the draft waits on your turn. Prices are the usual fees."""
        self.data['draft'] = dict(round=0, order=[], pos=0, signed=False, done=False, out=[], log=[], rounds=[])
        self._draft_round()
        return self.draft_advance()

    def _draft_round(self):
        d = self.data['draft']
        d['round'] += 1
        order = [c['id'] for c in self.clubs]
        random.Random(self.data['seed']*7919+d['round']*104729).shuffle(order)
        d['order'], d['pos'], d['signed'] = order, 0, False
        d['rounds'].append(list(order))

    def draft_turn(self):
        """The club whose pick it is (None when the draft is not under way)."""
        d = self.draft
        if not self.drafting or d['pos'] >= len(d['order']): return None
        return d['order'][d['pos']]

    def can_draft(self, club_id):
        """Whether a club still takes players: room in its squad and money for someone (computer clubs stop
        at EMPTY_TARGET; you may go to SQUAD_MAX, or say you are done)."""
        if not self.data['free_agents'] or club_id in self.draft['out']: return False
        if club_id == self.control:
            return len(self.squad(club_id)) < SQUAD_MAX and self.cheapest_affordable(club_id) is not None
        return len(self.squad(club_id)) < EMPTY_TARGET

    def draft_advance(self):
        """Computer clubs pick until it is your turn or the draft is over (a whole round without a signing).
        Returns the picks made, as log entries."""
        d, made = self.data['draft'], []
        while not d['done']:
            if d['pos'] >= len(d['order']):
                if not d['signed']:
                    self._finish_draft()
                    break
                self._draft_round()
                continue
            cid = d['order'][d['pos']]
            if cid == self.control and self.can_draft(cid): break
            if cid != self.control and self.can_draft(cid):
                pick = self._cpu_draft_pick(cid, random.Random(self.data['seed']*31+d['round']*1009+d['pos']))
                if pick: made.append(pick)
            d['pos'] += 1
        return made

    def _cpu_draft_pick(self, cid, rng):
        """A computer club's pick: a Healer and a Tank first (players whose best class it is, when one fits the
        money), then the strongest player whose fee fits its money per open place (CPU_RESERVE kept)."""
        size = len(self.squad(cid))
        club = self.club(cid)
        budget = club['cash']-self.committed(cid)-CPU_RESERVE
        seasons = rng.choice(CONTRACT_SEASONS)
        per_place = budget/(EMPTY_TARGET-size)
        options = [self.people[c] for c in self.data['free_agents'] if c in self.people]
        options = [ch for ch in options if season_fee(ch, seasons) <= per_place and self.can_sign(cid, ch, seasons) is None]
        if not options: return None
        have = {best_fit(self.people[x]) for x in self.squad(cid)}
        for need in ('Healer', 'Tank'):
            fits = [ch for ch in options if best_fit(ch) == need]
            if need not in have and fits:
                options = fits
                break
        pick = max(options, key=lambda ch: (strength(ch), ch.character_id))
        self.sign(cid, pick.character_id, seasons)
        return self._draft_log(cid, pick.character_id, seasons)

    def _draft_log(self, cid, character_id, seasons):
        d = self.data['draft']
        d['signed'] = True
        entry = dict(round=d['round'], pick=d['pos']+1, club=cid, player=character_id, seasons=seasons)
        d['log'].append(entry)
        return entry

    def draft_pick(self, character_id, seasons):
        """Your pick on your turn; then the computer clubs pick up to your next turn. Returns their picks."""
        if self.draft_turn() != self.control: raise ValueError('It is not your turn in the draft.')
        self.sign(self.control, character_id, seasons)
        self._draft_log(self.control, character_id, seasons)
        self.data['draft']['pos'] += 1
        return self.draft_advance()

    def draft_pass(self, done=False):
        """Skip your turn this round; done=True: take no more players in this draft."""
        if self.draft_turn() != self.control: raise ValueError('It is not your turn in the draft.')
        if done: self.data['draft']['out'].append(self.control)
        self.data['draft']['pos'] += 1
        return self.draft_advance()

    def _finish_draft(self):
        """The draft is over: each computer club's five strongest start (one Healer, one Tank, best attack classes)."""
        self.data['draft']['done'] = True
        for club in self.clubs:
            if club['id'] != self.control and club['members']+club['bench']: self.arrange_cpu_squad(club['id'])

    def cpu_draft(self, rng=None):
        """The whole draft without you (a league whose draft never began): your turns are passed."""
        if self.draft is None: self.begin_draft()
        while self.drafting: self.draft_pass(done=True)
        signed = {}
        for e in self.draft['log']:
            if e['club'] != self.control: signed[e['club']] = signed.get(e['club'], 0)+1
        return signed

    def arrange_cpu_squad(self, club_id):
        """A computer club's five strongest start (one Healer, one Tank, the rest their best attack class)."""
        club = self.club(club_id)
        ids = sorted(club['members']+club['bench'], key=lambda c: (-strength(self.people[c]), c))
        club['members'], club['bench'] = ids[:STARTERS], ids[STARTERS:]
        club['classes'] = mixed_classes([self.people[c] for c in club['members']]) if len(club['members']) == STARTERS \
            else [best_fit(self.people[c]) for c in club['members']]
        club['bench_classes'] = [best_fit(self.people[c]) for c in club['bench']]
        club.pop('roles', None), club.pop('partners', None)

    def set_role(self, slot, role):
        """v0.65: the role of one of your starters (the others keep theirs; unset roles start from Auto roles)."""
        if role not in ROLES: raise ValueError('Unknown role.')
        club = self.club(self.control)
        if not 0 <= slot < len(club['members']) or len(club['members']) != STARTERS: return
        roles = self.roles_of(self.control)
        roles[slot] = role
        club['roles'] = roles
        club['sides'] = [s if r == 'Flank' else 'Auto' for s, r in zip(self.sides_of(self.control), roles)]
        club.pop('partners', None)               # escort partners follow the roles (defaults by class)

    def sides_of(self, club_id):
        """v1.13: the lane picked for each starter (Auto unless you picked one with your own roles)."""
        club = self.club(club_id)
        return list(club['sides']) if valid_roles(club.get('roles')) and valid_sides(club.get('sides')) else ['Auto']*STARTERS

    def cycle_side(self, slot):
        """v1.13: your Flanker's lane: Auto, Top, Bottom. Picking one makes the roles your own."""
        roles = self.roles_of(self.control)
        if not 0 <= slot < len(roles) or roles[slot] != 'Flank': return
        sides = self.sides_of(self.control)
        sides[slot] = SIDES[(SIDES.index(sides[slot])+1) % len(SIDES)]
        club = self.club(self.control)
        club['roles'], club['sides'] = roles, sides

    def cycle_focus(self):
        """v1.13: your club's focus-fire rule."""
        club = self.club(self.control)
        now = club.get('focus') if club.get('focus') in FOCUS_RULES else FOCUS_RULES[0]
        club['focus'] = FOCUS_RULES[(FOCUS_RULES.index(now)+1) % len(FOCUS_RULES)]

    # --- saved setups (v1.14) ------------------------------------------------------
    @property
    def setups(self):
        """Your saved team setups, one per slot (None: empty)."""
        return self.data.setdefault('setups', [None]*SETUP_SLOTS)

    def current_setup(self):
        """How your team is set up now: who starts and sits where, every class, the starters' roles (None: Auto
        roles) and flank sides, and the focus-fire rule."""
        club = self.club(self.control)
        roles = list(club['roles']) if valid_roles(club.get('roles')) else None
        return dict(players=club['members']+club['bench'], classes=club['classes']+club['bench_classes'], roles=roles,
                    sides=self.sides_of(self.control), focus=club.get('focus') or FOCUS_RULES[0])

    def save_setup(self, slot):
        if len(self.club(self.control)['members']) != STARTERS: raise ValueError('A setup needs five starters.')
        self.setups[slot] = self.current_setup()

    def load_setup(self, slot):
        """Set your team up as saved. A saved starter who has left the club is replaced by the best fit for that
        class among the players the setup does not start (healthy ones first); class and role stay with the
        position. Players signed since go to the end of the bench with their present class. The squad itself never
        changes. Returns [(who left, who takes the place)]."""
        setup, club = self.setups[slot], self.club(self.control)
        if setup is None: raise ValueError('This slot is empty.')
        if len(club['members']) != STARTERS: raise ValueError('A setup needs five starters.')
        now = dict(zip(club['members']+club['bench'], club['classes']+club['bench_classes']))
        saved = dict(zip(setup['players'], setup['classes']))
        starters = [cid if cid in now else None for cid in setup['players'][:STARTERS]]
        classes, changes = list(setup['classes'][:STARTERS]), []
        for i, cid in enumerate(starters):
            if cid is not None: continue
            spare = [x for x in now if x not in starters]
            starters[i] = max(spare, key=lambda x: (not self.injury(x), fit(self.people[x], classes[i]), x))
            changes.append((setup['players'][i], starters[i]))
        bench = [x for x in list(saved)+list(now) if x in now and x not in starters]
        bench = list(dict.fromkeys(bench))
        club['members'], club['classes'] = starters, classes
        club['bench'], club['bench_classes'] = bench, [saved.get(x, now[x]) for x in bench]
        for key in ('roles', 'sides', 'partners'): club.pop(key, None)
        if setup['roles'] is not None: club['roles'], club['sides'] = list(setup['roles']), list(setup['sides'])
        club['focus'] = setup['focus']
        return changes

    def roles_of(self, club_id):
        """v0.65: a club's roles: its saved ones, else the builder's Auto roles for its classes."""
        club = self.club(club_id)
        if valid_roles(club.get('roles')): return list(club['roles'])
        return auto_roles(list(club['classes'])) if len(club['classes']) == STARTERS else ['Free']*STARTERS

    def sign(self, club_id, character_id, seasons, forced=False):
        """Sign a free agent for 1-4 seasons and pay now (full fee before the season, the share left during it).
        `forced` is the league's fill-in: no checks on money (the club may go into debt)."""
        ch = self.people.get(character_id)
        if ch is None: raise ValueError('Unknown character.')
        if not forced:
            reason = self.can_sign(club_id, ch, seasons)
            if reason: raise ValueError(reason)
        fee, now = self.signing_cost(ch, seasons)
        season = self.data['season']
        self.data['free_agents'].remove(character_id)
        self.data.get('idle', {}).pop(character_id, None)      # v1.7
        self.contracts[character_id] = dict(club=club_id, until=season+seasons-1, fee=fee, paid=season, seasons=seasons)
        self.log_contract(character_id, self.contracts[character_id], season, forced)
        self._join(self.club(club_id), character_id)
        self.pay(club_id, -now, 'signing', f'{ch.name}, {seasons} season{"s" if seasons > 1 else ""}'
                                           f'{" (league fill-in)" if forced else ""}')
        return now

    def _join(self, club, character_id):
        """A new player joins: a starter while the club has fewer than 5, else the bench; plays their best class."""
        cls = best_fit(self.people[character_id])
        if len(club['members']) < STARTERS:
            club['members'].append(character_id)
            club['classes'].append(cls)
            club.pop('roles', None), club.pop('partners', None)
        else:
            club['bench'].append(character_id)
            club['bench_classes'].append(cls)

    # --- C3: transfers (v0.56) -----------------------------------------------------
    @property
    def listed(self): return self.data.setdefault('listed', {})

    @property
    def offers(self): return self.data.setdefault('offers', {})

    @property
    def transfers(self): return self.data.setdefault('transfers', [])

    @property
    def moved(self): return self.data.setdefault('moved', {})

    def has_moved(self, character_id):
        return self.moved.get(character_id) == self.data['season']

    def owed(self, character_id):
        """Fees still to be paid on the player's contract: seasons not paid yet, plus the share of the season under
        way that is still to come (that season's fee was paid when it started)."""
        k = self.contracts[character_id]
        left = max(0, k['until']-k['paid'])*k['fee']
        if self.phase == 'season' and k['paid'] >= self.data['season'] and self.season_days:
            left += k['fee']*max(0, self.season_days-self.matchday)/self.season_days
        return left

    def standard_fee(self, character_id):
        """The transfer value: the fees still owed, at least one season's fee."""
        return max(self.contracts[character_id]['fee'], round_k(self.owed(character_id)))

    def top_two(self, character_id):
        club = self.club_of(character_id)
        ranked = sorted(self.squad(club), key=lambda x: (-strength(self.people[x]), x))
        return character_id in ranked[:2]

    def asking_price(self, character_id):
        """The selling club's price: the list price, else the standard fee (x STAR_MARKUP for its best two)."""
        if character_id in self.listed: return self.listed[character_id]['ask']
        return round_k(self.standard_fee(character_id)*(STAR_MARKUP if self.top_two(character_id) else 1))

    def can_buy(self, character_id, seasons=1):
        """None if the controlled club may buy this player from their club now (at asking_price), else why not."""
        seller = self.club_of(character_id)
        if seller is None: return 'A free agent: sign them on the Free agents page.'
        if seller == self.control: return 'Already your player.'
        if seasons not in CONTRACT_SEASONS: return 'Contracts run 1 to 4 seasons.'
        if self.has_moved(character_id): return 'Already moved clubs this season.'
        if self.phase == 'season' and self.season_over(): return 'The season is over; trade in the pre-season.'
        if len(self.squad(self.control)) >= SQUAD_MAX: return f'Your squad is full ({SQUAD_MAX}): sell or release someone first.'
        if len(self.squad(seller))-1 < SQUAD_MIN: return f'{self.name_of(seller)} would have fewer than {SQUAD_MIN} players.'
        if self.injury_clash(self.control, character_id): return f'Injured, and you already have {INJURY_CAP} injured players.'
        cash = self.club(self.control)['cash']
        if cash < 0: return 'The club is in debt.'
        if self.asking_price(character_id)+self.signing_cost(self.people[character_id], seasons)[1] > cash:
            return 'Not enough money.'
        return None

    def buy(self, character_id, seasons):
        reason = self.can_buy(character_id, seasons)
        if reason: raise ValueError(reason)
        price = self.asking_price(character_id)
        return self._transfer(character_id, self.control, price, seasons, 'listed' if character_id in self.listed else 'direct')

    def _transfer(self, character_id, buyer, price, seasons, kind):
        """Move a player: the buyer pays the seller `price`, then signs the player for `seasons` (paying now as
        for a signing: the full fee before the season, the share left during it)."""
        seller = self.club_of(character_id)
        ch = self.people[character_id]
        standard = self.standard_fee(character_id)
        fee, now = self.signing_cost(ch, seasons)
        out = self.room_maker(buyer, character_id)
        self._leave(self.club(seller), character_id)
        del self.contracts[character_id]
        self.listed.pop(character_id, None), self.offers.pop(character_id, None)
        if self.camps.get(character_id, {}).get('club') != buyer: self.camps.pop(character_id, None)
        self.pay(seller, price, 'transfer', f'{ch.name} sold to {self.name_of(buyer)}')
        self.pay(buyer, -price, 'transfer', f'{ch.name} bought from {self.name_of(seller)}')
        season = self.data['season']
        self.contracts[character_id] = dict(club=buyer, until=season+seasons-1, fee=fee, paid=season, seasons=seasons)
        self.log_contract(character_id, self.contracts[character_id], season)
        self._join(self.club(buyer), character_id)
        self.pay(buyer, -now, 'signing', f'{ch.name}, {seasons} season{"s" if seasons > 1 else ""} (transfer)')
        if buyer != self.control:
            self._start_signing(buyer, character_id)
            if out: self._release(buyer, out)
        self.moved[character_id] = season
        self.transfers.append(dict(season=season, matchday=self.matchday, phase=self.phase, player=character_id,
                                   seller=seller, buyer=buyer, price=price, standard=standard, kind=kind,
                                   seasons=seasons))
        return price+now

    def release_cost(self, character_id):
        k = self.contracts[character_id]
        return max(0, k['until']-k['paid'])*k['fee']

    def can_release(self, character_id):
        k = self.contracts.get(character_id)
        if not k or k['club'] != self.control: return 'Not your player.'
        if self.phase == 'season' and len(self.squad(self.control))-1 < SQUAD_MIN:
            return f'Your squad would have fewer than {SQUAD_MIN} players.'
        cost = self.release_cost(character_id)
        if cost and cost > self.club(self.control)['cash']: return 'Not enough money.'
        return None

    def release(self, character_id):
        """Release your player: pay every fee still due on the contract now; they become a free agent."""
        reason = self.can_release(character_id)
        if reason: raise ValueError(reason)
        return self._release(self.control, character_id)

    def _release(self, club_id, character_id):
        """The club pays every fee still due on the contract now (a fee not yet paid for the coming season
        included) and the player becomes a free agent."""
        cost = self.release_cost(character_id)
        ch = self.people[character_id]
        self.pay(club_id, -cost, 'release', f'{ch.name}: the rest of the contract')
        self._leave(self.club(club_id), character_id)
        del self.contracts[character_id]
        self.listed.pop(character_id, None), self.offers.pop(character_id, None), self.camps.pop(character_id, None)
        self.data['free_agents'].append(character_id)
        self.data['free_agents'].sort()
        self.transfers.append(dict(season=self.data['season'], matchday=self.matchday, phase=self.phase,
                                   player=character_id, seller=club_id, buyer=None, price=cost, kind='release'))
        return cost

    def can_list(self, character_id, pct):
        k = self.contracts.get(character_id)
        if not k or k['club'] != self.control: return 'Not your player.'
        if pct not in LIST_PCTS: return 'Pick 80, 100, 120 or 150%.'
        if self.has_moved(character_id): return 'Joined this season: list them next season.'
        if self.phase == 'season' and self.season_over(): return 'The season is over; list in the pre-season.'
        return None

    def list_player(self, character_id, pct):
        """Put your player on the transfer list at pct % of the standard fee. In the pre-season the clubs answer
        at once; during the season, at the next matchday."""
        reason = self.can_list(character_id, pct)
        if reason: raise ValueError(reason)
        self.listed[character_id] = dict(club=self.control, ask=round_k(self.standard_fee(character_id)*pct/100),
                                         pct=pct, reason='yours', season=self.data['season'])
        self.offers.pop(character_id, None)
        if self.phase == 'preseason': self.collect_offers([character_id])
        return self.listed[character_id]['ask']

    def unlist(self, character_id):
        if self.listed.get(character_id, {}).get('club') != self.control: return
        self.listed.pop(character_id, None), self.offers.pop(character_id, None)

    def under_pressure(self, club_id):
        """Fighting relegation (bottom 3) or chasing the title (top 2) in its league, once matches are played."""
        table = self.table(self.tier_of(club_id))
        if self.phase != 'season' or not any(row['played'] for row in table): return False
        place = next(k for k, row in enumerate(table) if row['club'] == club_id)+1
        return place <= 2 or place > len(table)-FORM_BOTTOM

    def worth(self, buyer, character_id):
        """What the player is worth to a computer club, in credits (0: it does not want them). They must make its
        starting five stronger, unless the club has fewer than DEPTH_SQUAD players."""
        club = self.club(buyer)
        size = len(self.squad(buyer))
        if not club['members']: return 0
        weakest = min(strength(self.people[x]) for x in club['members'])
        gain = strength(self.people[character_id])-weakest
        if size >= SQUAD_MAX and (gain < FULL_GAIN or not club['bench']): return 0
        if gain <= 0 and size >= DEPTH_SQUAD: return 0
        share = VALUE_BASE+VALUE_PER_POINT*max(0., gain)+(VALUE_PRESSURE if self.under_pressure(buyer) else 0)
        injured = INJURED_VALUE if self.injury(character_id) else 1                 # v0.58
        return self.standard_fee(character_id)*min(VALUE_CAP, share)*injured

    def bid(self, buyer, character_id, ask, rng):
        """A computer club's bid for a listed player: (price, seasons) or None."""
        seller = self.club_of(character_id)
        if buyer in (self.control, seller) or seller is None or self.has_moved(character_id): return None
        club = self.club(buyer)
        if club['cash'] < 0 or self.injury_clash(buyer, character_id): return None
        worth = self.worth(buyer, character_id)
        if not worth: return None
        if worth >= ask: price = ask
        elif worth >= LOWBALL*ask: price = int(worth//1000)*1000      # rounded down: never above the worth
        else: return None
        seasons = rng.choice(CONTRACT_SEASONS)
        if not self.affordable(buyer, character_id, price, seasons): return None
        return price, seasons

    def affordable(self, buyer, character_id, price, seasons):
        """The computer club keeps CPU_RESERVE after the price, the new contract's payment now, the fees it owes,
        and (a full club) paying out the bench player it releases to make room."""
        now = self.signing_cost(self.people[character_id], seasons)[1]
        out = self.room_maker(buyer, character_id)
        extra = self.release_cost(out)-(self.contracts[out]['fee'] if self.contracts[out]['paid'] < self.data['season'] else 0) if out else 0
        return self.club(buyer)['cash']-price-now-extra-self.committed(buyer) >= CPU_RESERVE

    def room_maker(self, buyer, character_id):
        """The player a full computer club releases to fit this signing: its weakest bench player, or the weakest
        starter if they are weaker still (they drop to the bench when the new player starts). None if not full."""
        club = self.club(buyer)
        if buyer == self.control or len(self.squad(buyer)) < SQUAD_MAX: return None
        weakest = min(club['members'], key=lambda x: (strength(self.people[x]), x))
        return min(club['bench']+[weakest], key=lambda x: (strength(self.people[x]), x))

    def _start_signing(self, club_id, character_id):
        """A computer club puts a player it bought into its starting five in place of its weakest starter (if they
        are stronger), and chooses classes again."""
        club = self.club(club_id)
        if character_id not in club['bench']: return
        k = club['bench'].index(character_id)
        weakest = min(club['members'], key=lambda x: (strength(self.people[x]), x))
        if strength(self.people[character_id]) <= strength(self.people[weakest]): return
        i = club['members'].index(weakest)
        club['members'][i], club['bench'][k] = character_id, weakest
        club['classes'] = mixed_classes([self.people[x] for x in club['members']])
        club['bench_classes'][k] = best_fit(self.people[weakest])
        club.pop('roles', None), club.pop('partners', None)

    def bids_for(self, character_id, rng):
        """Every computer club's bid for a listed player, best first: [(buyer, price, seasons)]."""
        ask = self.listed[character_id]['ask']
        out = []
        for club in self.clubs:
            b = self.bid(club['id'], character_id, ask, rng)
            if b: out.append((club['id'], b[0], b[1]))
        return sorted(out, key=lambda x: (-x[1], x[0]))

    def collect_offers(self, ids, rng=None):
        """Offers for your listed players, all clubs at once; earlier offers lapse."""
        rng = rng or self.round_rng()
        for cid in ids:
            if cid in self.listed:
                self.offers[cid] = [dict(buyer=b, price=p, seasons=n) for b, p, n in self.bids_for(cid, rng)]

    def can_accept(self, character_id, buyer):
        offer = next((o for o in self.offers.get(character_id, []) if o['buyer'] == buyer), None)
        if offer is None or self.club_of(character_id) != self.control: return 'That offer has lapsed.'
        if len(self.squad(self.control))-1 < SQUAD_MIN: return f'Your squad would have fewer than {SQUAD_MIN} players.'
        if (self.worth(buyer, character_id) < offer['price'] or self.club(buyer)['cash'] < 0
                or self.injury_clash(buyer, character_id)
                or not self.affordable(buyer, character_id, offer['price'], offer['seasons'])):
            return f'{self.name_of(buyer)} can no longer make this deal.'
        return None

    def accept_offer(self, character_id, buyer):
        reason = self.can_accept(character_id, buyer)
        if reason: raise ValueError(reason)
        offer = next(o for o in self.offers[character_id] if o['buyer'] == buyer)
        self._transfer(character_id, buyer, offer['price'], offer['seasons'], 'offer')
        return offer['price']

    def round_rng(self):
        return random.Random(self.data['seed']*104729+self.data['season']*1000+self.matchday*2+(self.phase == 'preseason'))

    def transfer_round(self):
        """A transfer round. (1) Computer clubs sell players they listed earlier to the best bid of CPU_ACCEPT+ of
        their price (dearest first). (2) They list new players (you see those until the next round). (3) Offers
        for your listed players, all together. Returns a summary."""
        rng = self.round_rng()
        deals = []
        cpu = [cid for cid, l in self.listed.items() if l['club'] != self.control]
        for cid in sorted(cpu, key=lambda c: (-self.listed[c]['ask'], c)):
            if cid not in self.listed or self.club_of(cid) is None: continue
            seller = self.club_of(cid)
            if len(self.squad(seller))-1 < SQUAD_MIN: continue
            bids = self.bids_for(cid, rng)
            if not bids or bids[0][1] < CPU_ACCEPT*self.listed[cid]['ask']: continue
            buyer, price, seasons = bids[0]
            self._transfer(cid, buyer, price, seasons, 'listed')
            deals.append(cid)
        listed = self.cpu_listings()
        mine = [cid for cid, l in self.listed.items() if l['club'] == self.control]
        self.collect_offers(mine, rng)
        return dict(deals=deals, listed=listed, offers=sum(len(self.offers.get(c, [])) for c in mine))

    def form(self, season=None):
        """{player: dict(cls, value, pct, n)}: contribution per minute and its percentile among players whose
        most-played class this season is the same (FORM_MIN_MATCHES+ matches)."""
        totals = self.data['stats'].get(str(season or self.data['season']), {})
        groups = {}
        for cid, t in totals.items():
            cls = main_class(t)
            if t['matches'] < FORM_MIN_MATCHES or not t['seconds'] or cls is None: continue
            groups.setdefault(cls, []).append((contribution(t), cid))
        out = {}
        for cls, rows in groups.items():
            n = len(rows)
            for value, cid in rows:
                below = sum(v < value for v, _ in rows)
                same = sum(v == value for v, _ in rows)-1
                out[cid] = dict(cls=cls, value=round(value, 1), n=n, pct=50 if n == 1 else round(100*(below+same/2)/(n-1)))
        return out

    def cpu_listings(self):
        """Computer clubs put players on the transfer list: in the pre-season or the first half of the season, at
        most MAX_LISTED each, never leaving fewer than KEEP_AFTER_LISTING. Short of money: the dearest contract
        at MONEY_ASK. Poor form (FORM_TRIGGER+ matches, bottom FORM_BOTTOM or under FORM_WIN_RATE wins): the
        starter in the worst form at FORM_ASK. Returns the players listed."""
        if self.phase == 'season' and 2*self.matchday >= self.season_days: return []
        form = self.form() if self.phase == 'season' else {}
        rows = {row['club']: (k, len(t), row) for t in ([self.table(x) for x in range(self.tiers)] if self.phase == 'season' else [])
                for k, row in enumerate(t, 1)}
        out = []
        for club in self.clubs:
            cid = club['id']
            if cid == self.control: continue
            def mine(): return [x for x, l in self.listed.items() if l['club'] == cid]
            def room(): return len(mine()) < MAX_LISTED and len(self.squad(cid))-len(mine())-1 >= KEEP_AFTER_LISTING
            free = [x for x in self.squad(cid) if x not in self.listed and not self.has_moved(x)]
            if room() and free and (club['cash'] < 0 or club['cash'] < self.committed(cid)+CPU_RESERVE):
                pick = max(free, key=lambda x: (self.contracts[x]['fee'], x))
                self._cpu_list(pick, cid, MONEY_ASK, 'money')
                out.append(pick)
            if cid in rows and room() and not any(self.listed[x]['reason'] == 'form' for x in mine()):
                place, n, row = rows[cid]
                poor = row['played'] >= FORM_TRIGGER and (place > n-FORM_BOTTOM or row['won'] < FORM_WIN_RATE*row['played'])
                starters = [x for x in club['members'] if x in form and x not in self.listed and not self.has_moved(x)]
                if poor and starters:
                    pick = min(starters, key=lambda x: (form[x]['pct'], x))
                    self._cpu_list(pick, cid, FORM_ASK, 'form')
                    out.append(pick)
        return out

    def _cpu_list(self, character_id, club_id, share, reason):
        self.listed[character_id] = dict(club=club_id, ask=round_k(self.standard_fee(character_id)*share),
                                         pct=round(100*share), reason=reason, season=self.data['season'])

    def _leave(self, club, character_id):
        """A player whose contract ended leaves; bench players move up so the starters stay first."""
        players = club['members']+club['bench']
        classes = club['classes']+club['bench_classes']
        k = players.index(character_id)
        del players[k], classes[k]
        before = club['members'][:]
        club['members'], club['bench'] = players[:STARTERS], players[STARTERS:]
        club['classes'], club['bench_classes'] = classes[:STARTERS], classes[STARTERS:]
        if club['members'] != before:          # roles and escort partners belong to a lineup
            club.pop('roles', None), club.pop('partners', None)

    def swap(self, a, b):
        """Swap two players of the controlled club by squad position (0-4 starters, then the bench); each keeps
        the class of the position they move into. Not while its fixture is being played."""
        club = self.club(self.control)
        players = club['members']+club['bench']
        if not (0 <= a < len(players) and 0 <= b < len(players)) or a == b: return
        players[a], players[b] = players[b], players[a]
        n = len(club['members'])
        club['members'], club['bench'] = players[:n], players[n:]

    def set_class(self, slot, cls):
        if cls not in CLASSES: raise ValueError('Unknown class.')
        club = self.club(self.control)
        if slot < len(club['members']):
            club['classes'][slot] = cls
        else:
            club['bench_classes'][slot-STARTERS] = cls

    # --- saving -------------------------------------------------------------------
    def save(self, path=None):
        path = Path(path or self.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, prefix=path.name+'.',
                                             suffix='.tmp', delete=False) as file:
                temp = Path(file.name)
                json.dump(self.data, file, ensure_ascii=False, indent=1)
                file.write('\n')
            os.replace(temp, path)
            temp = None
        finally:
            if temp is not None and temp.exists(): temp.unlink()
        self.path = path

    @classmethod
    def load(cls, path, roster=None):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if data.get('schema') != SCHEMA: raise ValueError('Unknown career file version.')
        for key in ('clubs', 'fixtures', 'settings', 'season', 'matchday', 'phase', 'contracts', 'free_agents'):
            if key not in data: raise ValueError(f'Career file has no {key}.')
        data.setdefault('stats', {}), data.setdefault('contract_log', {})        # v0.53 (C2 saves had none)
        data.setdefault('club_stats', {})                                        # v0.66
        data.setdefault('awards', {})                                            # v0.67
        data.setdefault('cup_stats', {})                                         # v0.68
        data.setdefault('camps', {}), data.setdefault('scouted', {})              # v0.55
        for key, empty in (('listed', {}), ('offers', {}), ('transfers', []), ('moved', {}), ('growth', {}),
                           ('injuries', {}), ('injury_log', []), ('familiarity', {}), ('together', {})):
            data.setdefault(key, empty)
        return cls(data, path, roster)


def saves(folder):
    """Saved careers in a folder, newest first: (path, name, season, control club name)."""
    out = []
    for path in sorted(Path(folder).glob('career_*.json'), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            c = Career.load(path)
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            continue
        out.append((path, c.data['name'], c.data['season'], c.name_of(c.control) if c.control else 'no club yet'))
    return out


def new_path(folder):
    return Path(folder)/f'career_{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:4]}.json'


DELETED_FOLDER = 'deleted'


def delete_save(path):
    """v0.66: 'delete' a saved career: the file moves into a 'deleted' folder beside it (move it back to undo).
    Only career_*.json files directly in a careers folder are moved. Returns the new path."""
    path = Path(path)
    if not (path.name.startswith('career_') and path.suffix == '.json') or path.parent.name == DELETED_FOLDER:
        raise ValueError('Not a saved career.')
    if not path.is_file(): raise ValueError('That career is no longer there.')
    target = path.parent/DELETED_FOLDER/path.name
    target.parent.mkdir(exist_ok=True)
    if target.exists(): target = target.with_name(f'{path.stem}_{uuid.uuid4().hex[:4]}.json')
    os.replace(path, target)
    return target
