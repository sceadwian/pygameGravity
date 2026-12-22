"""Stage 6g (v0.49): generated sound. Every sound is built here from sine, square and noise waves with
short envelopes (standard library only) and played through pygame's mixer. No sound files.

Sounds follow what the screen already shows: the world's events (launch, catch, hit, blast, ...) and
counters read once per frame (shots by weapon, lunges, blade strikes, slams). Nothing here touches the
simulation or its random numbers, so matches and replays are unchanged.

Mixing: each sound is panned left or right by where it happens, scaled by its strength, limited to one
start every MIN_GAP seconds per sound, and at most CHANNELS at once (extra starts are dropped). The master
volume (0-100, saved with the team presets) and a mute switch apply on top. If the mixer cannot start
(no audio device), the game simply runs silent.
"""
import array
import math
import random
import time

RATE = 22050
CHANNELS = 16
DEFAULT_VOLUME = 60
VOLUME_STEPS = (0, 20, 40, 60, 80, 100)
MIN_GAP = .045           # seconds between two starts of the same sound
QUIET = {'launch': .25, 'catch': .25, 'slip': .3, 'collision': .35, 'spark': .25, 'flake': .3,
         'terrain': .35, 'click': .5}


class _Wave:
    """A mono float buffer built from envelope-shaped partials and noise."""

    def __init__(self, seconds):
        self.n = max(1, int(RATE*seconds))
        self.data = [0.0]*self.n

    def tone(self, f0, f1=None, gain=1.0, shape='sine', start=0.0, length=None, attack=.004, curve=4.0):
        """A tone gliding from f0 to f1 Hz with a fast attack and an exponential decay."""
        f1 = f0 if f1 is None else f1
        a = int(start*RATE)
        n = min(self.n-a, int((length if length is not None else self.n/RATE-start)*RATE))
        phase = 0.0
        for i in range(max(0, n)):
            t = i/max(1, n-1)
            freq = f0*(f1/f0)**t if f0 > 0 and f1 > 0 else f0+(f1-f0)*t
            phase += 2*math.pi*freq/RATE
            if shape == 'square': v = 1.0 if math.sin(phase) >= 0 else -1.0
            elif shape == 'saw': v = (phase/math.pi) % 2-1
            else: v = math.sin(phase)
            env = min(1.0, i/max(1, attack*RATE))*math.exp(-curve*t)
            self.data[a+i] += v*env*gain
        return self

    def noise(self, gain=1.0, start=0.0, length=None, smooth=.0, attack=.002, curve=5.0, seed=1, grains=0.0,
              open_up=False):
        """Noise with a one-pole low-pass (smooth 0 = bright, near 1 = dull); grains > 0 makes it crackle;
        open_up sweeps the filter brighter over the sound (a whoosh)."""
        rng = random.Random(seed)
        a = int(start*RATE)
        n = min(self.n-a, int((length if length is not None else self.n/RATE-start)*RATE))
        y = 0.0
        for i in range(max(0, n)):
            t = i/max(1, n-1)
            k = 1-(smooth*(1-.8*t) if open_up else smooth)
            y += k*(rng.uniform(-1, 1)-y)
            gate = 1.0 if not grains or rng.random() < grains else .1
            env = min(1.0, i/max(1, attack*RATE))*math.exp(-curve*t)
            if open_up: env *= math.sin(math.pi*t)
            self.data[a+i] += y*env*gain*gate
        return self

    def drive(self, amount):
        """Soft saturation (tanh): a fuller, punchier body instead of a thin beep (v0.60)."""
        peak = max(1e-6, max(abs(v) for v in self.data))
        self.data = [math.tanh(amount*v/peak) for v in self.data]
        return self

    def lowpass(self, k):
        """One-pole low-pass; k near 0 = duller."""
        y = 0.0
        for i, v in enumerate(self.data):
            y += k*(v-y)
            self.data[i] = y
        return self

    def highpass(self, hz=90):
        """Cut the deep lows below about hz (the user found deep bass hard on the ears, v0.60)."""
        k = 1-math.exp(-2*math.pi*hz/RATE)
        y = 0.0
        for i, v in enumerate(self.data):
            y += k*(v-y)
            self.data[i] = v-y
        return self

    def echo(self, delay, feedback, dull=.35):
        """A dulled feedback echo: a sense of space."""
        d = int(delay*RATE)
        y = 0.0
        for i in range(d, self.n):
            y += dull*(self.data[i-d]-y)
            self.data[i] += feedback*y
        return self

    def twang(self, f0, f1, gain, length, wobble=0.0, rate=28, curve=6.0, start=0.0):
        """A plucked rubber band: a pitch drop with a fading wobble, rounded-square for its overtones."""
        a = int(start*RATE)
        n = min(self.n-a, int(length*RATE))
        phase = 0.0
        for i in range(max(0, n)):
            t = i/max(1, n-1)
            freq = f0*(f1/f0)**t*(1+wobble*math.sin(2*math.pi*rate*i/RATE)*math.exp(-4*t))
            phase += 2*math.pi*freq/RATE
            env = min(1.0, i/(.002*RATE))*math.exp(-curve*t)
            self.data[a+i] += math.tanh(2.5*math.sin(phase))*env*gain
        return self

    def trim(self, floor=.01):
        """Drop the silent end, so long buffers do not hold mixer channels."""
        peak = max(1e-6, max(abs(v) for v in self.data))
        end = next((i for i in range(self.n-1, 0, -1) if abs(self.data[i]) > floor*peak), 0)+1
        self.data = self.data[:end]
        self.n = len(self.data)
        return self

    def pcm(self, level=.8):
        """Interleaved stereo 16-bit samples, peak-normalised to level."""
        peak = max(1e-6, max(abs(v) for v in self.data))
        scale = 32767*level/peak
        out = array.array('h', [0])*(2*self.n)
        for i, v in enumerate(self.data):
            s = int(max(-32767, min(32767, v*scale)))
            out[2*i] = out[2*i+1] = s
        return out


def recipes():
    """name -> (wave, level). Clean, slightly retro arcade sounds (the user approved the list, v0.49).
    v0.60 sound pass (the user picked each from samples): heavier guns (crack + body + room echo), soft
    lows (deep bass cut), a slingshot band twang, a crackly blast and a fading death."""
    W = _Wave
    return {
        # Weapons
        'rifle': (W(.45).noise(1, length=.015, curve=3, seed=2).tone(160, 80, .6, curve=4, length=.2)
                  .noise(.9, smooth=.7, curve=5, length=.3, seed=22).drive(1.8).highpass().echo(.07, .28).trim(), .55),
        'sniper': (W(1.0).noise(1.5, smooth=.05, length=.04, curve=4, seed=3).tone(170, 80, .5, curve=4, length=.3)
                   .noise(.7, smooth=.88, curve=3, length=.9, seed=25).drive(2.0).highpass().echo(.22, .28).trim(), .8),
        'sling': (W(.4).noise(.8, smooth=.1, length=.01, curve=3, seed=34)
                  .twang(300, 190, .7, .3, wobble=.12, rate=22, curve=5).echo(.05, .15).highpass(150).trim(), .7),
        'launcher': (W(.5).tone(240, 100, .7, curve=5, length=.18).noise(.7, smooth=.8, curve=4, length=.35, seed=26)
                     .noise(.5, smooth=.55, start=.05, curve=2, seed=27, open_up=True)
                     .drive(1.5).highpass().echo(.08, .22).trim(), .55),
        'blast': (W(1.3).noise(1.1, smooth=.3, length=.05, curve=3, seed=32).tone(200, 130, .25, curve=3, length=.5)
                  .noise(.9, smooth=.72, curve=3, seed=28).noise(.6, grains=.2, curve=3.5, length=.7, seed=29)
                  .drive(1.5).highpass(150).echo(.18, .25).trim(), .9),
        'arc': (W(.16).tone(210, 260, .8, 'square', curve=3).noise(.6, grains=.25, curve=3, seed=7), .55),
        'whoosh': (W(.2).noise(1, smooth=.9, curve=.5, seed=8, open_up=True), .5),
        'strike': (W(.2).tone(1800, 1750, .6, curve=6).tone(2700, 2650, .4, curve=7).tone(3600, 3500, .25, curve=8)
                   .noise(.5, length=.02, seed=9), .6),
        # Hits and effects
        'hit': (W(.06).noise(.8, length=.025, seed=10).tone(620, 300, .8, curve=5), .45),
        'shield': (W(.22).tone(1250, 1200, .8, curve=5).tone(1880, 1850, .5, curve=6), .45),
        'shield_break': (W(.4).noise(1, smooth=.1, curve=4, seed=11).tone(1400, 400, .6, curve=3), .75),
        'knock': (W(.1).tone(420, 190, .9, 'square', curve=4).noise(.4, length=.015, seed=12), .5),
        'slam': (W(.28).tone(95, 42, 1, curve=3).noise(.7, smooth=.9, length=.08, seed=13), .85),
        'jolt': (W(.22).noise(1, grains=.18, curve=3, seed=14).tone(90, 90, .3, 'square', curve=3), .5),
        # v0.70: a class power fires: a short rising chime
        'power': (W(.34).tone(520, 1040, .55, curve=3).tone(780, 1560, .35, start=.05, curve=3)
                  .noise(.25, smooth=.8, curve=3, seed=35), .5),
        'death': (W(1.5).tone(330, 110, .9, attack=.02, curve=1.8).tone(220, 90, .35, attack=.02, curve=2.0)
                  .lowpass(.3).highpass().trim(), .68),
        'flake': (W(.12).noise(1, grains=.3, curve=5, seed=16), .35),
        'terrain': (W(.14).noise(1, smooth=.6, grains=.35, curve=4, seed=17), .4),
        'spark': (W(.05).tone(2400, 1900, .7, curve=6), .3),
        # Movement (quiet)
        'launch': (W(.16).noise(1, smooth=.85, curve=.5, seed=18, open_up=True), .4),
        'catch': (W(.06).tone(230, 180, .9, curve=6).noise(.3, length=.01, seed=19), .4),
        'slip': (W(.09).noise(1, smooth=.3, curve=4, seed=20), .3),
        'collision': (W(.09).tone(130, 90, 1, curve=5), .45),
        # Match and menu
        'click': (W(.035).tone(1050, 1000, .8, curve=6), .35),
        'round_start': (W(.3).tone(523, 523, .8, length=.13, curve=2).tone(784, 784, .8, start=.14, curve=2), .55),
        'round_end': (W(.36).tone(784, 784, .8, length=.13, curve=2).tone(523, 500, .8, start=.14, curve=2), .55),
        'core': (W(.24).tone(660, 660, .6, curve=3).tone(990, 990, .5, curve=3), .5),
    }


# Which sound each world event makes (every kind passed to World.emit must be listed).
EVENT_SOUNDS = {'launch': 'launch', 'catch': 'catch', 'slip': 'slip', 'collision': 'collision', 'hit': 'hit',
                'spark': 'spark', 'death': 'death', 'terrain': 'terrain', 'flake': 'flake', 'shield': 'shield',
                'shield_break': 'shield_break', 'blast': 'blast', 'jolt': 'jolt', 'knock': 'knock',
                'power': 'power', 'mine': 'blast', 'mine_heal': 'power', 'concussion': 'knock'}      # v0.70 powers
# Which sound a weapon makes when it fires.
FIRE_SOUNDS = {'Rifle': 'rifle', 'Sidearm': 'rifle', 'Long rifle': 'sniper', 'Launcher': 'launcher',
               'Arc': 'arc', 'Sling': 'sling'}


class Audio:
    def __init__(self, pg, enabled=True, volume=DEFAULT_VOLUME):
        self.pg = pg
        self.volume = volume
        self.muted = False
        self.sounds = {}
        self.last = {}
        self.ok = False
        self.watch = None          # (world, {fighter id: counters}) for the per-frame counters
        if not enabled: return
        try:
            # pg.init() may already have opened the mixer in another format; reopen it in ours, with SDL
            # converting if the device differs (allowedchanges=0), so the sounds keep their pitch.
            if pg.mixer.get_init(): pg.mixer.quit()
            pg.mixer.init(RATE, -16, 2, 512, allowedchanges=0)
            if pg.mixer.get_init() != (RATE, -16, 2): return
            pg.mixer.set_num_channels(CHANNELS)
            for name, (wave, level) in recipes().items():
                self.sounds[name] = pg.mixer.Sound(buffer=wave.pcm(level).tobytes())
            self.ok = True
        except Exception:          # no audio device or no mixer: run silent
            self.sounds, self.ok = {}, False

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted

    def play(self, name, strength=1.0, pan=0.5):
        """Start a sound; pan 0 = left, 1 = right. Returns True if it started."""
        if not self.ok or self.muted or self.volume <= 0 or name not in self.sounds: return False
        now = time.monotonic()
        if now-self.last.get(name, -1.0) < MIN_GAP: return False
        channel = self.pg.mixer.find_channel()
        if channel is None: return False
        self.last[name] = now
        v = self.volume/100*QUIET.get(name, 1.0)*max(.25, min(1.3, strength))
        pan = max(0.0, min(1.0, pan))
        channel.set_volume(min(1.0, v*(1.4-.8*pan)), min(1.0, v*(.6+.8*pan)))
        channel.play(self.sounds[name])
        return True

    def events(self, world):
        """The sounds of this step's world events."""
        if not self.ok or self.muted: return
        for kind, pos, strength in world.events:
            name = EVENT_SOUNDS.get(kind)
            if name: self.play(name, strength, pos[0]/max(1, world.width))

    def frame(self, world):
        """Once per frame: shots, lunges, strikes and slams since the last frame, the round's start and end,
        and the Core changing hands. Reading counters only, never writing."""
        counters = {id(f): (f.shots, f.lunges, f.strike_hits, f.slams) for f in world.fighters}
        state = (world.round_over, getattr(world, 'core_holder', None))
        if self.watch is None or self.watch[0] is not world:
            if self.watch is not None or world.time < .5: self.play('round_start')
            self.watch = (world, counters, state)
            return
        _, before, (was_over, holder) = self.watch
        self.watch = (world, counters, state)
        if not self.ok or self.muted: return
        for f in world.fighters:
            old = before.get(id(f))
            if old is None: continue
            pan = f.pos.x/max(1, world.width)
            shots, lunges, strikes, slams = counters[id(f)]
            if shots > old[0] and f.weapon in FIRE_SOUNDS: self.play(FIRE_SOUNDS[f.weapon], 1.0, pan)
            if lunges > old[1]: self.play('whoosh', 1.0, pan)
            if strikes > old[2]: self.play('strike', 1.0, pan)
            if slams > old[3]: self.play('slam', 1.0, pan)
        if world.round_over and not was_over: self.play('round_end')
        if state[1] != holder and state[1] in (0, 1): self.play('core')


def next_volume(volume):
    """The menu's Sound button cycles through VOLUME_STEPS."""
    later = [v for v in VOLUME_STEPS if v > volume]
    return later[0] if later else VOLUME_STEPS[0]
