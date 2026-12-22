"""v0.67: season awards and the Hall of Fame (no drawing here; career_ui draws the ceremony and the Hall of Fame).

Awards are decided when a season closes (Career.close_season) from that season's player totals and kept in
career data['awards'][season] as plain dicts, so the Hall of Fame stays the same even if names or rules change:
    dict(key, title, player, name, club, club_name, value, text)
Honours only: an award changes no attribute, price or balance."""
from career import contribution, main_class

# key, title, how the value reads, value(totals), needs the matches floor, newcomers only
AWARDS = (
    ('player', 'Player of the Season', 'points a minute', lambda t: contribution(t), True, False),
    ('killer', 'Top Killer', 'kills', lambda t: t['kills'], False, False),
    ('healer', 'Best Healer', 'healing', lambda t: t['healing'], False, False),
    ('shield', 'Best Shield', 'damage blocked', lambda t: t['blocked'], False, False),
    ('newcomer', 'Best Newcomer', 'points a minute', lambda t: contribution(t), True, True),
)
TITLES = {key: title for key, title, *_ in AWARDS}
TITLES['cup_mvp'] = 'Cup MVP'                       # v0.68: best points a minute in the I Am'nt Cup
FORMAT = {'player': '{:.0f}', 'killer': '{:.0f}', 'healer': '{:,.0f}', 'shield': '{:,.0f}', 'newcomer': '{:.0f}',
          'cup_mvp': '{:.0f}'}


def matches_floor(lines):
    """Rates (points a minute) need at least half the most matches anyone played this season (as the Leaders)."""
    most = max((t['matches'] for t in lines.values()), default=0)
    return (most+1)//2


def winner(lines, value, floor=0, only=None):
    """(player id, value) of the best line, or None. Ties: more matches, then the lower id. Nothing counts at 0."""
    best = None
    for cid, t in lines.items():
        if only is not None and cid not in only: continue
        if t['matches'] < floor or not t.get('seconds'): continue
        v = value(t)
        if not v or v <= 0: continue
        key = (v, t['matches'], [-ord(ch) for ch in cid])
        if best is None or key > best[0]: best = (key, cid, v)
    return (best[1], best[2]) if best else None


def season_awards(career, season):
    """The awards for one closed season, in AWARDS order (an award nobody qualifies for is left out)."""
    lines = career.data['stats'].get(str(season), {})
    lines = {cid: t for cid, t in lines.items() if cid in career.people}
    floor = matches_floor(lines)
    earlier = {cid for s, totals in career.data['stats'].items() if int(s) < season for cid in totals}
    newcomers = set(lines)-earlier
    out = []
    for key, title, unit, value, needs_floor, new_only in AWARDS:
        won = winner(lines, value, floor if needs_floor else 0, newcomers if new_only else None)
        if won is None: continue
        cid, v = won
        club = lines[cid].get('club')
        out.append(dict(key=key, title=title, player=cid, name=career.people[cid].name, club=club,
                        club_name=career.name_of(club) if club else '', value=round(v, 1),
                        text=f'{FORMAT[key].format(v)} {unit}', cls=main_class(lines[cid]),
                        matches=lines[cid]['matches']))
    cup = {cid: t for cid, t in career.data.get('cup_stats', {}).get(str(season), {}).items() if cid in career.people}
    won = winner(cup, contribution, matches_floor(cup))           # v0.68: the cup's best player
    if won:
        cid, v = won
        club = cup[cid].get('club')
        out.append(dict(key='cup_mvp', title=TITLES['cup_mvp'], player=cid, name=career.people[cid].name, club=club,
                        club_name=career.name_of(club) if club else '', value=round(v, 1),
                        text=f'{v:.0f} points a minute', cls=main_class(cup[cid]), matches=cup[cid]['matches']))
    return out


def champions(career, season):
    """[(league name, club id, club name)] of the season's champions (one per league)."""
    from career import TIER_NAMES, LEAGUE_NAME
    h = next((h for h in career.data['history'] if h['season'] == season), None)
    if h is None: return []
    tables = h.get('tables') or [h['table']]
    names = TIER_NAMES if len(tables) > 1 else (LEAGUE_NAME,)          # v1.4: up to four leagues
    return [(names[k], t[0]['club'], t[0].get('name') or career.name_of(t[0]['club'])) for k, t in enumerate(tables) if t]


def cup_places(career, season):
    """The cup's places 1-4 (club ids) for a season, or []."""
    h = next((h for h in career.data['history'] if h['season'] == season), None)
    return list((h or {}).get('cup') or [])


def ceremony_cards(career, season):
    """The ceremony, card by card: the champions first, then the cup winners (v0.68), then each award."""
    from cup import CUP_NAME
    cards = [dict(key='champion', title=f'{league} champions', club=club, club_name=name, name=name, text='', player=None)
             for league, club, name in champions(career, season)]
    places = cup_places(career, season)
    if places:
        cards.append(dict(key='cup', title=f'{CUP_NAME} winners', club=places[0], club_name=career.name_of(places[0]),
                          name=career.name_of(places[0]), text='', player=None,
                          runners=[career.name_of(c) for c in places[1:]]))
    return cards+list(career.data['awards'].get(str(season), []))


def honours(career, character_id):
    """[(season, title)] of the awards the player has won, oldest first."""
    return [(int(s), a['title']) for s, got in sorted(career.data['awards'].items(), key=lambda kv: int(kv[0]))
            for a in got if a['player'] == character_id]


# All-time records: label, value(totals), text, rate (needs a floor)
RECORDS = (
    ('Most kills', lambda t: t['kills'], '{:.0f}'),
    ('Most damage', lambda t: t['damage'], '{:,.0f}'),
    ('Most healing', lambda t: t['healing'], '{:,.0f}'),
    ('Most blocked', lambda t: t['blocked'], '{:,.0f}'),
    ('Most heal saves', lambda t: t['saves'], '{:.0f}'),
    ('Most matches', lambda t: t['matches'], '{:.0f}'),
    ('Most rounds won', lambda t: t.get('rwon', 0), '{:.0f}'),
)


def records(career):
    """[(label, player id or club id, name, text, is_club)] of the all-time bests: player records over every season,
    plus the most awards (a player) and the most league titles (a club)."""
    lines = {cid: t for cid, t in career.season_lines('all').items() if cid in career.people}
    out = []
    for label, value, fmt in RECORDS:
        won = winner(lines, value)
        if won: out.append((label, won[0], career.people[won[0]].name, fmt.format(won[1]), False))
    count = {}
    for got in career.data['awards'].values():
        for a in got: count[a['player']] = count.get(a['player'], 0)+1
    if count:
        cid = max(sorted(count), key=lambda c: count[c])
        if cid in career.people:
            out.append(('Most awards', cid, career.people[cid].name, shared(count, cid), False))
    titles, cups = {}, {}
    for h in career.data['history']:
        titles[h['champion']] = titles.get(h['champion'], 0)+1
        if h.get('cup'): cups[h['cup'][0]] = cups.get(h['cup'][0], 0)+1
    if titles:
        club = max(sorted(titles), key=lambda c: titles[c])
        out.append(('Most titles', club, career.name_of(club), shared(titles, club), True))
    if cups:                                                       # v0.68
        club = max(sorted(cups), key=lambda c: cups[c])
        out.append(('Most cups', club, career.name_of(club), shared(cups, club), True))
    return out


def shared(counts, best):
    """The count as text, marked when others have as many (the name shown is the first of them)."""
    others = sum(n == counts[best] for n in counts.values())-1
    return f'{counts[best]}' + (f'  (+{others} shared)' if others else '')


def fame_rows(career):
    """Newest season first: dict(season, champions [(league, club, name)], awards {key: award})."""
    seasons = sorted({h['season'] for h in career.data['history']}, reverse=True)
    return [dict(season=s, champions=champions(career, s), cup=cup_places(career, s),
                 awards={a['key']: a for a in career.data['awards'].get(str(s), [])}) for s in seasons]


def legends(career):
    """v0.69: retired players with at least one award, most awards first: dict(player, name, club, season, seasons,
    awards [titles with seasons], kills, damage)."""
    won = {}
    for s, got in sorted(career.data['awards'].items(), key=lambda kv: int(kv[0])):
        for a in got: won.setdefault(a['player'], []).append(f'{a["title"]} (S{s})')
    out = []
    for cid, r in career.retired.items():
        if cid not in won or cid not in career.people: continue
        t = career.career_totals(cid) or {}
        out.append(dict(player=cid, name=career.people[cid].name, club=r.get('club'), season=r['season'],
                        seasons=r['seasons'], awards=won[cid], kills=t.get('kills', 0), damage=t.get('damage', 0)))
    return sorted(out, key=lambda g: (-len(g['awards']), -g['season'], g['name']))
