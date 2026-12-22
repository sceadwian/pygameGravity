"""Stage 4a (v0.32.0): personality in decisions.

Only traits that make sense here are used; the roster CSV is shared with other projects, so unused
columns are fine. Every fighter follows its role and the team call; nothing here makes a fighter
disobey, with one exception the user asked for: a nearly dead fighter with low discipline and
composure may panic.

- Aggression (as before): engages sooner, covers less, waits less on anchors, takes busier routes.
- Risk judgment (as before): steadier route choice, better cover, healing and shielding choices.
- Patience (subtle): keeps the current plan a little longer and waits a little longer on an anchor.
  At most 15% either way, so no character becomes stuck or jumpy.
- Steadiness = discipline and composure, half each. Only when cornered (under 20% health with an
  enemy within 600) a fighter below 50 steadiness may panic, rolled once per cornered spell: an
  aggressive one charges the nearest enemy, the others bolt into the open instead of to cover.
  Loyalty is not used.

World(personality=False) switches all of this off and plays exactly as v0.31.
"""

PATIENCE_STRETCH = .30   # commit time and anchor wait: x(1 + .3*(patience - .5)), so 0.85..1.15
PATIENCE_MARGIN = 6      # switch margin: SWITCH_MARGIN + 6*(patience - .5), so 5..11
CORNERED_HEALTH = .20    # the same line as the forced withdraw
CORNERED_RANGE = 600     # an enemy this close (known to the fighter) makes it cornered
CALM = .50               # steadiness at or above this never panics
PANIC_MAX = .40          # chance per cornered spell at the very lowest steadiness
PANIC_SECONDS = 5.0      # a panic lasts this long at most
RECOVERED = .30          # a cornered spell ends once health climbs back above this
CHARGE_AGGRESSION = .50  # panicking fighters at or above this aggression charge; the others bolt


def tilt(world, f):
    """Patience away from the middle, -0.5..0.5; 0 when personality is off."""
    return f.patience-.5 if world.personality else 0.


def commit_time(world, f, base):
    return base*(1+PATIENCE_STRETCH*tilt(world, f))


def switch_margin(world, f, base):
    return base+PATIENCE_MARGIN*tilt(world, f)


def anchor_wait(world, f, wait):
    return wait*(1+PATIENCE_STRETCH*tilt(world, f))


def panic_chance(f):
    """0 for steadiness 50 and up, rising to PANIC_MAX at the very lowest."""
    return max(0., (CALM-f.steadiness)/CALM)*PANIC_MAX


def desperation(world, f, health, enemies, close):
    """'bolt', 'charge' or '' for this decision. Rolls once when a cornered spell starts."""
    if not world.personality: return ''
    if health >= RECOVERED:
        f.cornered, f.desperate = False, ''
        return ''
    if f.desperate and world.time-f.desperate_since > PANIC_SECONDS: f.desperate = ''
    if not f.cornered and health < CORNERED_HEALTH and enemies and close <= CORNERED_RANGE:
        f.cornered = True
        m = f.tactical
        m['cornered_spells'] += 1
        chance = panic_chance(f)
        # Only fighters who can panic draw from the stream, so steady fighters never touch it.
        if chance > 0 and world.mind_rng.random() < chance:
            f.desperate = 'charge' if f.aggression >= CHARGE_AGGRESSION else 'bolt'
            f.desperate_since = world.time
            m['panics'] += 1
            m['panic_charges' if f.desperate == 'charge' else 'panic_bolts'] += 1
    return f.desperate


def aggression_note(world, f, scores, choice):
    """'Bold' or 'Cautious' when an average-aggression fighter would have chosen something else."""
    if not world.personality: return ''
    shift = f.aggression-.5
    if abs(shift) < .1: return ''
    average = dict(scores)
    if average.get('Engage', -100) > -100: average['Engage'] -= 12*shift
    if average.get('Cover teammate', -100) > -100: average['Cover teammate'] += 10*shift
    if max(average, key=average.get) == choice: return ''
    return 'Bold' if shift > 0 else 'Cautious'


def reason_prefix(f):
    return f.trait_note+': ' if f.trait_note else ''
