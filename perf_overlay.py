"""Small hardware-performance readout drawn in the screen corner (v0.20). F3 hides or shows it.

Numbers are smoothed over about half a second: frames per second, milliseconds spent on the
simulation, on drawing, and on scaling the picture to the window, process CPU use (100% = one
core), and the render size versus the window size. (v0.21: drawn at native resolution now.) A scale above 1.0 meant the 1440x860 picture was
stretched to fit the window, which is why a maximised window looks softer.
"""
import os
import time


class PerfMeter:
    def __init__(self):
        self.visible = True
        self.sections = {}
        self.totals = {}
        self.frames = 0
        self.steps = 0
        self.window_start = time.perf_counter()
        self.cpu_start = self._cpu()
        self.shown = dict(fps=0, sim=0, draw=0, scale=0, cpu=0, steps=0)

    @staticmethod
    def _cpu():
        t = os.times()
        return t.user+t.system

    def start(self, name):
        self.sections[name] = time.perf_counter()

    def stop(self, name):
        began = self.sections.pop(name, None)
        if began is not None:
            self.totals[name] = self.totals.get(name, 0)+time.perf_counter()-began

    def frame(self, steps=0):
        self.frames += 1
        self.steps += steps
        now = time.perf_counter()
        span = now-self.window_start
        if span < .5: return
        cpu = self._cpu()
        self.shown = dict(fps=self.frames/span, steps=self.steps/self.frames,
                          sim=1000*self.totals.get('sim', 0)/self.frames,
                          draw=1000*self.totals.get('draw', 0)/self.frames,
                          scale=1000*self.totals.get('scale', 0)/self.frames,
                          cpu=100*(cpu-self.cpu_start)/span)
        self.frames = self.steps = 0
        self.totals = {}
        self.window_start, self.cpu_start = now, cpu

    def draw(self, surface, font, scale=1.0, right=None, top=False):
        """Drawn straight onto the window at its own resolution (v0.21: the whole interface is
        painted at native resolution, so scale is the layout-to-window factor, 1.0 at 1440x860)."""
        if not self.visible: return
        if isinstance(scale, tuple):  # older callers passed the 1440x860 render size
            scale = min(surface.get_width()/scale[0], surface.get_height()/scale[1])
        s = self.shown
        w, h = surface.get_size()
        lines = [f'{s["fps"]:4.0f} fps  CPU {s["cpu"]:3.0f}%',
                 f'sim {s["sim"]:4.1f}  draw {s["draw"]:4.1f} ms  {s["steps"]:.1f} steps/frame',
                 f'window {w}x{h}  native x{scale:.2f}']
        # Right-aligned under the arena (its right edge is x=1086 of the layout), clear of the sidebar.
        if right is None: right = w*1086/1440
        y = 6 if top else h-4-len(lines)*14  # top: menu pages, whose bottom rows hold buttons
        for line in lines:
            image = font.render(line, True, (98, 118, 138))
            surface.blit(image, (right-image.get_width(), y))
            y += 14
