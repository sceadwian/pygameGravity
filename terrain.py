"""Pixel-accurate localized damage; circular bounds never shrink or move."""
import math
import pygame as pg
from pygame import Vector2 as V


def circle_entry(start, end, center, radius):
    delta, offset = end-start, start-center
    a = delta.length_squared()
    if offset.length_squared() <= radius*radius: return 0.0
    if not a: return None
    b = offset.dot(delta)
    disc = b*b-a*(offset.length_squared()-radius*radius)
    if disc < 0: return None
    t = (-b-math.sqrt(disc))/a
    return t if 0 <= t <= 1 else None


BODY_MASKS = {}


def disc(radius):
    radius = int(radius)
    if radius not in BODY_MASKS:
        surface = pg.Surface((2*radius+1, 2*radius+1), pg.SRCALPHA)
        pg.draw.circle(surface, 'white', (radius, radius), radius)
        BODY_MASKS[radius] = pg.mask.from_surface(surface)
    return BODY_MASKS[radius]


class Rock:
    def __init__(self, center, radius):
        self.center, self.radius = center.copy(), radius
        self.origin = center-V(radius+1, radius+1)
        self.mask = pg.mask.Mask((int(2*radius+3),)*2)
        self.mask.draw(disc(radius), (1, 1))
        self.revision = 0
        self.surface = None
        self.cuts = []

    @classmethod
    def polygon(cls, center, radius, points):
        rock = cls(center, radius)
        surface = pg.Surface(rock.mask.get_size(), pg.SRCALPHA)
        pg.draw.polygon(surface, 'white', [V(p)-rock.origin for p in points])
        rock.mask = pg.mask.from_surface(surface)
        return rock

    def overlap(self, point, pad=0):
        p = point-self.origin
        if pad:
            return self.mask.overlap_area(disc(pad), (round(p.x-pad), round(p.y-pad)))
        x, y = math.floor(p.x), math.floor(p.y)
        w, h = self.mask.get_size()
        return 0 <= x < w and 0 <= y < h and self.mask.get_at((x, y))

    def ray(self, start, end, pad=0):
        entry = circle_entry(start, end, self.center, self.radius+pad+2)
        if entry is None: return None
        length = (end-start).length()
        if not length: return 0 if self.overlap(start, pad) else None
        direction = (end-start)/length
        distance = entry*length
        stop = min(length, distance+2*(self.radius+pad+3))
        sx, sy, dx, dy = start.x, start.y, direction.x, direction.y
        ox, oy = self.origin.x, self.origin.y
        if pad:
            touch, body = self.mask.overlap, disc(pad)
            while distance <= stop:
                if touch(body, (round(sx+dx*distance-ox-pad), round(sy+dy*distance-oy-pad))): return distance/length
                distance += .75
        else:
            while distance <= stop:
                if self.overlap(start+direction*distance, pad): return distance/length
                distance += .75
        return 1.0 if self.overlap(end, pad) else None

    def carve(self, point, radius=6):
        self.cuts.append([round(point.x, 3), round(point.y, 3), radius])
        p = point-self.origin
        before = self.mask.count()
        self.mask.erase(disc(radius), (round(p.x-radius), round(p.y-radius)))
        components = self.mask.connected_components()
        flakes = []
        if len(components) > 1:
            largest = max(components, key=lambda m: m.count())
            for component in components:
                if component is not largest:
                    flakes.append((self.origin+V(component.centroid()), component.count()))
            self.mask = largest
        self.revision += 1
        self.surface = None
        return before-self.mask.count(), flakes

    def resolve(self, point, pad):
        if not self.overlap(point, pad): return None
        n = V(self.overlap(point-V(1, 0), pad)-self.overlap(point+V(1, 0), pad),
              self.overlap(point-V(0, 1), pad)-self.overlap(point+V(0, 1), pad))
        if n.length_squared() == 0: n = point-self.center
        if n.length_squared() == 0: n = V(1, 0)
        n = n.normalize()
        for _ in range(int(4*self.radius+4*pad+20)):
            if not self.overlap(point, pad): break
            point += n*.5
        return n

    def draw_surface(self):
        if self.surface is None:
            self.surface = self.mask.to_surface(setcolor=(32, 46, 62, 255), unsetcolor=(0, 0, 0, 0))
            outline = self.mask.outline()
            if len(outline) > 2: pg.draw.lines(self.surface, (108, 119, 128), True, outline, 1)
        return self.surface


def key(center, radius): return (center.x, center.y, radius)


def first_hit(world, start, end, pad=0):
    best, index = None, None
    for i, (center, radius) in enumerate(world.islands):
        rock = world.damaged_terrain.get(key(center, radius))
        t = rock.ray(start, end, pad) if rock else circle_entry(start, end, center, radius+pad)
        if t is not None and (best is None or t < best): best, index = t, i
    return best, index
