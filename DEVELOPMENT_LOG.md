# Development log

Current version: **0.7.0**. Application version lives in `version.py` and appears in the window title and sidebar.

Record each user-visible development increment here, newest first, with its version, date, changes, and validation. Keep `version.py` synchronized. Earlier version numbers below were assigned retrospectively from this project's development history; they do not represent Git tags or published releases.

## 0.7.0 — 2026-11-29

- Added readable ammo counts beside every living fighter; counts become amber reload countdowns during reloads.
- Added clickable minus/plus playback buttons and keyboard -/+, with 0.1x, 0.25x, 0.5x, 0.75x, 1x, 2x, and 4x speeds. Tab still cycles. Takeover retains slow motion, reducing speeds above 1x to 1x.
- Added arena 5, Expanse: 2120 × 1400 simulation units, twice the width and height and four times the area. Speeds and weapon ranges stay unchanged, making travel longer.
- Made terrain, spawns, projectiles, world boundaries, and mouse targeting respect map dimensions. The full arena scales into the existing viewport; text labels stay screen-sized.
- Validation: manual-control checks, expanded-world movement/projectile checks, regression tests, and an offscreen manual-play preview on Expanse.

## 0.6.0 — 2026-11-29

- Added P / Play Selected takeover of one living fighter, with a gold YOU marker and mouse crosshair. P returns the same fighter to AI; selecting another row and pressing P transfers control.
- Mouse aim, left-button firing, right-button surface launches, arrow-key correction thrust, and Q manual reload. Existing physics, aim arc, spread, recoil, burst cadence, grip, damage, and reload costs apply.
- Human fighters wait on anchors for input and do not use AI recovery thrust or automatic targeting. Midair arrow thrust accelerates at 90 px/s²; releasing controls preserves momentum. No instant braking or teleporting.
- Takeover returns playback to 1x. Reset/map changes return to spectator mode. Focus loss pauses manual play and clears firing; UI interaction and stats overlays suppress firing. Death does not grant respawn or auto-transfer.
- Validation: manual-control regression checks plus existing physics/combat tests and offscreen UI checks.

## 0.5.1 — 2026-11-29

- Updated the read-only roster loader for the CSV's new location in `lbs_references/`.
- Resolve the path relative to the application rather than the terminal's working directory.
- Updated source-location documentation. Validated roster loading and character tests.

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
