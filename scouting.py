"""v0.69: the scouting report on your next opponent (drawing only reads the career; nothing here changes it).

Results of past seasons are kept in data['results'] (added at each close_season, from v0.69 on) so recent form and
head-to-head reach back across seasons; the current season comes from its fixtures."""
from career import contribution, main_class, STARTERS

COMPARE = (  # (label, function of (club totals, league matches played) -> value or None, format)
    ('Kills a match', lambda t, n: t['kills']/n if n else None, '{:.1f}'),
    ('Damage a minute', lambda t, n: 60*STARTERS*t['damage']/t['seconds'] if t['seconds'] else None, '{:.0f}'),
    ('Healing a minute', lambda t, n: 60*STARTERS*t['healing']/t['seconds'] if t['seconds'] else None, '{:.0f}'),
    ('K:D', lambda t, n: t['kills']/t['deaths'] if t['deaths'] else (float(t['kills']) if n else None), '{:.2f}'),
    ('Hit %', lambda t, n: 100*t['hits']/t['shots'] if t['shots'] else None, '{:.0f}'),
    ('Blocks a match', lambda t, n: t['blocked']/n if n else None, '{:.0f}'),
)


def compact(fx, season):
    r = fx['result']
    return dict(s=season, d=fx['matchday'], l=fx['left'], r=fx['right'], w=r['winner'], cup=bool(fx.get('cup')),
                sd=bool((fx.get('cup') or {}).get('decider')), p=list(r.get('points', r['survivors'])))


def archive(career, season):
    """At close_season: keep this season's played results (league and cup) for form and head-to-head."""
    career.data.setdefault('results', []).extend(compact(fx, season) for fx in career.fixtures if fx['result'])


def results(career, club_id):
    """Every known result of the club, oldest first: dict(season, day, opp, outcome 'W'/'D'/'L', score, cup, sd)."""
    rows = list(career.data.get('results', []))
    if career.phase == 'season':
        rows += [compact(fx, career.data['season']) for fx in career.fixtures if fx['result']]
    out = []
    for x in sorted(rows, key=lambda x: (x['s'], x['d'], x['sd'])):
        if club_id not in (x['l'], x['r']): continue
        side = 0 if x['l'] == club_id else 1
        outcome = 'D' if x['w'] is None else ('W' if x['w'] == side else 'L')
        out.append(dict(season=x['s'], day=x['d'], opp=x['r'] if side == 0 else x['l'], outcome=outcome,
                        score=f'{x["p"][side]}-{x["p"][1-side]}', cup=x['cup'], sd=x['sd']))
    return out


def last_five(career, club_id):
    return results(career, club_id)[-5:]


def head_to_head(career, a, b):
    """(a wins, draws, b wins, the meetings oldest first)."""
    games = [g for g in results(career, a) if g['opp'] == b]
    return (sum(g['outcome'] == 'W' for g in games), sum(g['outcome'] == 'D' for g in games),
            sum(g['outcome'] == 'L' for g in games), games)


def next_opponent(career):
    """(fixture index, opponent club id) of your next unplayed match this season, or (None, None)."""
    if career.phase != 'season' or not career.control: return None, None
    ahead = [(fx['matchday'], i) for i, fx in enumerate(career.fixtures)
             if fx['result'] is None and fx['matchday'] >= career.matchday
             and career.control in (fx['left'], fx['right'])]
    if not ahead: return None, None
    i = min(ahead)[1]
    fx = career.fixtures[i]
    return i, fx['right'] if fx['left'] == career.control else fx['left']


def position(career, club_id):
    """(place, clubs in the league, league name) in the club's league table."""
    tier = career.tier_of(club_id)
    table = career.table(tier)
    place = next(k for k, row in enumerate(table, 1) if row['club'] == club_id)
    return place, len(table), career.league_name(tier)


def compare(career, club_id):
    """[(label, value or None, text)] for the club's league matches this season."""
    t = career.club_totals(career.data['season']).get(club_id)
    n = next((row['played'] for row in career.table(career.tier_of(club_id)) if row['club'] == club_id), 0)
    out = []
    for label, f, fmt in COMPARE:
        v = f(t, n) if t else None
        out.append((label, v, fmt.format(v) if v is not None else '--'))
    return out


def danger(career, club_id):
    """The club's most dangerous player this season: (id, class played most, contribution a minute) or None."""
    lines = career.data['stats'].get(str(career.data['season']), {})
    best = [(contribution(lines[cid]), cid) for cid in career.squad(club_id)
            if cid in lines and lines[cid].get('matches')]
    if not best: return None
    value, cid = max(best)
    return cid, main_class(lines[cid]), round(value, 1)


def makeup(career, club_id):
    """{class: starters playing it} for the club's starting five."""
    club = career.club(club_id)
    out = {}
    for cls in club.get('classes', [])[:STARTERS]: out[cls] = out.get(cls, 0)+1
    return out
