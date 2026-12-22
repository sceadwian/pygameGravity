"""v1.2: the spotlight under the career league table (the user's idea, 2026-12-17).

Each matchday the space under a league of 8 shows one angle on the season's player stats, in a cycle that
repeats through the season: top rookies, hardest hitters, top healers, K:D, shield wall, last ones standing.
Data only (career_ui draws it). Before anything is played in a season it shows the last season's final numbers.

- Players count for the club whose line they are on (the club they last played for), and only clubs in the
  table being shown count; rookies are compared across both leagues.
- Rates (damage a minute, K:D, survival, points a minute) need at least half the matches of the busiest player
  in the pool, so one lucky match does not top the list; totals (healing, blocking) need none.
- Rookies: players with no stats in any earlier season of this career. Season 1 has no rookies (everyone is
  new), so the cycle skips them there."""
from career import contribution, main_class

THEMES = ('rookies', 'damage', 'healing', 'kd', 'blocking', 'survival')
SHOWN = 5
TABLE_ROOM = 8          # the hub has room for the spotlight under a table of up to 8 clubs


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def per_min(t, key):
    return 60*t[key]/t['seconds'] if t.get('seconds') else 0.0


def kd(t):
    return t['kills']/t['deaths'] if t['deaths'] else float(t['kills'])


def season_shown(career):
    """(season number, finished?) for the stats to show, or (None, None) when there are none yet."""
    season = career.data['season']
    now = career.data['stats'].get(str(season)) or {}
    if career.phase == 'season' and any(t.get('matches') for t in now.values()): return season, False
    if career.data['stats'].get(str(season-1)): return season-1, True
    return None, None


def cycle(career, season):
    """The themes in play for a season: rookies only once a career has an earlier season to compare with."""
    early = any(int(s) < season and d for s, d in career.data['stats'].items())
    return tuple(t for t in THEMES if t != 'rookies' or early)


def theme_now(career, season, finished):
    """One theme per matchday (by the matchday on show); a finished season picks by the season number."""
    themes = cycle(career, season)
    step = career.data['season'] if finished else career.matchday
    return themes[step % len(themes)], themes


def _floor(lines):
    most = max((t['matches'] for t in lines.values()), default=0)
    return max(1, (most+1)//2)


def build(career, clubs, scope):
    """The spotlight for the clubs in the table on show (ids) and its name (scope, e.g. 'League A'), or None.
    Returns dict(theme, title, unit, extra, note, rows=[dict(id, club, cls, value, text, extra)])."""
    season, finished = season_shown(career)
    if season is None: return None
    all_lines = {k: t for k, t in career.data['stats'][str(season)].items()
                 if k in career.people and t.get('matches') and career.club(t.get('club'))}
    pool = {k: t for k, t in all_lines.items() if t['club'] in clubs}
    theme, themes = theme_now(career, season, finished)
    for k in range(len(themes)):               # a theme with nobody to show gives way to the next one
        name = themes[(themes.index(theme)+k) % len(themes)]
        out = _theme(career, name, season, all_lines, pool, scope)
        if out and out['rows']:
            when = f'Season {season} final' if finished else f'Season {season} so far'
            out['note'] = f'Changes every matchday.  {when}, {out.pop("scope")}.'
            out['theme'] = name
            return out
    return None


def _rows(lines, value, text, extra, floor=1, keep=lambda v: True, tie=lambda t: 0):
    """Ranked rows, best first; `tie` (bigger first) splits equal values, then the player id."""
    ranked = sorted(((value(t), tie(t), k) for k, t in lines.items() if t['matches'] >= floor and keep(value(t))),
                    key=lambda p: (-p[0], -p[1], p[2]))
    return [dict(id=k, club=lines[k]['club'], cls=main_class(lines[k]), value=v, text=text(v), extra=extra(k, v))
            for v, _, k in ranked]


def _theme(career, name, season, all_lines, pool, scope):
    if name == 'rookies':
        early = {k for s, d in career.data['stats'].items() if int(s) < season for k in d}
        floor = _floor(all_lines)
        everyone = sorted((k for k, t in all_lines.items() if t['matches'] >= floor),
                          key=lambda k: (-contribution(all_lines[k]), k))
        place = {k: i+1 for i, k in enumerate(everyone)}
        new = {k: t for k, t in all_lines.items() if k not in early}
        rows = _rows(new, contribution, '{:.0f}'.format,
                     lambda k, v: f'{ordinal(place[k])} of {len(everyone)}' if k in place else '-', floor=2)
        return dict(title='Top rookies', unit='Points a minute', extra='Among everyone', rows=rows[:SHOWN],
                    scope=('both leagues' if career.tiers == 2 else 'all leagues') if career.tiers > 1 else scope)
    floor = _floor(pool)
    if name == 'damage':
        by_class = {}
        for t in pool.values():
            if t['matches'] >= floor: by_class.setdefault(main_class(t), []).append(per_min(t, 'damage'))
        def versus(k, v):
            same = by_class.get(main_class(pool[k])) or [v]
            mean = sum(same)/len(same)
            return f'{100*(v/mean-1):+.0f}%' if mean else '-'
        rows = _rows(pool, lambda t: per_min(t, 'damage'), '{:.0f}'.format, versus, floor)
        return dict(title='Hardest hitters', unit='Damage a minute', extra='vs own class', rows=rows[:SHOWN], scope=scope)
    if name == 'healing':
        rows = _rows(pool, lambda t: t['healing'], '{:,.0f}'.format, lambda k, v: f'{pool[k]["saves"]:.0f}',
                     keep=lambda v: v > 0)
        return dict(title='Top healers', unit='Healing', extra='Saves', rows=rows[:SHOWN], scope=scope)
    if name == 'kd':
        rows = _rows(pool, kd, '{:.2f}'.format, lambda k, v: f'{pool[k]["kills"]:.0f}-{pool[k]["deaths"]:.0f}', floor,
                     keep=lambda v: v > 0, tie=lambda t: t['kills']-t['deaths'])      # 6-0 before 6-1
        return dict(title='Deadliest', unit='K:D', extra='Kills-deaths', rows=rows[:SHOWN], scope=scope)
    if name == 'blocking':
        rows = _rows(pool, lambda t: t['blocked'], '{:,.0f}'.format, lambda k, v: f'{per_min(pool[k], "blocked"):.0f}/min',
                     keep=lambda v: v > 0)
        return dict(title='Shield wall', unit='Damage blocked', extra='A minute', rows=rows[:SHOWN], scope=scope)
    if name == 'survival':
        def rate(t): return 100*t['survived']/t['rounds'] if t.get('rounds') else 0.0
        rows = _rows(pool, rate, '{:.0f}%'.format, lambda k, v: f'{pool[k]["survived"]:.0f} of {pool[k]["rounds"]:.0f}',
                     floor, keep=lambda v: v > 0, tie=lambda t: t['rounds'])         # more rounds first
        return dict(title='Last ones standing', unit='Rounds survived', extra='Rounds', rows=rows[:SHOWN], scope=scope)
    return None
