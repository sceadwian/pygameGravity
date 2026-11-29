"""Reproducible small-sample pacing check; prints JSON, never edits the roster."""
import json
from statistics import median
from simulation import World

results = []
for seed in range(42, 50):
    world = World(seed)
    while not world.round_over:
        world.step()
    deaths = [f.died_at for f in world.fighters if not f.alive]
    results.append({'seed': seed, 'first_death': round(min(deaths), 1) if deaths else None,
                    'duration': round(world.time, 1), 'result': world.result,
                    'deaths': len(deaths), 'shots': sum(f.shots for f in world.fighters),
                    'hits': sum(f.hits for f in world.fighters)})
print(json.dumps({'runs': results, 'median_first_death': median(r['first_death'] for r in results if r['first_death']),
                  'median_duration': median(r['duration'] for r in results)}, indent=2))
