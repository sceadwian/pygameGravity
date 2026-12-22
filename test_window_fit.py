"""v0.48: the window fits the screen (Windows display scaling no longer pushes it past the edges)."""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
import unittest
import pygame as pg
import window_fit as W


class WindowFitTests(unittest.TestCase):
    def test_fitted_size_keeps_proportions_and_fits(self):
        self.assertEqual(W.fitted_size((2560, 1440)), W.LOGICAL)                 # big screens: as before
        self.assertEqual(W.fitted_size((1920, 1080)), W.LOGICAL)
        for desktop in ((1366, 768), (1280, 720), (1536, 864), (1280, 800)):
            w, h = W.fitted_size(desktop)
            self.assertLessEqual(w, desktop[0]*W.WIDTH_SHARE)
            self.assertLessEqual(h, desktop[1]*W.HEIGHT_SHARE)
            self.assertAlmostEqual(w/h, W.LOGICAL[0]/W.LOGICAL[1], delta=.01)
        self.assertEqual(W.fitted_size((300, 200)), W.SMALLEST)

    def test_window_opens_and_toggles(self):
        pg.display.init()
        self.addCleanup(pg.display.quit)
        screen = W.open_window(pg, smoke=True)
        self.assertEqual(screen.get_size(), W.LOGICAL)
        screen = W.open_window(pg)
        self.assertTrue(screen.get_width() <= W.LOGICAL[0])


if __name__ == '__main__': unittest.main()
