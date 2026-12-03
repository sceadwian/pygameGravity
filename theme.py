"""Visual theme (v0.21 UI makeover): one place for colours, fonts and spacing.

Dark sci-fi look with more colour and depth: layered navy surfaces, a violet accent for
interface controls (kept apart from the team colours), amber for warnings and manual play.
"""

# Logical layout size. Screens are laid out in these coordinates and drawn at the window's
# real resolution by paint.Painter, so a maximised window stays sharp.
LOGICAL = (1440, 860)

# Surfaces, darkest to lightest.
BG = (7, 11, 20)
BG_TOP = (13, 20, 36)          # top of the background gradient
SURFACE = (15, 23, 37)         # panels
RAISED = (22, 33, 51)          # buttons, rows, inputs
HOVER = (31, 46, 70)
PRESSED = (17, 26, 41)
SHADOW = (3, 6, 12)
BORDER = (40, 57, 83)
BORDER_HI = (70, 94, 130)

# Text.
INK = (228, 236, 246)
MUTED = (130, 148, 173)
FAINT = (78, 95, 120)
DARK_INK = (10, 14, 24)        # text on bright fills

# Interface accents (not team colours).
ACCENT = (146, 128, 255)       # violet: focus, active controls, primary buttons
ACCENT_SOFT = (52, 44, 98)
AMBER = (255, 199, 92)         # warnings, manual play, messages
GOOD = (96, 228, 160)
DANGER = (255, 92, 112)
DANGER_SOFT = (92, 30, 44)

# Team colours (v0.23): every saved team picks one of these. Kept clear of the violet interface
# accent, amber (manual play, warnings) and the class colours as far as ten colours allow.
PALETTE = (('Cyan', (70, 223, 222)), ('Coral', (255, 140, 99)), ('Lime', (166, 226, 74)),
           ('Sky', (96, 160, 255)), ('Rose', (255, 108, 164)), ('Gold', (250, 210, 80)),
           ('Teal', (38, 186, 160)), ('Magenta', (226, 100, 236)), ('Red', (240, 72, 72)),
           ('Ice', (190, 220, 255)))
PALETTE_NAMES = tuple(name for name, _ in PALETTE)
SIDE_DEFAULTS = ('Cyan', 'Coral')   # random drafts and teams without a colour
CLASH_DISTANCE = 110                # colours closer than this are too alike to face each other

# Live colours of the two sides in the current match. Lists changed in place by
# set_match_colors(), so modules that imported them see the update.
TEAMS = [(70, 223, 222), (255, 140, 99)]
TEAM_NAMES = ['CYAN', 'CORAL']

# Team kits (v0.26): besides its colour, a saved team picks a trim colour and a helmet pattern.
# 'Dark' is a darker shade of the team colour (the look before v0.26). PATTERNS matches
# fighter_art.PATTERNS. A trim too close to the team colour would vanish, so it is refused.
TRIMS = (('Dark', None), ('White', (238, 242, 248)), ('Black', (20, 24, 32)))+PALETTE
TRIM_NAMES = tuple(name for name, _ in TRIMS)
PATTERNS = ('stripe', 'split', 'chevron', 'band', 'dots', 'plain')
DEFAULT_TRIM, DEFAULT_PATTERN = 'Dark', 'stripe'
TRIM_CLASH = 90
TEAM_KITS = [(DEFAULT_TRIM, DEFAULT_PATTERN), (DEFAULT_TRIM, DEFAULT_PATTERN)]   # live (trim, pattern) per side

# Fonts: Bahnschrift for headings and controls, Consolas for numbers and aligned tables.
FONTS = {'head': ('bahnschrift', 'segoeuisemibold', 'segoeui', 'arial'),
         'mono': ('consolas', 'couriernew')}

RADIUS = 7


def mix(a, b, t):
    """Blend two colours; t=0 gives a, t=1 gives b."""
    return tuple(int(x+(y-x)*t) for x, y in zip(a, b))


def dim(color, factor):
    return tuple(int(c*factor) for c in color)


def color_of(name):
    return dict(PALETTE).get(name) or dict(PALETTE)['Cyan']


def clash(a, b):
    return a == b or sum((x-y)**2 for x, y in zip(color_of(a), color_of(b)))**.5 < CLASH_DISTANCE


def trim_rgb(name):
    """RGB of a trim name; None for 'Dark' (fighter_art then shades the team colour)."""
    return dict(TRIMS).get(name)


def trim_clash(color_name, trim_name):
    rgb = trim_rgb(trim_name)
    return rgb is not None and sum((x-y)**2 for x, y in zip(color_of(color_name), rgb))**.5 < TRIM_CLASH


def match_kits(presets, names):
    """(trim, pattern) for each side. A side moved to another colour by the clash rule keeps its
    trim and pattern; only a trim that would vanish on the new colour falls back to Dark."""
    kits = []
    for p, name in zip(presets, names):
        trim, pattern = (p or {}).get('trim'), (p or {}).get('pattern')
        trim = trim if trim in TRIM_NAMES and not trim_clash(name, trim) else DEFAULT_TRIM
        kits.append((trim, pattern if pattern in PATTERNS else DEFAULT_PATTERN))
    return kits


def match_colors(presets):
    """Colour names for (left, right). The left team keeps its colour; if the right team's
    colour is too close, it switches to the first palette colour that is not (Coral or Cyan first)."""
    names = [(p or {}).get('color') or SIDE_DEFAULTS[side] for side, p in enumerate(presets)]
    names = [n if n in PALETTE_NAMES else SIDE_DEFAULTS[side] for side, n in enumerate(names)]
    if clash(names[0], names[1]):
        order = ['Coral', 'Cyan']+[n for n in PALETTE_NAMES if n not in SIDE_DEFAULTS]
        names[1] = next(n for n in order if not clash(names[0], n))
    return names


def set_match_colors(presets):
    names = match_colors(presets)
    TEAMS[:] = [color_of(n) for n in names]
    TEAM_NAMES[:] = [n.upper() for n in names]
    TEAM_KITS[:] = match_kits(presets, names)
    return names
