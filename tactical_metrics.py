"""Explicitly defined tactical measurements and backwards-compatible summaries."""


def new_metrics():
    return dict(sampled_seconds=0., exposed_seconds=0., isolated_seconds=0., support_seconds=0.,
                reload_wait_seconds=0., reload_damage=0., isolated_deaths=0,
                regroups=0, reloads=0, covered_reloads=0)


def accumulate(world, dt):
    if not world.settings.shooting: return
    for f in world.fighters:
        if not f.alive: continue
        m = f.tactical
        f.intention_time[f.intention] = f.intention_time.get(f.intention, 0)+dt
        m['sampled_seconds'] += dt
        m['exposed_seconds'] += dt*bool(f.exposed)
        m['isolated_seconds'] += dt*bool(f.isolated)
        m['support_seconds'] += dt*(not f.human and f.intention == 'Cover teammate' and f.support_target is not None)
        m['reload_wait_seconds'] += dt*bool(f.reload_waiting and not f.human)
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
        if any(change['t'] > 0 for change in ctx.get('order_history', [])): label = 'Mixed instructions during run'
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
