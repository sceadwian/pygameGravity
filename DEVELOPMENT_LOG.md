# Development log

Current version: **0.5.0**. Application version lives in `version.py` and appears in the window title and sidebar.

Record each user-visible development increment here, newest first, with its version, date, changes, and validation. Keep `version.py` synchronized. Earlier version numbers below were assigned retrospectively from this project's development history; they do not represent Git tags or published releases.

## 0.5.0 — 2026-11-29

- Added this development log and visible application version.
- Added an in-game X close button at the upper right; Escape and the native window close button still work. Mouse hit-testing uses scaled window coordinates.
- Increased reload duration from 1.7–2.6 seconds to **6–9 simulated seconds**, based on rifle handling. Neutral handling takes 7.5 seconds. Even expert handlers must commit to a substantial period without firing after emptying a magazine.
- Kept the 30-round magazine and three-round burst cadence. This change adds a downtime cost; it does not add a new ammunition-conservation or cover-seeking AI.
- Added an amber countdown beside each reloading fighter, alongside the existing progress bar and inspector timer.
- Validation: focused reload-duration and firing-lockout tests, full regression suite, offscreen UI render, and scripted close-button check.

## 0.4.0 — 2026-11-29 (retrospective)

- Restricted rifles to the forward 180 degrees relative to body facing, including shot spread. Added gradual body turning and firing-arc overlays.
- Added an always-visible squad table with HP, shots fired, and hit percentage.
- Preserved Crossroads and added Twin Moons, Slalom, and Debris Field, selectable with tabs, 1–4, or M.
- Map switches restart the same seeded lineup; rematches and new drafts preserve the selected map.
- Validation at the time: 20 passing tests and rendered map previews.

## 0.3.0 — 2026-11-29 (retrospective)

- Integrated the universal character CSV through a read-only adapter with persistent character IDs.
- Derived durability, aim, grip, launch precision, mobility, handling, judgment, and aggression from source ratings.
- Added health, 12-damage rifle hits, deaths, kill/damage statistics, elimination results, and a 120-second draw limit.
- Slowed bursts to 0.16-second shot intervals with a 1.10-second inter-burst pause. Added the S stats panel and seeded ten-character drafts.
- Validation at the time: 16 passing tests, rendered stats panel, and an eight-seed pacing check.

## 0.2.0 — 2026-11-29 (retrospective)

- Added automatic three-round rifle bursts, moving bullets, target leading, cover obstruction, teammate blocking, recoil, and 30-round magazines.
- Added muzzle flashes, tracers, hit feedback, reload indicators, and the F rifle toggle.
- Initially used nonlethal hit counters to evaluate shooting alongside movement.
- Validation at the time: 10 passing tests and an offscreen preview.

## 0.1.0 — 2026-11-29 (retrospective)

- Created the Python/pygame-ce movement sandbox with two squads of five, fixed-step physics, islands, surface launches, drift, catches, slips, and body collisions.
- Added shared physics sliders, trails, inspection, seeded replay, and playback speeds.
- Established the project specification and player-audition roadmap.
- Validation at the time: five passing physics tests, extended stability checks, and a rendered preview.
