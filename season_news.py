"""v1.5.0: the season-end news page's facts, gathered from a career's history (no drawing here).

`news(career, season)` returns one closed season: every league's final table with who goes up and down, the
cup's places and best player, the season's awards, who retired and which free agents arrived, and a line about
the controlled club. Careers saved before v1.5.0 did not keep the newcomers of older seasons; those show as
unknown (None). v1.7.0 adds who renewed at the close (`renewed`) and which free agents had left the market when
that season started (`left`); both are None for seasons closed before it."""
from career import TIER_NAMES, LEAGUE_NAME, strength

CUP_PLACES = ('Winners', 'Runners-up', 'Third', 'Fourth')


def seasons(career):
    """The closed seasons, oldest first."""
    return [h['season'] for h in career.data['history']]


def _history(career, season):
    return next((h for h in career.data['history'] if h['season'] == season), None)


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def news(career, season):
    """The season's news as a dict, or None when that season has not closed."""
    h = _history(career, season)
    if h is None: return None
    tables = h.get('tables') or [h['table']]
    names = TIER_NAMES if len(tables) > 1 else (LEAGUE_NAME,)
    up, down = set(h.get('promoted', [])), set(h.get('relegated', []))
    leagues = []
    for t, table in enumerate(tables):
        rows = []
        for place, row in enumerate(table, 1):
            cid = row['club']
            rows.append(dict(club=cid, name=row.get('name') or career.name_of(cid), place=place,
                             points=row['points'], won=row['won'], drawn=row['drawn'], lost=row['lost'],
                             prize=row.get('prize', 0), move='up' if cid in up else ('down' if cid in down else None)))
        leagues.append(dict(name=names[t], rows=rows))
    awards = career.data.get('awards', {}).get(str(season), [])
    retired = h.get('retired')
    if retired is None: retired = sorted(cid for cid, r in career.retired.items() if r['season'] == season)
    gone = []
    for cid in retired:
        r = career.retired.get(cid, {})
        club = r.get('club')
        gone.append(dict(player=cid, name=career.people[cid].name if cid in career.people else cid, club=club,
                         club_name=career.name_of(club) if club else 'free agent', seasons=r.get('seasons', 0)))
    gone.sort(key=lambda g: (g['club'] != career.control, -g['seasons'], g['name']))
    new = h.get('newcomers')
    if new is None:
        latest = career.data.get('newcomers') or {}
        new = latest.get('players') if latest.get('season') == season else None
    if new is not None:
        new = sorted((cid for cid in new if cid in career.people),
                     key=lambda cid: (-strength(career.people[cid]), career.people[cid].name))
    kept = h.get('renewed')
    if kept is not None:
        kept = sorted((dict(player=cid, name=career.people[cid].name, club=club, club_name=career.name_of(club),
                            strength=strength(career.people[cid])) for cid, club in kept if cid in career.people),
                      key=lambda g: (g['club'] != career.control, -g['strength'], g['name']))
    left = h.get('leavers')
    if left is not None:
        left = sorted((cid for cid in left if cid in career.people),
                      key=lambda cid: (-strength(career.people[cid]), career.people[cid].name))
    return dict(season=season, leagues=leagues, cup=list(h.get('cup') or []),
                cup_mvp=next((a for a in awards if a['key'] == 'cup_mvp'), None),
                awards=[a for a in awards if a['key'] != 'cup_mvp'], retired=gone, newcomers=new,
                renewed=kept, left=left,
                yours=your_line(career, leagues, h))


def your_line(career, leagues, h):
    """One line about the controlled club's season, or ''."""
    mine = career.control
    if not mine: return ''
    for t, league in enumerate(leagues):
        row = next((r for r in league['rows'] if r['club'] == mine), None)
        if row is None: continue
        where = f' in {league["name"]}' if len(leagues) > 1 else ''
        line = f'{career.name_of(mine)} finished {ordinal(row["place"])} of {len(league["rows"])}{where}'
        line += f' and won {row["prize"]//1000}k.' if row['prize'] else '.'
        if row['move'] == 'up': line += f' Going up to {TIER_NAMES[t-1]}!'
        elif row['move'] == 'down': line += f' Going down to {TIER_NAMES[t+1]}.'
        cup = list(h.get('cup') or [])
        if mine in cup: line += f' Cup: {CUP_PLACES[cup.index(mine)].lower()}.'
        return line
    return ''
