"""Small hardware-performance readout drawn in the screen corner (v0.20). F3 hides or shows it.

Numbers are smoothed over about half a second: frames per second, milliseconds spent on the
simulation, on drawing, and on scaling the picture to the window, process CPU use (100% = one
core), and the render size versus the window size. A scale above 1.0 means the 1440x860 picture is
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

    def draw(self, surface, font, render_size):
        if not self.visible: return
        s = self.shown
        w, h = surface.get_size()
        scale = max(w/render_size[0], h/render_size[1])
        lines = [f'{s["fps"]:4.0f} fps  CPU {s["cpu"]:3.0f}%',
                 f'sim {s["sim"]:4.1f}  draw {s["draw"]:4.1f}  scale {s["scale"]:4.1f} ms',
                 f'{s["steps"]:.1f} steps/frame  {render_size[0]}x{render_size[1]} > {w}x{h} x{scale:.2f}']
        # Right-aligned under the arena (its right edge is x=1088 of the 1440 render), clear of the sidebar.
        right = w*1086/render_size[0]
        y = h-4-len(lines)*14
        for line in lines:
            image = font.render(line, True, (98, 118, 138))
            surface.blit(image, (right-image.get_width(), y))
            y += 14
