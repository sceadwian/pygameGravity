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
)


def make_map(index):
    name, islands = MAPS[index]
    return name, [(V(x, y), radius) for x, y, radius in islands]
