"""Bounded two-push-off lookahead. No midflight steering or guaranteed landings."""
from pygame import Vector2 as V
from terrain import key
from tactics import destination_score, threat_positions
from rifle import clear_line


def surface_normal(world, point):
    distances = [(abs(point.x-11), V(1, 0)), (abs(point.x-world.width+11), V(-1, 0)),
                 (abs(point.y-11), V(0, 1)), (abs(point.y-world.height+11), V(0, -1))]
    distance, normal = min(distances, key=lambda pair: pair[0])
    if distance < 2: return normal
    for center, radius in world.islands:
        rock = world.damaged_terrain.get(key(center, radius))
        if rock and (point-center).length() < radius+15 and rock.overlap(point, 14):
            n = V(rock.overlap(point-V(1, 0), 14)-rock.overlap(point+V(1, 0), 14),
                  rock.overlap(point-V(0, 1), 14)-rock.overlap(point+V(0, 1), 14))
            if n.length_squared(): return n.normalize()
        elif not rock and abs((point-center).length()-radius-11) < 2: return (point-center).normalize()
    return None


def choose_route(world, f, candidates):
    best = max(candidates, key=lambda c: c[0])
    route = [best[2].copy()]
    if f.intention not in ('Reload safely', 'Withdraw', 'Regroup', 'Reposition', 'Cover teammate'): return best, route
    shortlist = sorted(candidates, key=lambda c: c[0], reverse=True)[:3]
    longest = max(candidates, key=lambda c: c[3])
    if all(longest is not c for c in shortlist): shortlist.append(longest)
    chosen_score = best[0]
    threats = threat_positions(world, f)
    for candidate in shortlist:
        score, heading, anchor, distance = candidate
        normal = surface_normal(world, anchor)
        if normal is None or distance < 30: continue
        transit = sum(clear_line(world, f.pos.lerp(anchor, .5), p) for p in threats)*25
        for angle in (-72, -48, -24, 0, 24, 48, 72):
            end, second_distance = world.ray_surface(anchor+normal*2, normal.rotate(angle))
            if second_distance < 45 or (end-f.pos).length() < 80: continue
            future = destination_score(world, f, end, distance+second_distance)
            if future is None: continue
            combined = .3*score+.7*future-transit-30
            if combined > chosen_score+35:
                chosen_score, best, route = combined, candidate, [anchor.copy(), end.copy()]
    return best, route
