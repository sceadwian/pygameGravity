"""Fixed arena layouts. Each leaves the two spawn walls clear."""
from pygame import Vector2 as V

MAPS = (
    ('Crossroads', ((280, 195, 65), (280, 505, 65), (530, 350, 80), (780, 195, 65), (780, 505, 65))),
    ('Twin Moons', ((390, 220, 120), (670, 480, 120))),
    ('Slalom', ((260, 210, 75), (260, 510, 50), (530, 140, 60), (530, 560, 60),
                (800, 190, 50), (800, 490, 75))),
    ('Debris Field', ((240, 150, 38), (240, 350, 48), (240, 550, 38),
                      (430, 245, 46), (430, 455, 46), (630, 245, 46), (630, 455, 46),
                      (820, 150, 38), (820, 350, 48), (820, 550, 38))),
    ('Expanse', ((420, 280, 100), (420, 1120, 100), (820, 650, 120),
                 (1300, 750, 120), (1700, 280, 100), (1700, 1120, 100))),
)

def rect(x, y, w, h):
    return ((x, y), (x+w, y), (x+w, y+h), (x, y+h))


# Each polygon is one connected, destructible piece. The open spaces are wide
# enough for body collisions, imperfect landings, and routes around either end.
POLYGONS = {
    5: (
        # v0.20: wall strips halved again, 22 -> 11 units, so rifle fire can breach them.
        ((250, 180), (470, 180), (470, 191), (261, 191), (261, 410), (250, 410)),
        ((810, 520), (590, 520), (590, 509), (799, 509), (799, 290), (810, 290)),
        rect(490, 345, 80, 11)),
    6: (rect(230, 90, 50, 340), rect(505, 270, 50, 340), rect(780, 90, 50, 340)),
    7: (
        ((235, 180), (425, 180), (425, 191), (246, 191), (246, 509),
         (425, 509), (425, 520), (235, 520)),
        ((825, 180), (635, 180), (635, 191), (814, 191), (814, 509),
         (635, 509), (635, 520), (825, 520)),
        rect(495, 110, 70, 80), rect(495, 510, 70, 80)),
    8: (rect(240, 160, 160, 45), rect(550, 160, 270, 45),
        rect(240, 495, 270, 45), rect(660, 495, 160, 45),
        rect(505, 295, 50, 110)),
    9: (
        ((260, 190), (390, 130), (480, 195), (450, 280), (350, 300), (270, 260)),
        ((800, 510), (670, 570), (580, 505), (610, 420), (710, 400), (790, 440)),
        ((270, 510), (320, 395), (410, 420), (440, 530), (360, 565)),
        ((790, 190), (740, 305), (650, 280), (620, 170), (700, 135))),
}


def bounds(points):
    import math
    center = V((min(p[0] for p in points)+max(p[0] for p in points))/2,
               (min(p[1] for p in points)+max(p[1] for p in points))/2)
    radius = math.ceil(max((V(p)-center).length() for p in points))+2
    return center.x, center.y, radius


MAPS += tuple((name, tuple(bounds(p) for p in POLYGONS[i])) for i, name in
              enumerate(('Bastion', 'Switchback', 'Harbour', 'Crossfire', 'Shatterbelt'), 5))
MAP_SIZES = ((1060, 700),)*4 + ((2120, 1400),) + ((1060, 700),)*5
MAP_DESCRIPTIONS = (
    'Balanced islands and open crossings.', 'Two large moons; long arcs around cover.',
    'Staggered islands reward accurate landings.', 'Small anchors and exposed transitions.',
    'Double dimensions; longer travel and commitments.',
    'Opposing L walls with sheltered inner corners.',
    'Broad staggered corridors; choose a way around.',
    'Roomy open bays for regrouping and reloads.',
    'Broken partitions, firing gaps, two long lanes.',
    'Angular islands with uneven faces and open flanks.',
)


def make_map(index):
    name, islands = MAPS[index]
    return name, [(V(x, y), radius) for x, y, radius in islands]
