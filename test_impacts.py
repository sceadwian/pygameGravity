"""v0.62 impacts: a look per event kind, hard caps, the Effects Full / Light / Off setting and the screen
shake switch (off by default, user), both saved with the team presets; drawing only, never the match."""
import hashlib
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
from pygame import Vector2 as V
import impacts
from characters import load_roster
from simulation import World
from teams import TeamStore


def scene():
    """A world with one fighter at a known spot and the others far away."""
    w = World(seed=5, map_index=3)
    f = w.fighters[0]
    f.pos = V(400, 300)
    for g in w.fighters[1:]: g.pos = V(-5000, -5000)
    return w, f


class LookTests(unittest.TestCase):
    def test_every_event_kind_has_a_look(self):
        w, _ = scene()
        import audio
        for kind in audio.EVENT_SOUNDS:      # every kind the world emits
            e = impacts.Effects('full')
            e.add(w, kind, (400, 300), 1.0)
            if kind == 'flake': self.assertFalse(e.pieces or e.rings)    # rock flakes keep their own shards
            else: self.assertTrue(e.pieces or e.rings, kind)

    def test_hit_sprays_out_of_the_far_side(self):
        w, f = scene()
        e = impacts.Effects('full')
        e.add(w, 'hit', f.pos-V(11, 0), 1.0)      # shot from the left lands on the left of the body
        sparks = [p for p in e.pieces if p.kind == 'spark']
        self.assertTrue(sparks)
        self.assertTrue(all(p.vel.x > 0 for p in sparks))            # all heading right, away from the shot
        self.assertTrue(all(p.pos.x > f.pos.x for p in sparks))      # starting past the body

    def test_rock_chips_fly_out_of_the_crater(self):
        w, _ = scene()
        center, radius = w.islands[0]
        hit = V(center)+V(0, -radius)
        e = impacts.Effects('full')
        e.add(w, 'terrain', hit, 1.5)
        self.assertTrue(all(p.vel.y < 0 for p in e.pieces))          # up and away from the rock below

    def test_levels_and_caps(self):
        w, _ = scene()
        made = {}
        for level in impacts.LEVELS:
            e = impacts.Effects(level)
            for k in range(400):
                e.add(w, ('blast', 'hit', 'terrain', 'death')[k % 4], (100+k, 300), 2.0)
                self.assertLessEqual(len(e.pieces), impacts.MAX_PIECES[level])
                self.assertLessEqual(len(e.rings), impacts.MAX_RINGS[level])
            one = impacts.Effects(level)
            one.add(w, 'blast', (400, 300), 3)
            made[level] = len(one.pieces)
        self.assertEqual(made['off'], 0)
        self.assertGreater(made['full'], made['light'])
        self.assertGreater(made['light'], 0)

    def test_pieces_fade_out(self):
        w, _ = scene()
        e = impacts.Effects('full')
        e.add(w, 'death', (400, 300), 2)
        for _ in range(240): e.update(1/60)
        self.assertEqual((e.pieces, e.rings), ([], []))

    def test_screen_shake_is_off_by_default(self):
        w, _ = scene()
        e = impacts.Effects()
        e.add(w, 'blast', (400, 300), 3)
        self.assertEqual(e.offset(), V())
        s = impacts.Effects(shake=True)
        s.add(w, 'blast', (400, 300), 3)
        self.assertNotEqual(s.offset(), V())
        s.update(.4)
        self.assertEqual(s.offset(), V())                            # a short shake only

    def test_drawing_runs_and_never_changes_the_match(self):
        pg.init()
        screen = pg.Surface((1440, 860))
        from paint import Painter

        def run(with_effects):
            w = World(seed=11, random_classes='mixed')
            e = impacts.Effects('full', shake=True)
            canvas = Painter(screen)
            for _ in range(60*20):
                w.step()
                if with_effects:
                    for kind, pos, strength in w.events: e.add(w, kind, pos, strength)
                    e.update(1/120)
                    e.draw_rings(canvas, e.offset())
                    e.draw_pieces(canvas, V())
            return hashlib.sha256(json.dumps([(f.pos.x, f.pos.y, f.health, f.shots) for f in w.fighters]).encode()).hexdigest()
        self.assertEqual(run(False), run(True))


class SettingTests(unittest.TestCase):
    def test_settings_saved_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            store = TeamStore(path, load_roster())
            self.assertEqual((store.effects_level, store.screen_shake), ('full', False))
            store.set_effects(level='light')
            store.set_effects(shake=True)
            again = TeamStore(path, load_roster())
            self.assertEqual((again.effects_level, again.screen_shake), ('light', True))
            for bad in ('max', 1):
                with self.assertRaises(ValueError): store.set_effects(level=bad)
            with self.assertRaises(ValueError): store.set_effects(shake='yes')
            store.set_effects(level='full', shake=False)
            data = json.loads(path.read_text(encoding='utf-8'))
            self.assertNotIn('effects', data)                        # defaults read like before
            self.assertNotIn('screen_shake', data)
            with patch.object(store, '_write', side_effect=OSError('disk full')):
                with self.assertRaises(OSError): store.set_effects(level='off')
            self.assertEqual(store.effects_level, 'full')            # rolled back
            data['effects'] = 'ultra'
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertIn('Invalid effects', TeamStore(path, load_roster()).error)

    def test_menu_buttons(self):
        from menu import MainMenu
        pg.init()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'presets.json')
            for button, expected in ((menu.effects_button, ('effects', 'light')), (menu.shake_button, ('shake', True))):
                event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=button.center)
                self.assertEqual(menu.handle(event, button.center), expected)
            self.assertFalse(menu.effects_button.colliderect(menu.sound_button))
            self.assertFalse(menu.shake_button.colliderect(menu.effects_button))

    def test_level_cycle(self):
        self.assertEqual([impacts.next_level(x) for x in impacts.LEVELS], ['light', 'off', 'full'])
        self.assertEqual(impacts.next_level('weird'), 'full')


if __name__ == '__main__':
    unittest.main()
