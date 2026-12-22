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

# Team colours (v0.23): every saved team picks one of these. The first ten were kept clear of the violet
# interface accent, amber (manual play, warnings) and the class colours; v1.3.0 adds fourteen more for a
# 32-club league, where some neighbours (Violet / Magenta, Pearl / Ice, Peach / Sand) are cousins.
PALETTE = (('Cyan', (70, 223, 222)), ('Coral', (255, 140, 99)), ('Lime', (166, 226, 74)),
           ('Sky', (96, 160, 255)), ('Rose', (255, 108, 164)), ('Gold', (250, 210, 80)),
           ('Teal', (38, 186, 160)), ('Magenta', (226, 100, 236)), ('Red', (240, 72, 72)),
           ('Ice', (190, 220, 255)),
           # v1.3.0 (user-approved swatches 2026-12-17): six more bright colours, then a deep set that leaves
           # the neon look for variety (the dark outline keeps them visible on the arena).
           ('Orange', (255, 128, 30)), ('Mint', (150, 255, 205)), ('Peach', (255, 200, 160)),
           ('Bubblegum', (255, 170, 225)), ('Violet', (168, 92, 255)), ('Pearl', (242, 242, 236)),
           ('Navy', (44, 66, 160)), ('Forest', (40, 128, 70)), ('Maroon', (146, 34, 58)), ('Plum', (118, 52, 136)),
           ('Bronze', (184, 122, 58)), ('Olive', (112, 142, 30)), ('Steel', (122, 140, 166)),
           ('Sand', (206, 184, 132)))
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
PATTERNS = ('stripe', 'split', 'chevron', 'band', 'dots', 'plain', 'cross', 'ring', 'quarters', 'twin', 'cap', 'spot')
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


def distance(a, b):
    return sum((x-y)**2 for x, y in zip(color_of(a), color_of(b)))**.5


def default_away(color, trim=None):
    """v1.3.0: the away colour of a team that has not picked one: its trim when that is a team colour clear
    of the main one, else the team colour farthest from the main one."""
    color = color if color in PALETTE_NAMES else SIDE_DEFAULTS[0]
    if trim in PALETTE_NAMES and not clash(color, trim): return trim
    return max(PALETTE_NAMES, key=lambda n: distance(color, n))


def away_of(team):
    """The away colour of a preset or club dict: its own 'away' when valid and clear of its colour, else the default."""
    team = team or {}
    color = team.get('color') if team.get('color') in PALETTE_NAMES else SIDE_DEFAULTS[0]
    away = team.get('away')
    return away if away in PALETTE_NAMES and not clash(color, away) else default_away(color, team.get('trim'))


def match_colors(presets):
    """Colour names for (left, right). The left team keeps its colour; if the right team's colour is too
    close, it wears its away colour (v1.3.0), and only if that clashes too the first palette colour that does
    not (Coral or Cyan first)."""
    names = [(p or {}).get('color') or SIDE_DEFAULTS[side] for side, p in enumerate(presets)]
    names = [n if n in PALETTE_NAMES else SIDE_DEFAULTS[side] for side, n in enumerate(names)]
    if clash(names[0], names[1]):
        away = away_of(dict(presets[1] or {}, color=names[1]))
        if not clash(names[0], away):
            names[1] = away
        else:
            order = ['Coral', 'Cyan']+[n for n in PALETTE_NAMES if n not in SIDE_DEFAULTS]
            names[1] = next(n for n in order if not clash(names[0], n))
    return names


def set_match_colors(presets):
    names = match_colors(presets)
    TEAMS[:] = [color_of(n) for n in names]
    TEAM_NAMES[:] = [n.upper() for n in names]
    TEAM_KITS[:] = match_kits(presets, names)
    return names
