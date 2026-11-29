# Gravity Arena — Movement and Rifle Lab

Current version: **0.5.0**. Version history and development notes are in `DEVELOPMENT_LOG.md`.

A zero-gravity prototype: two squads of five cross an arena of fixed circular islands while firing rifles. Fighters now have derived character stats, health, and round-long deaths. Both teammates and opponents collide while alive. See `CHARACTER_STATS.md` for exact formulas and balance measurements.

## Run in VS Code

Open a terminal in `pygameGravity`, then run:

```powershell
.\.venv\Scripts\python.exe main.py
```

Alternatively, open `main.py`, select this folder's `.venv` interpreter, and use **Run Python File**. Close an older running version before starting the updated one.

The existing environment already has pygame-ce. For a fresh environment:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Controls

| Control | Action |
| --- | --- |
| Space | Pause / resume |
| Tab | Cycle 1x, 2x, 4x, and 0.25x speed |
| R | Restart the same seed with the current slider settings |
| N | Draft ten new characters from the master CSV with a new seed |
| S | Toggle character ratings and live match statistics; click a row to inspect |
| 1 / 2 / 3 / 4 | Switch arena and restart with the same lineup and seed |
| M | Cycle to the next arena |
| Click a map tab | Select the arena; starts a fresh round |
| Click a fighter | Inspect health, state, last action, rifle, kills, and damage |
| Drag a slider | Change physics live |
| T | Toggle movement trails |
| D | Show landing points, velocity lines, and front firing arcs for everyone |
| F | Toggle automatic rifle fire; switching off clears airborne bullets |
| Escape | Quit |
| Upper-right X button | Close the application |

The window can be resized. The whole interface scales to fit.

The always-visible **Live Squads** table lists all ten fighters, current/max HP, shots fired, and actual hit percentage. `--` means no shots fired yet. Click a table row to inspect that fighter; eliminated fighters stay listed with 0 HP and their final statistics. S still opens the detailed ratings panel.

## Maps

The top tabs and keys 1–4 select **Crossroads** (the original five-island layout), **Twin Moons** (two large obstacles), **Slalom** (staggered islands and long crossing lanes), and **Debris Field** (many small anchors and interrupted sightlines). Switching maps resets health, time, ammunition, and results, but retains the same ten characters, seed, and physics sliders. R and N retain the selected map. For a specific startup map, use `python main.py --map 2`.

## What to watch

- **Launch power:** faster crossings also make catches harder.
- **Surface grip:** combines with each fighter's grip talent. A straight arrival is easier to catch than a fast glancing approach. Successful glancing catches can slide before settling.
- **Elasticity:** changes how much speed survives a bounce and how strongly bodies separate after impact.
- **Center traffic:** changes launch-route preferences toward shared lanes; it does not steer fighters in midair.
- Green contact effects indicate catches; amber effects indicate missed grips; pale flashes and rings mark body collisions.
- Fighter rotation and fading trails reveal momentum changes. The outlined fighter is selected.

Try high launch power and low grip for chaotic ricochets, then increase grip to see more controlled surface-to-surface travel. Use 0.25x speed to inspect collisions. For fair comparisons, change a slider and press R; arbitrary edits during a run change its outcome.

## Physics and current limits

### Rifle experiment

Rifles can aim only within **90 degrees either side of the fighter's body facing**: a 180-degree front hemisphere. The visible visor defines forward. Fighters prioritize visible forward targets, then rotate toward enemies behind them before firing. Controlled rotation is gradual (80–160 degrees/second according to launch precision, 20% faster while anchored); physical collision tumble can still affect facing. Rifle spread is also constrained to the front arc. Rotation does not redirect drifting momentum. A semicircle around the selected fighter shows the legal arc; D displays everyone's arcs.

Each fighter automatically picks a visible living enemy within 760 pixels and leads its movement. Rifles fire three-round bursts, with a 30-round magazine and a character-derived **6–9-second reload** (7.5 seconds for neutral handling). Empty rifles cannot fire until reloading finishes; fighters still move and remain vulnerable. Amber bars and nearby countdowns show this downtime. Each hit deals 12 damage; shots within a burst are 0.16 seconds apart, with a 1.10-second gap between bursts. Team-colored tracers are actual moving projectiles; islands stop them. Swept collision checks account for fighters moving between simulation steps. Teammates block bullets without taking hits, and shooters avoid visibly occupied friendly firing lanes.

Drifting shooters have wider spread and receive a small recoil impulse. Anchored shooters absorb recoil. Hits flash the target and create a red particle effect, with a small impulse on drifting targets. Rifle aim skill is separate from launch precision. Bars above fighters show health; bars below show ammunition or amber reload progress. The sidebar and S panel show individual and match stats.

Deaths last for the round. Defeated bodies visually drift and fade without blocking survivors. The last surviving team wins after airborne bullets settle; an unfinished match at 120 seconds draws. R rematches and N drafts a new lineup. No headshots, healing, weapon audio, or combat-driven movement tactics yet. F returns to movement-only play; press R afterward for a clean restart with shooting disabled.

### Movement

Physics runs at 120 fixed steps per simulated second. Free drift has no gravity or artificial drag. Surface catches dissipate energy; player collisions use equal-mass impulses. Push-offs add energy. An explicit small recovery-thruster pulse helps fighters recover from very slow drift, and is shown in the inspector.

Fighters choose outward launch directions by evaluating the first surface along possible routes. They aim for the opposite arena edge, then reverse after catching there. This is a crossing exercise, not tactical team AI. Grappling, editable individual personalities, saved players, full combat, and audio remain future work.

Bodies use circular collision shapes; limbs are visual. Fast movement is handled with small fixed steps, not continuous collision detection. Physics settings are intentionally bounded to the tested range. Same seed, settings, and code version reproduce simulation outcomes; particles use a separate random generator.

## Development checks

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe main.py --smoke
```

The smoke run uses an offscreen display, runs six simulated seconds, and writes `movement_preview.png`. Tests cover free drift, body collision momentum and energy, grip/angle effects, seeded replay, and two-minute stability at three settings, including extremes.

Rifle and character checks also cover cover obstruction, teammate blocking, moving-target hits, reloads, recoil, disabling weapons, repeatable combat, stat mappings, deaths, round completion, and preservation of the source CSV. `balance_check.py` runs eight seeded rounds and prints pacing statistics.

`simulation.py` contains physics and round state; `rifle.py` contains weapons, facing control, and projectile collisions; `arena_maps.py` defines the four layouts; `characters.py` adapts the read-only CSV; `main.py` contains rendering and controls. The wider roadmap is in `PROJECT_SPEC.md`.
