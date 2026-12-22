"""v0.49 sound: recipes, mixing rules (fake mixer), the saved volume, the menu button, and that sound never
changes a match. Nothing here makes a real sound."""
import hashlib
import json
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import pygame as pg
import audio
from characters import load_roster
from simulation import World
from teams import TeamStore, SOUND_DEFAULT

HERE = Path(__file__).parent


class FakeChannel:
    def __init__(self, log): self.log, self.vol = log, None
    def set_volume(self, left, right): self.vol = (left, right)
    def play(self, sound): self.log.append((sound.name, self.vol))


class FakeSound:
    def __init__(self, buffer): self.name, self.size = None, len(buffer)


class FakeMixer:
    def __init__(self, free=True):
        self.log, self.free, self.opened = [], free, None
    def get_init(self): return self.opened
    def quit(self): self.opened = None
    def init(self, freq, size, channels, buffer, allowedchanges=0): self.opened = (freq, size, channels)
    def set_num_channels(self, n): self.channels = n
    def Sound(self, buffer): return FakeSound(buffer)
    def find_channel(self): return FakeChannel(self.log) if self.free else None


class FakePg:
    def __init__(self, free=True): self.mixer = FakeMixer(free)


def fake_audio(free=True, volume=60):
    fake = FakePg(free)
    with patch.object(audio, 'recipes', lambda: {n: (audio._Wave(.01).tone(440), .5) for n in NAMES}):
        a = audio.Audio(fake, volume=volume)
    for name, sound in a.sounds.items(): sound.name = name
    return a, fake.mixer


NAMES = sorted(set(audio.EVENT_SOUNDS.values()) | set(audio.FIRE_SOUNDS.values())
               | {'whoosh', 'strike', 'slam', 'click', 'round_start', 'round_end', 'core'})


class AudioTests(unittest.TestCase):
    def test_every_sound_is_built_and_fits_16_bit(self):
        built = audio.recipes()
        self.assertEqual(sorted(built), NAMES)
        for name, (wave, level) in built.items():
            pcm = wave.pcm(level)
            self.assertEqual(len(pcm), 2*wave.n, name)
            peak = max(abs(v) for v in pcm)
            self.assertGreater(peak, 1000, name)
            self.assertLessEqual(peak, 32767*level+1, name)
            self.assertLess(wave.n/audio.RATE, 1.6, name)        # short sounds only (v0.60 fades up to 1.5 s)

    def test_picked_sounds_keep_the_lows_soft(self):
        # v0.60: the user found deep bass hard on the ears; the sounds picked from samples keep it low.
        import math
        built = audio.recipes()
        k = 1-math.exp(-2*math.pi*120/audio.RATE)
        for name in ('rifle', 'sniper', 'sling', 'launcher', 'blast', 'death'):
            y = lo = total = 0.0
            for v in built[name][0].data:
                y += k*(v-y)
                lo += y*y
                total += v*v
            self.assertLess(lo/total, .3, name)

    def test_every_world_event_kind_has_a_sound(self):
        kinds = set()
        for path in HERE.glob('*.py'):
            if path.name.startswith('test_'): continue
            kinds |= set(re.findall(r"emit\('([a-z_]+)'", path.read_text(encoding='utf-8')))
        self.assertTrue(kinds)
        self.assertEqual(kinds-set(audio.EVENT_SOUNDS), set())

    def test_mixing_pan_volume_mute_and_rate_limit(self):
        a, mixer = fake_audio()
        self.assertTrue(a.ok)
        self.assertEqual((mixer.opened, mixer.channels), ((audio.RATE, -16, 2), audio.CHANNELS))
        self.assertTrue(a.play('hit', 1.0, 0.0))
        self.assertFalse(a.play('hit', 1.0, 0.0))                 # the same sound again at once: dropped
        self.assertTrue(a.play('blast', 1.0, 1.0))
        (_, left_side), (_, right_side) = mixer.log
        self.assertGreater(left_side[0], left_side[1])            # far left: louder in the left ear
        self.assertGreater(right_side[1], right_side[0])
        a.last.clear()
        a.toggle_mute()
        self.assertFalse(a.play('hit'))
        a.toggle_mute()
        a.volume = 0
        self.assertFalse(a.play('hit'))
        a.volume = 100
        a.play('launch', 1.0, .5)                                 # movement sounds are quiet
        a.play('sniper', 1.0, .5)
        self.assertLess(max(mixer.log[-2][1]), max(mixer.log[-1][1]))
        busy, busy_mixer = fake_audio(free=False)
        self.assertFalse(busy.play('hit'))                        # every channel in use: dropped

    def test_no_audio_device_runs_silent(self):
        class Broken(FakeMixer):
            def init(self, *a, **k): raise pg.error('no audio device')
        fake = FakePg()
        fake.mixer = Broken()
        a = audio.Audio(fake)
        self.assertFalse(a.ok)
        self.assertFalse(a.play('hit'))
        off = audio.Audio(FakePg(), enabled=False)
        self.assertFalse(off.ok)

    def test_volume_steps_cycle(self):
        self.assertEqual(audio.next_volume(60), 80)
        self.assertEqual(audio.next_volume(100), 0)
        self.assertEqual(audio.next_volume(0), 20)
        self.assertEqual(audio.next_volume(55), 60)

    def test_frame_sounds_follow_counters_and_never_change_the_match(self):
        def run(with_sound):
            w = World(seed=11)
            a, mixer = fake_audio()
            heard = []
            for _ in range(60*25):
                w.step()
                if with_sound:
                    a.last.clear()
                    a.events(w)
                    a.frame(w)
                    heard.extend(name for name, _ in mixer.log)
                    mixer.log.clear()
            digest = hashlib.sha256(json.dumps([(f.pos.x, f.pos.y, f.health, f.shots) for f in w.fighters]).encode())
            return digest.hexdigest(), heard
        silent, _ = run(False)
        loud, heard = run(True)
        self.assertEqual(silent, loud)
        self.assertEqual(heard[0], 'round_start')
        self.assertIn('rifle', heard)
        self.assertIn('hit', heard)

    def test_volume_is_saved_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'presets.json'
            store = TeamStore(path, load_roster())
            self.assertEqual(store.sound_volume, SOUND_DEFAULT)
            store.set_sound_volume(20)
            self.assertEqual(TeamStore(path, load_roster()).sound_volume, 20)
            for bad in (-1, 101, 50.5, True, '40'):
                with self.assertRaises(ValueError): store.set_sound_volume(bad)
            self.assertEqual(store.sound_volume, 20)
            store.set_sound_volume(SOUND_DEFAULT)
            self.assertNotIn('sound_volume', json.loads(path.read_text(encoding='utf-8')))   # reads like before
            with patch.object(store, '_write', side_effect=OSError('disk full')):
                with self.assertRaises(OSError): store.set_sound_volume(80)
            self.assertEqual(store.sound_volume, SOUND_DEFAULT)                              # rolled back
            data = json.loads(path.read_text(encoding='utf-8'))
            data['sound_volume'] = 300
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertIn('Invalid sound volume', TeamStore(path, load_roster()).error)

    def test_menu_sound_button(self):
        from menu import MainMenu
        pg.init()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            menu = MainMenu(folder/'history.sqlite3', team_path=folder/'presets.json')
            event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=menu.sound_button.center)
            self.assertEqual(menu.handle(event, menu.sound_button.center), ('sound', 80))


if __name__ == '__main__':
    unittest.main()
