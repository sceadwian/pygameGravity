"""v0.48: open a window that fits the screen, and stop Windows from enlarging it.

On a laptop with display scaling at 125% or 150%, Windows used to blow the fixed 1440x860 window up past
the screen edges (text and buttons near the edges were lost). Now the game tells Windows it handles
scaling itself (sharper text too), and opens the largest window with the game's proportions that fits the
screen, never larger than 1440x860. Everything is drawn through a Painter, so a smaller window simply
shows everything a little smaller. F11 switches full screen on and off.

Standard library only (ctypes); nothing here touches the simulation.
"""
import sys

LOGICAL = (1440, 860)
WIDTH_SHARE = .95     # of the screen's width, leaving a margin
HEIGHT_SHARE = .85    # of its height, leaving room for the taskbar and the title bar
SMALLEST = (640, 382)


def make_dpi_aware():
    """Tell Windows the game scales itself, so it is not bitmap-enlarged. Call before the window opens.
    Returns True if it took effect (always False away from Windows)."""
    if sys.platform != 'win32':
        return False
    import ctypes
    try:
        return ctypes.windll.shcore.SetProcessDpiAwareness(1) == 0     # system aware (Windows 8.1+)
    except (AttributeError, OSError):
        try:
            return bool(ctypes.windll.user32.SetProcessDPIAware())     # Vista and later
        except (AttributeError, OSError):
            return False


def fitted_size(desktop, logical=LOGICAL):
    """The largest window with the logical proportions that fits this screen size, capped at logical."""
    dw, dh = desktop
    scale = min(1.0, dw*WIDTH_SHARE/logical[0], dh*HEIGHT_SHARE/logical[1])
    return max(SMALLEST[0], int(logical[0]*scale)), max(SMALLEST[1], int(logical[1]*scale))


def open_window(pg, smoke=False):
    """The windowed display surface: fitted to the first screen (the full logical size in headless runs)."""
    if smoke:
        return pg.display.set_mode(LOGICAL, pg.RESIZABLE)
    sizes = pg.display.get_desktop_sizes()
    size = fitted_size(sizes[0]) if sizes else LOGICAL
    return pg.display.set_mode(size, pg.RESIZABLE)


def toggle_fullscreen(pg, smoke=False):
    """F11: full screen at the screen's own resolution, or back to the fitted window."""
    if pg.display.get_surface() is not None and pg.display.get_surface().get_flags() & pg.FULLSCREEN:
        return open_window(pg, smoke)
    return pg.display.set_mode((0, 0), pg.FULLSCREEN)
