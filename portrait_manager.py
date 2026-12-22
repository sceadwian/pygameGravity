"""Career portraits. The ID is the filename; the manifest is an offline inventory."""
from functools import lru_cache
from pathlib import Path

import pygame as pg


IMAGES = Path(__file__).resolve().parent / 'portraits' / 'images'


def _silhouette():
    tile = pg.Surface((256, 256), pg.SRCALPHA)
    tile.fill((40, 52, 73))
    pg.draw.circle(tile, (133, 153, 180), (128, 99), 59)
    pg.draw.ellipse(tile, (133, 153, 180), (20, 170, 216, 176))
    return tile


@lru_cache(maxsize=32)
def _source(character_id):
    if character_id and all(c.isalnum() or c in '_-' for c in character_id):
        try:
            return pg.image.load(str(IMAGES / f'{character_id}.png')).convert_alpha()
        except (OSError, pg.error):
            pass
    return _silhouette()


@lru_cache(maxsize=64)
def _tile(character_id, size, radius):
    source = _source(character_id)
    width, height = size
    dest = source.get_rect().fit((0, 0, width, height))
    dest.size = max(1, dest.w), max(1, dest.h)
    tile = pg.Surface(size, pg.SRCALPHA)
    scaled = pg.transform.smoothscale(source, dest.size)
    tile.blit(scaled, dest)
    # Continue the backdrop and shirt into the tall frame without cropping ears or hair.
    if dest.top:
        tile.fill(scaled.get_at((0, 0)), (0, 0, width, dest.top))
    if height > dest.bottom:
        hem = scaled.subsurface((0, dest.h-1, dest.w, 1))
        tile.blit(pg.transform.scale(hem, (dest.w, height-dest.bottom)), dest.bottomleft)
    mask = pg.Surface(size, pg.SRCALPHA)
    pg.draw.rect(mask, 'white', mask.get_rect(), border_radius=radius)
    tile.blit(mask, (0, 0), special_flags=pg.BLEND_RGBA_MULT)
    return tile


def fit_label(canvas, name, size, room):
    if canvas.text_width(name, size, 'head') <= room:
        return name
    while name and canvas.text_width(name+'…', size, 'head') > room:
        name = name[:-1]
    return name+'…'


def portrait_label(canvas, cid, name, x, y, side, right, size, color, gap=6):
    """Draw a face and a vertically centered name within a fixed column."""
    draw_portrait(canvas, cid, pg.Rect(x, y-side//2, side, side), min(7, side//5))
    x += side+gap
    canvas.text(fit_label(canvas, name, size, right-x), (x, y), size, color, 'head', 'midleft')


def draw_portrait(canvas, character_id, frame, radius=8):
    """Scale from the source directly to the current window's pixel size."""
    box = canvas.box(frame)
    canvas.surface.blit(_tile(character_id, box.size, canvas.px(radius)), box)
