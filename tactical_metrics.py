"""Explicitly defined tactical measurements and backwards-compatible summaries."""


ROLE_SAMPLE = 12      # v0.31: role and crossfire checks every 12 ticks (0.1 s), weighted by that time
SHOT_RECENT = .5      # a fighter counts as firing at its last target for this long after a shot
WIDE = 45             # degrees between two teammates' lines onto one target that count as crossfire


def new_metrics():
    return dict(sampled_seconds=0., exposed_seconds=0., isolated_seconds=0., support_seconds=0.,
                reload_wait_seconds=0., reload_damage=0., isolated_deaths=0,
                regroups=0, reloads=0, covered_reloads=0,
                # v0.31 (step 3d): roles and crossfire. Recorded only; nothing here changes play.
                role_seconds=0., on_task_seconds=0., escort_distance_sum=0., escort_samples=0,
                crossfire_samples=0, crossfire_wide=0, crossfire_angle_sum=0.,
                # v0.32 (step 4a): personality. Counted only.
                switches=0, patient_holds=0, anchored_seconds=0., cornered_spells=0, panics=0,
                panic_bolts=0, panic_charges=0, panic_seconds=0., longest_anchor=0.)


def on_task(world, f, role):
    """Is the fighter doing what its role asks right now? Hold: inside its zone. Advance: at its line
    (within a tenth of the width) or past it. Flank: in its lane. Escort: within 1.5 x its spacing gap of
    its partner. Support: behind the front line with a visible ally in reach."""
    import roles as R
    if role in R.STICKY: return R.on_spot(world, f)
    if role == 'Escort':
        from tactics import escort_gap
        return (f.pos-f.partner.pos).length() <= 1.5*escort_gap(world, f)
    if role == 'Support': return R.support_miss(world, f, f.pos) <= R.IN_ZONE and not f.isolated
    return False


def crossfire_angle(world, f):
    """Widest angle (degrees, 0-180) between this fighter's line onto the enemy it is firing at and a
    teammate's line onto the same enemy; None if no teammate is firing at it too."""
    target = f.shot_target
    if target is None or not target.alive or world.time-f.shot_time > SHOT_RECENT: return None
    mine = target.pos-f.pos
    best = None
    for g in world.fighters:
        if g is f or g.team != f.team or not g.alive or g.shot_target is not target: continue
        if world.time-g.shot_time > SHOT_RECENT: continue
        theirs = target.pos-g.pos
        if not mine.length_squared() or not theirs.length_squared(): continue
        turn = abs(mine.angle_to(theirs)) % 360
        turn = min(turn, 360-turn)
        best = turn if best is None else max(best, turn)
    return best


def sample_roles(world, dt):
    from roles import active_role
    for f in world.fighters:
        if not f.alive or f.human: continue
        m = f.tactical
        role = active_role(f)
        if role != 'Free':
            m['role_seconds'] += dt
            m['on_task_seconds'] += dt*on_task(world, f, role)
            if role == 'Escort':
                m['escort_distance_sum'] += (f.pos-f.partner.pos).length()
                m['escort_samples'] += 1
        angle = crossfire_angle(world, f)
        if angle is not None:
            m['crossfire_samples'] += 1
            m['crossfire_angle_sum'] += angle
            m['crossfire_wide'] += angle >= WIDE


def accumulate(world, dt):
    if not world.settings.shooting: return
    for team in (0, 1): world.call_seconds[team][world.calls[team]] += dt
    if world.ticks % ROLE_SAMPLE == 0: sample_roles(world, dt*ROLE_SAMPLE)
    for f in world.fighters:
        if not f.alive: continue
        m = f.tactical
        f.intention_time[f.intention] = f.intention_time.get(f.intention, 0)+dt
        m['sampled_seconds'] += dt
        m['exposed_seconds'] += dt*bool(f.exposed)
        m['isolated_seconds'] += dt*bool(f.isolated)
        m['support_seconds'] += dt*(not f.human and f.intention == 'Cover teammate' and f.support_target is not None)
        m['reload_wait_seconds'] += dt*bool(f.reload_waiting and not f.human)
        m['anchored_seconds'] += dt*(f.state == 'anchored')
        f.anchor_stretch = f.anchor_stretch+dt if f.state == 'anchored' else 0
        if f.anchor_stretch > m['longest_anchor']: m['longest_anchor'] = f.anchor_stretch
        m['panic_seconds'] += dt*bool(f.desperate)
        if f.regroup_pending:
            f.regroup_contact = f.regroup_contact+dt if not f.isolated else 0
            if f.regroup_contact >= 1:
                m['regroups'] += 1
                f.regroup_pending, f.regroup_contact = False, 0


def comparison(rows):
    from collections import defaultdict
    groups = defaultdict(list)
    for r in rows:
        ctx = r['context']
        if 'tactical' not in ctx or 'orders' not in ctx: continue
        side, orders = ctx['team'], ctx['orders']
        label = ('Def', 'Bal', 'Agg')[orders['mentalities'][side]+1]+'/'+('Compact', 'Balanced', 'Wide')[orders['spacing'][side]]+'/'+('Solo', 'Balanced', 'Supportive')[orders['support'][side]]
        if any(change['t'] > 0 and change.get('instruction') != 'focus' for change in ctx.get('order_history', [])): label = 'Mixed instructions during run'
        groups[label].append(ctx['tactical'])
    if not groups: return []
    lines = ['BY TEAM INSTRUCTIONS (samples, not controlled experiments)',
             'Mentality / spacing / support   Obs Exposed% Isolated% ReloadDmg IsoDeaths Regroups']
    for label, observations in sorted(groups.items()):
        sums = {k: sum(m.get(k, 0) for m in observations) for k in new_metrics()}
        seconds = sums['sampled_seconds']
        exposed = f'{100*sums["exposed_seconds"]/seconds:.1f}' if seconds else '--'
        isolated = f'{100*sums["isolated_seconds"]/seconds:.1f}' if seconds else '--'
        lines.append(f'{label:30} {len(observations):4} {exposed:>8} {isolated:>9} {sums["reload_damage"]:9.0f} {sums["isolated_deaths"]:9.0f} {sums["regroups"]:8.0f}')
    return lines


def summary(rows):
    measured = [r for r in rows if 'tactical' in r['context']]
    if not measured: return ['No tactical measurements in these records (available from v0.15.0).']
    total = new_metrics()
    for r in measured:
        for k in total: total[k] += r['context']['tactical'].get(k, 0)
    seconds = total['sampled_seconds']
    def rate(value, denominator): return f'{100*value/denominator:.1f}%' if denominator else '--'
    return [f'Measured observations: {len(measured)} / {len(rows)} (older records are not treated as zero).',
            f'Exposed time: {rate(total["exposed_seconds"], seconds)} | Isolated time: {rate(total["isolated_seconds"], seconds)}',
            f'Damage taken during reload: {total["reload_damage"]:.0f} | Isolated deaths: {total["isolated_deaths"]:.0f}',
            f'Regroups completed: {total["regroups"]:.0f} | Covering teammates: {total["support_seconds"]:.1f} fighter-seconds',
            f'Covered reload starts: {rate(total["covered_reloads"], total["reloads"])} of {total["reloads"]:.0f} reloads | Reload staggering: {total["reload_wait_seconds"]:.1f}s',
            'Exposure: enemy within 760 with terrain sightline. Isolation: no visible ally within 350.',
            'Durations use 0.35s perception samples; facing, ammunition and intervening bodies are not exposure filters.',
            'Regroup success: previously isolated regrouping fighter spends 1s within visible ally range.',
            'Reload damage and isolation at death are measured at impact. Covered starts have no enemy sightline.',
            'Compare the same map, seed, lineup and engine version; these metrics do not establish causation.']


# ---- v0.31 (step 3d): role and team-call tables ----

ROLE_ORDER = ('Free', 'Hold', 'Advance', 'Flank', 'Escort', 'Support')
CALL_ORDER = ('Push', 'Hold', 'Fall back')


def pct(value, denominator):
    return f'{100*value/denominator:.0f}%' if denominator else '--'


def role_table(rows):
    """One line per assigned role: time on task, combat rates and crossfire. v0.31+ records only."""
    measured = [r for r in rows if 'role' in r['context'] and 'role_seconds' in r['context'].get('tactical', {})]
    if not measured: return ['BY ROLE', 'No role measurements in these records (available from v0.31.0).']
    lines = ['BY ROLE (assigned role; an Escort whose partner is down plays Free and is not timed)',
             'Role       Obs  Alive min OnTask  K/min Dmg/min Death%  EscortGap  Xfire>=45  AvgAngle']
    for role in ROLE_ORDER:
        data = [r for r in measured if r['context']['role'] == role]
        if not data: continue
        t = {k: sum(r['context']['tactical'].get(k, 0) for r in data) for k in new_metrics()}
        seconds = sum(r['seconds'] for r in data)
        gap = f'{t["escort_distance_sum"]/t["escort_samples"]:.0f}' if t['escort_samples'] else '--'
        angle = f'{t["crossfire_angle_sum"]/t["crossfire_samples"]:.0f}' if t['crossfire_samples'] else '--'
        rate = lambda key: f'{60*sum(r[key] for r in data)/seconds:.2f}' if seconds else '--'
        lines.append(f'{role:9} {len(data):4} {seconds/60:10.1f} {pct(t["on_task_seconds"], t["role_seconds"]) if role != "Free" else "  n/a":>6} '
                     f'{rate("kills"):>6} {rate("damage"):>7} {pct(sum(r["died"] for r in data), len(data)):>6} '
                     f'{gap:>10} {pct(t["crossfire_wide"], t["crossfire_samples"]):>10} {angle:>9}')
    lines += ['OnTask: Hold in its zone, Advance at or past its line (within 10% of the width), Flank in its lane,',
              'Escort within 1.5x its spacing gap of its partner, Support behind the front with an ally in reach.',
              'Xfire>=45: of the moments two teammates fired at one enemy, the share with lines 45+ degrees apart.']
    return lines


def call_table(rows):
    """Team call by call, one record per team per match, Auto teams only. v0.31+ records only."""
    teams = {}
    for r in rows:
        ctx = r['context']
        if 'call_seconds' in ctx: teams[(r['run'], ctx['team'])] = ctx
    if not teams: return ['BY TEAM CALL', 'No team-call measurements in these records (available from v0.31.0).']
    auto = [c for c in teams.values() if c.get('call_mode') == 1]
    lines = ['BY TEAM CALL (teams with the call on Auto; one record per team per match)',
             f'Team-matches: {len(auto)} on Auto, {len(teams)-len(auto)} with the call Off.']
    if not auto: return lines
    total = sum(sum(c['call_seconds'].values()) for c in auto)
    lines.append('Call       Time share  Team minutes  Own fighters lost  Lost per minute')
    for call in CALL_ORDER:
        seconds = sum(c['call_seconds'].get(call, 0) for c in auto)
        lost = sum(c['call_losses'].get(call, 0) for c in auto)
        per = f'{60*lost/seconds:.2f}' if seconds else '--'
        lines.append(f'{call:10} {pct(seconds, total):>10} {seconds/60:13.1f} {lost:18} {per:>16}')
    lines.append(f'Call changes per match: {sum(c["call_changes"] for c in auto)/len(auto):.1f}')
    lines.append('Fall back is called when already behind, so more losses under it does not mean it causes them.')
    return lines


# ---- v0.32 (step 4a/4c): personality tables ----

TRAIT_BANDS = (('low', 1, 39), ('mid', 40, 69), ('high', 70, 99))
PANIC_BANDS = (('under 35', 1, 34), ('35-49', 35, 49), ('50+', 50, 99))   # only under 50 can panic


def trait_value(attributes, trait):
    """The roster value (1-99) behind a personality trait; steadiness is discipline and composure."""
    if trait == 'steadiness':
        return (attributes.get('discipline', 50)+attributes.get('composure', 50))/2
    return attributes.get(trait, 50)


def personality_table(rows):
    """Style by trait band, and panic by steadiness band. v0.32+ records with personality on only."""
    measured = [r for r in rows if r['context'].get('personality') and 'switches' in r['context'].get('tactical', {})
                and 'source_attributes' in r['context']]
    if not measured: return ['BY PERSONALITY', 'No personality measurements in these records (available from v0.32.0).']
    lines = ['BY PERSONALITY (roster value bands: low 1-39, mid 40-69, high 70-99; steadiness = discipline + composure)',
             'Trait      Band   Obs  Alive min  K/min Dmg/min Death%  Engage Withdraw Anchored  Switch/min  Patient/min']
    for trait in ('aggression', 'patience', 'steadiness'):
        for band, low, high in TRAIT_BANDS:
            data = [r for r in measured if low <= trait_value(r['context']['source_attributes'], trait) < high+1]
            if not data: continue
            t = {k: sum(r['context']['tactical'].get(k, 0) for r in data) for k in new_metrics()}
            seconds = sum(r['seconds'] for r in data)
            sampled = t['sampled_seconds']
            intent = lambda name: sum(r['context'].get('intention_time', {}).get(name, 0) for r in data)
            rate = lambda value: f'{60*value/seconds:.2f}' if seconds else '--'
            lines.append(f'{trait.capitalize():10} {band:5} {len(data):4} {seconds/60:10.1f} {rate(sum(r["kills"] for r in data)):>6} '
                         f'{rate(sum(r["damage"] for r in data)):>7} {pct(sum(r["died"] for r in data), len(data)):>6} '
                         f'{pct(intent("Engage"), sampled):>7} {pct(intent("Withdraw"), sampled):>8} '
                         f'{pct(t["anchored_seconds"], sampled):>8} {rate(t["switches"]):>11} {rate(t["patient_holds"]):>12}')
    lines += ['Engage / Withdraw / Anchored: share of alive time. Switch/min: changes of plan. Patient/min: times a',
              'patient fighter kept its plan when an average one would have changed it.', '',
              'PANIC (cornered: under 20% health with an enemy within 600; one roll per cornered spell)',
              'Steadiness  Obs  Cornered  Panics  Panic%  Bolts  Charges  Died after panic  Died, cornered calm']
    for band, low, high in PANIC_BANDS:
        data = [r for r in measured if low <= trait_value(r['context']['source_attributes'], 'steadiness') < high+1]
        if not data: continue
        t = {k: sum(r['context']['tactical'].get(k, 0) for r in data) for k in new_metrics()}
        panicked = [r for r in data if r['context']['tactical'].get('panics')]
        calm = [r for r in data if r['context']['tactical'].get('cornered_spells') and not r['context']['tactical'].get('panics')]
        lines.append(f'{band:10} {len(data):4} {t["cornered_spells"]:9} {t["panics"]:7} {pct(t["panics"], t["cornered_spells"]):>7} '
                     f'{t["panic_bolts"]:6} {t["panic_charges"]:8} {pct(sum(r["died"] for r in panicked), len(panicked)):>17} '
                     f'{pct(sum(r["died"] for r in calm), len(calm)):>20}')
    lines += ['Only steadiness under 50 can panic (chance up to 40% per cornered spell). Aggression 50+ charges, others bolt.',
              'Died columns: share of those fighters who died in the match; cornered fighters die often either way.']
    return lines
