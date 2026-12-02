"""Resolution-independent drawing (v0.21 UI makeover).

Screens keep their logical layout coordinates (1440x860 for the interface, world units inside
the arena). A Painter maps those coordinates onto the real window surface with a scale and an
origin, renders fonts at the scaled pixel size and scales line widths, so nothing is stretched
afterwards and text stays sharp at any window size. Shared components (buttons, panels, chips,
bars) live here too, so every screen gets the same look and hover feedback.
"""
import pygame as pg
import theme as T

_fonts = {}
_scaled = {}


def reset():
    """Forget cached fonts and scaled images (needed after pygame.quit() and a fresh init)."""
    _fonts.clear()
    _scaled.clear()


def font(family, px):
    """Cached font of a theme family at a real pixel size."""
    px = max(6, int(round(px)))
    key = (family, px)
    if key in _fonts:
        try:
            _fonts[key].get_height()   # raises if the font module was quit since it was made
        except pg.error:
            reset()
    if key not in _fonts:
        names = T.FONTS.get(family, (family,))
        path = next((pg.font.match_font(n) for n in names if pg.font.match_font(n)), None)
        _fonts[key] = pg.font.Font(path, px)
    return _fonts[key]


class Painter:
    def __init__(self, surface, scale=1.0, origin=(0, 0), mouse=None, pressed=False):
        self.surface = surface
        self.scale = scale
        self.origin = pg.Vector2(origin)
        self.mouse = mouse          # logical mouse position for hover states (None: no hover)
        self.pressed = pressed      # left button held

    width = T.LOGICAL[0]   # logical width of the layout this painter draws

    @classmethod
    def for_window(cls, surface, logical=T.LOGICAL, grow=False):
        """Fit the logical layout inside the window, centred, keeping its proportions.
        grow=True (match screen, v0.22): on windows wider than 1440:860 the logical width grows
        instead of leaving side margins, so the layout can use the extra room."""
        w, h = surface.get_size()
        lw, lh = logical
        if grow: lw = max(lw, lh*w/h)
        scale = min(w/lw, h/lh)
        origin = ((w-lw*scale)/2, (h-lh*scale)/2)
        painter = cls(surface, scale, origin)
        painter.width = lw
        return painter

    def sub(self, scale, origin):
        """A painter for a nested coordinate system, e.g. world units inside the arena."""
        return Painter(self.surface, self.scale*scale, self.at(origin),
                       None if self.mouse is None else (pg.Vector2(self.mouse)-pg.Vector2(origin))/scale,
                       self.pressed)

    # --- coordinate helpers -------------------------------------------------
    def at(self, p):
        return pg.Vector2(self.origin.x+p[0]*self.scale, self.origin.y+p[1]*self.scale)

    def to_logical(self, screen_pos):
        return (pg.Vector2(screen_pos)-self.origin)/self.scale

    def px(self, length, minimum=1):
        return max(minimum, int(round(length*self.scale)))

    def box(self, rect):
        r = pg.Rect(rect)
        a = self.at(r.topleft)
        return pg.Rect(round(a.x), round(a.y), max(1, round(r.width*self.scale)), max(1, round(r.height*self.scale)))

    # --- primitives (logical coordinates) -----------------------------------
    def fill(self, color):
        self.surface.fill(color)

    def rect(self, color, rect, width=0, border_radius=0):
        pg.draw.rect(self.surface, color, self.box(rect), self.px(width) if width else 0,
                     border_radius=self.px(border_radius, 0) if border_radius else 0)

    def circle(self, color, center, radius, width=0):
        pg.draw.circle(self.surface, color, self.at(center), max(1, radius*self.scale),
                       self.px(width) if width else 0)

    def line(self, color, start, end, width=1):
        pg.draw.line(self.surface, color, self.at(start), self.at(end), self.px(width))

    def lines(self, color, closed, points, width=1):
        pg.draw.lines(self.surface, color, closed, [self.at(p) for p in points], self.px(width))

    def polygon(self, color, points, width=0):
        pg.draw.polygon(self.surface, color, [self.at(p) for p in points], self.px(width) if width else 0)

    def set_clip(self, rect):
        self.surface.set_clip(None if rect is None else self.box(rect))

    def blit(self, image, pos):
        """Draw an image given in logical units, scaled smoothly (cached per size)."""
        w, h = image.get_size()
        size = (max(1, round(w*self.scale)), max(1, round(h*self.scale)))
        if size == (w, h):
            self.surface.blit(image, self.at(pos))
            return
        key = id(image)
        cached = _scaled.get(key)
        if cached is None or cached[0] is not image or cached[1] != size:
            cached = (image, size, pg.transform.smoothscale(image, size))
            _scaled[key] = cached
            if len(_scaled) > 256: _scaled.clear()
        self.surface.blit(cached[2], self.at(pos))

    def text(self, value, pos, size=16, color=T.INK, family='mono', anchor='topleft'):
        """Render text at a real pixel size; returns its logical width."""
        image = font(family, size*self.scale).render(str(value), True, color)
        rect = image.get_rect()
        setattr(rect, anchor, (round(self.at(pos).x), round(self.at(pos).y)))
        self.surface.blit(image, rect)
        return image.get_width()/self.scale

    def text_width(self, value, size=16, family='mono'):
        return font(family, size*self.scale).size(str(value))[0]/self.scale

    def hover(self, rect):
        return self.mouse is not None and pg.Rect(rect).collidepoint(self.mouse)

    # --- components ---------------------------------------------------------
    def background(self):
        """Vertical gradient behind everything, cached per window size."""
        w, h = self.surface.get_size()
        key = ('bg', w, h)
        if key not in _scaled:
            grad = pg.Surface((1, 64))
            for y in range(64):
                grad.set_at((0, y), T.mix(T.BG_TOP, T.BG, y/63))
            _scaled[key] = (None, (w, h), pg.transform.smoothscale(grad, (w, h)))
        self.surface.blit(_scaled[key][2], (0, 0))

    def panel(self, rect, title=None, color=T.SURFACE, border=T.BORDER, radius=10, title_color=T.MUTED):
        r = pg.Rect(rect)
        self.rect(T.SHADOW, r.move(0, 3), border_radius=radius)
        self.rect(color, r, border_radius=radius)
        self.rect(border, r, 1, border_radius=radius)
        # Thin highlight along the top edge gives the panel a little depth.
        self.line(T.mix(color, T.INK, .08), (r.x+radius, r.y+1), (r.right-radius, r.y+1))
        if title:
            self.text(title.upper(), (r.x+14, r.y+10), 12, title_color, 'head')

    def button(self, rect, label, variant='normal', active=False, size=15, align='left', enabled=True):
        """variant: normal / primary / danger / ghost. active marks a selected toggle."""
        r = pg.Rect(rect)
        hot = enabled and self.hover(r)
        down = hot and self.pressed
        fills = {'normal': T.RAISED, 'primary': T.ACCENT, 'danger': T.DANGER_SOFT, 'ghost': T.SURFACE}
        fill = fills.get(variant, T.RAISED)
        if active and variant == 'normal': fill = T.ACCENT_SOFT
        if hot: fill = T.mix(fill, T.INK, .10) if variant == 'primary' else T.mix(fill, T.HOVER, .75)
        if down: fill = T.mix(fill, T.BG, .35)
        border = T.ACCENT if (active or (hot and variant != 'primary')) else (T.mix(T.ACCENT, T.INK, .2) if variant == 'primary' else T.BORDER)
        if not down: self.rect(T.SHADOW, r.move(0, 2), border_radius=T.RADIUS)
        self.rect(fill, r.move(0, 1 if down else 0), border_radius=T.RADIUS)
        self.rect(border, r.move(0, 1 if down else 0), 1, border_radius=T.RADIUS)
        ink = T.DARK_INK if variant == 'primary' else (T.INK if enabled else T.FAINT)
        if variant == 'danger': ink = (255, 214, 220)
        y = r.centery+(1 if down else 0)
        if align == 'center':
            self.text(label, (r.centerx, y), size, ink, 'head', 'center')
        else:
            self.text(label, (r.x+14, y), size, ink, 'head', 'midleft')

    def chip(self, rect, label, color, filled=False, size=12):
        r = pg.Rect(rect)
        hot = self.hover(r)
        self.rect(T.mix(T.RAISED, color, .28 if filled or hot else .10), r, border_radius=r.height//2)
        self.rect(color, r, 1, border_radius=r.height//2)
        self.text(label, (r.centerx, r.centery), size, color, 'head', 'center')

    def bar(self, rect, ratio, color, back=T.RAISED):
        r = pg.Rect(rect)
        self.rect(back, r, border_radius=r.height//2)
        ratio = max(0, min(1, ratio))
        if ratio > 0:
            self.rect(color, (r.x, r.y, max(r.height, r.width*ratio), r.height), border_radius=r.height//2)

    def tooltip(self, value, pos, size=12):
        """Small dark label with a border, kept inside the layout's right edge."""
        w = self.text_width(value, size, 'head')+20
        r = pg.Rect(min(pos[0], self.width-w-8), pos[1], w, size+14)
        self.rect(T.SHADOW, r.move(0, 2), border_radius=6)
        self.rect(T.BG, r, border_radius=6)
        self.rect(T.BORDER_HI, r, 1, border_radius=6)
        self.text(value, (r.x+10, r.centery), size, T.INK, 'head', 'midleft')

    def input(self, rect, value, placeholder, focused):
        r = pg.Rect(rect)
        self.rect(T.PRESSED, r, border_radius=T.RADIUS)
        self.rect(T.ACCENT if focused else (T.BORDER_HI if self.hover(r) else T.BORDER), r, 1, border_radius=T.RADIUS)
        shown = (value+('|' if focused else '')) if value else placeholder
        self.text(shown, (r.x+12, r.centery), 14, T.INK if value else T.FAINT, 'mono', 'midleft')
