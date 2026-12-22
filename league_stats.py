"""v0.66: league and tournament statistics as tables (no drawing here; league_stats_ui draws them).

A player line is a dict of totals as career.add_stats keeps them (kills, deaths, damage, taken, healing, blocked,
shots, hits, saves, seconds, rounds, survived, matches, won, drawn, lost, classes). The table rows the screens
show are built from {player id: line} plus who the player is and which club they played for."""
from career import STAT_KEYS, contribution, main_class

RESULTS = ('matches', 'won', 'drawn', 'lost')


def empty_line():
    return dict({k: 0 for k in STAT_KEYS}, matches=0, won=0, drawn=0, lost=0, classes={})


def add_line(total, line, outcome=None):
    """Add one match line (match_series player_stats shape) or another totals line into `total`."""
    for k in STAT_KEYS: total[k] = round(total.get(k, 0)+line.get(k, 0), 1)
    if outcome is None:
        for k in RESULTS: total[k] += line.get(k, 0)
    else:
        total['matches'] += 1
        total[outcome] += 1
    for cls, n in (line.get('classes') or {}).items(): total['classes'][cls] = total['classes'].get(cls, 0)+n
    return total


def per_min(value, seconds):
    return 60*value/seconds if seconds else None


def ratio(a, b):
    return a/b if b else None


# Player columns: key, label, width (right edge spacing), value(t) for sorting, text(value).
def _kd(t):
    return t['kills']/t['deaths'] if t['deaths'] else (float(t['kills']) if t['matches'] else None)


PLAYER_COLUMNS = (
    ('matches', 'M', lambda t: t['matches'], '{:.0f}'),
    ('winpct', 'Win%', lambda t: ratio(100*t['won'], t['matches']), '{:.0f}'),
    ('kills', 'K', lambda t: t['kills'], '{:.0f}'),
    ('deaths', 'D', lambda t: t['deaths'], '{:.0f}'),
    ('kd', 'K:D', _kd, '{:.2f}'),
    ('damage', 'Dmg', lambda t: t['damage'], '{:,.0f}'),
    ('dmgmin', 'Dmg/m', lambda t: per_min(t['damage'], t['seconds']), '{:.1f}'),
    ('takenmin', 'Tkn/m', lambda t: per_min(t['taken'], t['seconds']), '{:.1f}'),
    ('healmin', 'Heal/m', lambda t: per_min(t['healing'], t['seconds']), '{:.1f}'),
    ('blockmin', 'Blk/m', lambda t: per_min(t['blocked'], t['seconds']), '{:.1f}'),
    ('hitpct', 'Hit%', lambda t: ratio(100*t['hits'], t['shots']), '{:.0f}'),
    ('survpct', 'Surv%', lambda t: ratio(100*t['survived'], t['rounds']), '{:.0f}'),
    ('rwpct', 'RndW%', lambda t: ratio(100*t.get('rwon', 0), t.get('rcount', 0)), '{:.0f}'),     # v0.67
    ('saves', 'Saves', lambda t: t['saves'], '{:.0f}'),
    ('minutes', 'Min', lambda t: t['seconds']/60, '{:.0f}'),
    ('score', 'Pts/m', lambda t: contribution(t) if t['seconds'] else None, '{:.0f}'),
)

CLUB_COLUMNS = (
    ('played', 'P', lambda t: t['played'], '{:.0f}'),
    ('won', 'W', lambda t: t['won'], '{:.0f}'),
    ('drawn', 'D', lambda t: t['drawn'], '{:.0f}'),
    ('lost', 'L', lambda t: t['lost'], '{:.0f}'),
    ('kills', 'Kills', lambda t: t['kills'], '{:.0f}'),
    ('deaths', 'Deaths', lambda t: t['deaths'], '{:.0f}'),
    ('kd', 'K:D', lambda t: ratio(t['kills'], t['deaths']) if t['deaths'] else (float(t['kills']) if t['played'] else None), '{:.2f}'),
    ('damage', 'Dmg', lambda t: t['damage'], '{:,.0f}'),
    ('dmgmatch', 'Dmg/M', lambda t: ratio(t['damage'], t['played']), '{:,.0f}'),
    ('taken', 'Taken', lambda t: t['taken'], '{:,.0f}'),
    ('healing', 'Heal', lambda t: t['healing'], '{:,.0f}'),
    ('healmatch', 'Heal/M', lambda t: ratio(t['healing'], t['played']), '{:,.0f}'),
    ('blocked', 'Blk', lambda t: t['blocked'], '{:,.0f}'),
    ('saves', 'Saves', lambda t: t['saves'], '{:.0f}'),
    ('hitpct', 'Hit%', lambda t: ratio(100*t['hits'], t['shots']), '{:.0f}'),
)

# Leaders: label, key, value(t), text, needs a minimum of matches (rates only).
LEADERS = (
    ('Kills', lambda t: t['kills'], '{:.0f}', False),
    ('Damage', lambda t: t['damage'], '{:,.0f}', False),
    ('Damage a minute', lambda t: per_min(t['damage'], t['seconds']), '{:.1f}', True),
    ('K:D', _kd, '{:.2f}', True),
    ('Healing', lambda t: t['healing'], '{:,.0f}', False),
    ('Shield blocking', lambda t: t['blocked'], '{:,.0f}', False),
    ('Heal saves', lambda t: t['saves'], '{:.0f}', False),
    ('Survival %', lambda t: ratio(100*t['survived'], t['rounds']), '{:.0f}', True),
)


def cell(columns, key, t):
    """(sort value, text) for one column of one line."""
    col = next(c for c in columns if c[0] == key)
    v = col[2](t)
    return v, ('--' if v is None else col[3].format(v))


def sort_rows(rows, columns, key, descending=True):
    """Rows (dicts with 't' and 'name') sorted by a column; rows without a value go last, ties by name."""
    if key == 'name': return sorted(rows, key=lambda r: r['name'].casefold(), reverse=not descending)
    if key == 'club': return sorted(rows, key=lambda r: (r['club_name'].casefold(), r['name'].casefold()), reverse=not descending)
    col = next(c for c in columns if c[0] == key)
    have = [r for r in rows if col[2](r['t']) is not None]
    none = [r for r in rows if col[2](r['t']) is None]
    have.sort(key=lambda r: r['name'].casefold())
    have.sort(key=lambda r: col[2](r['t']), reverse=descending)
    return have+sorted(none, key=lambda r: r['name'].casefold())


def leaders(rows, n=5):
    """([(label, [(row, text)])] for every LEADERS entry, floor): rates (per minute, K:D, survival) need half the
    most matches anyone played; ties go to more matches, then the name."""
    most = max((r['t']['matches'] for r in rows), default=0)
    floor = max(1, (most+1)//2)
    out = []
    for label, value, fmt, rate in LEADERS:
        pool = [r for r in rows if r['t']['matches'] and (not rate or r['t']['matches'] >= floor) and value(r['t']) is not None]
        pool.sort(key=lambda r: r['name'].casefold())
        pool.sort(key=lambda r: (value(r['t']), r['t']['matches']), reverse=True)
        out.append((label, [(r, fmt.format(value(r['t']))) for r in pool[:n]]))
    return out, floor


def club_line(lines, record=None):
    """A club's totals: its players' lines added up, with P/W/D/L from `record` (dict played, won, drawn, lost)."""
    t = empty_line()
    for line in lines: add_line(t, line)
    rec = record or {}
    t.update(played=rec.get('played', 0), won=rec.get('won', 0), drawn=rec.get('drawn', 0), lost=rec.get('lost', 0))
    return t


def main_cls(t):
    return main_class(t)
