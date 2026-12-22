"""Match report (v0.36, Stage 5d): one report per match, built from a Series' recorded rounds.

A report is plain JSON-safe data, so a tournament keeps it with each fixture. It has the match
result, and for every round: how it was decided, substitutions made before it, team calls and
order changes, key moments (eliminations, first blood, multi-kills, the Core changing hands) and
each fighter's line. The match part adds totals and each player's line over all rounds.
Nothing here touches a simulation; it only reads what the series recorded.
"""
from arena_maps import MAPS
from core_mode import LABELS as MODE_LABELS, OPENS_AT
from match_series import LABELS as FORMAT_LABELS, THREE

SCHEMA = 1
MULTI_KILL = 4.0      # seconds between one fighter's eliminations that make a multi-kill
MAX_MOMENTS = 16


def how_decided(result):
    """A short phrase for a round's result line."""
    if 'TAKES THE CORE' in result: return 'Took the Core'
    if 'CORE TIME' in result: return 'More Core time at the limit'
    if 'CORE LEVEL' in result: return 'Core level at the limit'
    if 'TIME' in result: return 'Time limit'
    if 'DOUBLE' in result: return 'Double elimination'
    return 'Elimination'


def team_names(series):
    """Preset names; two random sides are told apart by their side."""
    return [(t or {}).get('name') or ('Left random draft', 'Right random draft')[side]
            for side, t in enumerate(series.start_teams)]


def substitutions(previous, current, lines_before, lines_now):
    """Slot by slot: who came off and who came on between two rounds, per side."""
    out = []
    for side in (0, 1):
        for slot, (was, now) in enumerate(zip(previous[side], current[side])):
            if was == now: continue
            out.append(dict(side=side, slot=slot, off=lines_before.get(was, was), on=lines_now.get(now, now)))
    return out


def moments(rd, names, teams):
    """Key moments of one round, in time order."""
    out = []
    alive = [5, 5]
    last_kill = {}
    streak = {}
    first = True
    for k in rd.get('kills', ()):
        killer, victim = names.get(k['killer'], k['killer']), names.get(k['victim'], k['victim'])
        if k.get('friendly'):          # v0.39: caught in a teammate's (or its own) grenade blast
            alive[k['team']] -= 1
            text = f'{victim} caught in ' + ('own blast' if k['killer'] == k['victim'] else f"{killer}'s blast")
            out.append(dict(t=k['t'], side=None, kind='kill', text=text+f'  /  {alive[0]} v {alive[1]}'))
            continue
        alive[1-k['team']] -= 1
        streak[k['killer']] = streak.get(k['killer'], 0)+1 if k['t']-last_kill.get(k['killer'], -99) <= MULTI_KILL else 1
        last_kill[k['killer']] = k['t']
        # v0.40 blade kills, v0.41 arc kills, v0.42 slug kills
        text = f'{killer} ' + ('cuts down' if k.get('blade') else 'shocks down' if k.get('arc')
                               else 'flattens' if k.get('slug') else 'downs') + f' {victim}'
        if first: text = 'First blood: '+text
        first = False
        if streak[k['killer']] == 2: text += '  (double)'
        elif streak[k['killer']] >= 3: text += f'  ({streak[k["killer"]]} in a row)'
        text += f'  /  {alive[0]} v {alive[1]}'
        out.append(dict(t=k['t'], side=k['team'], kind='kill', text=text))
    core = rd.get('core_history') or ()
    if rd.get('mode') == 'core' or core:
        if rd['time'] >= OPENS_AT: out.append(dict(t=OPENS_AT, side=None, kind='core', text='The Core opens'))
        held = False
        for c in core:
            h = c['holder']
            if h is None and not held: continue    # nobody had it yet: nothing was left
            held = h is not None
            if h in (0, 1): text, side = f'{teams[h]} hold the Core', h
            elif h == 'contested': text, side = 'Core contested', None
            else: text, side = 'Core left empty', None
            out.append(dict(t=c['t'], side=side, kind='core', text=text))
    out.sort(key=lambda m: m['t'])
    if len(out) > MAX_MOMENTS:   # keep every elimination; thin out Core changes first
        kills = [m for m in out if m['kind'] == 'kill']
        rest = [m for m in out if m['kind'] != 'kill'][:max(0, MAX_MOMENTS-len(kills))]
        out = sorted(kills+rest, key=lambda m: m['t'])
    if rd['winner'] is not None:
        out.append(dict(t=rd['time'], side=rd['winner'], kind='end',
                        text=f'{teams[rd["winner"]]} win the round: {how_decided(rd["result"]).lower()}'))
    else:
        out.append(dict(t=rd['time'], side=None, kind='end', text='Round drawn: '+how_decided(rd['result']).lower()))
    return out


def best_line(players):
    if not players: return ''
    p = max(players, key=lambda p: p['damage']+50*p['kills']+.5*p['healing']+.5*p['blocked'])
    extra = f' / healed {p["healing"]:.0f}' if p['healing'] >= 50 else (f' / blocked {p["blocked"]:.0f}' if p['blocked'] >= 50 else '')
    return f'{p["name"]}  {p["kills"]}K / {p["damage"]:.0f} dmg{extra}'


def build(series, version=''):
    """The report of a series so far (all its recorded rounds)."""
    names = {}
    for rd in series.rounds:
        for side in (0, 1):
            for f in rd['fighters'][side]: names[f['id']] = f['name']
    rounds = []
    for i, rd in enumerate(series.rounds):
        lines_now = {f['id']: f['name'] for s in (0, 1) for f in rd['fighters'][s]}
        subs = []
        if i:
            prev = series.rounds[i-1]
            lines_before = {f['id']: f['name'] for s in (0, 1) for f in prev['fighters'][s]}
            subs = substitutions(prev['lineups'], rd['lineups'], lines_before, lines_now)
        info = dict(rd, mode=series.mode)
        rounds.append(dict(
            round=rd['round'], result=rd['result'], how=how_decided(rd['result']), time=rd['time'],
            winner=rd['winner'], points=rd['points'], survivors=rd['survivors'], core=rd.get('core', [0, 0]),
            subs=subs, calls=[dict(t=round(c['t'], 1), side=c['team'], call=c['call'], reason=c['reason'])
                              for c in rd.get('calls', ())][:30],
            orders=[dict(t=round(o['t'], 1), side=o['team'], instruction=o['instruction'], value=o['value'])
                    for o in rd.get('orders', ())][:30],
            moments=moments(info, names, team_names(series)), fighters=rd['fighters']))
    players = [series.players(s) for s in (0, 1)]
    over = series.over()
    return dict(
        schema=SCHEMA, version=version, id=series.id, teams=team_names(series),
        colors=[(t or {}).get('color') for t in series.start_teams],
        mode=series.mode, mode_label=MODE_LABELS.get(series.mode, series.mode),
        format=series.format, format_label=FORMAT_LABELS[series.format],
        map=MAPS[series.map_index][0], seed=series.seed, played=len(series.rounds), total=series.total,
        finished=over, winner=series.winner() if over else None,
        points=series.points() if series.format == THREE else None,
        rounds=rounds, totals=[series.totals(s) for s in (0, 1)], players=players,
        best=[best_line(p) for p in players])


def headline(report):
    """'Iron Line win 7 : 3 on survivor points' style title."""
    names = report['teams']
    if not report['finished']: return f'After round {report["played"]} of {report["total"]}'
    w = report['winner']
    if report['points'] is not None:
        a, b = report['points']
        if w is None: return f'Draw  /  {a} : {b} on survivor points'
        ours, theirs = (a, b) if w == 0 else (b, a)          # the winner's score first
        return f'{names[w]} win {ours} : {theirs} on survivor points'
    rd = report['rounds'][0]
    return f'{names[w]} win  /  {rd["how"].lower()}' if w is not None else 'Draw  /  '+rd['how'].lower()
