# Development log

Current version: **0.20.0**. Application version lives in `version.py` and appears in the window title and sidebar.

Record each user-visible development increment here, newest first, with its version, date, changes, and validation. Keep `version.py` synchronized. Earlier version numbers below were assigned retrospectively from this project's development history; they do not represent Git tags or published releases.

## 0.20.0 — 2026-12-01

Stage 2d plus class polish, per-minute statistics, class telemetry and a performance readout. Choices agreed with the user: shield average 200 HP, Healer option A (regen + self-heal), halve Bastion/Harbour walls, per-minute career statistics, expanded class telemetry, UI makeover and tournament mode come after Stage 2.

- **Tank shield** 130–270 HP by tank fit (was 300–600).
- **Healer:** medkit refills 3–5 HP/s (by healer fit) after 3 s unused, up to its maximum; a Healer not beaming a teammate heals itself at half beam rate, paid from the medkit. Self-healing is counted separately from healing teammates.
- **Walls:** Bastion L walls and centre bar, and Harbour back walls, 22 → 11 units. Two impacts on one spot breach them. Harbour's square islands unchanged.
- **Career statistics per minute** (`career_stats.career_report`): Shots/m, K/min, Dmg/min, Launch/m over minutes alive; Death% per run; Catch% per launch. Compilation tables show Shots/m. Team history shows per-minute combat and deaths per match; the team builder shows Kills/min and Dmg/min.
- **Class telemetry** (saved per fighter in career history; key values also in telemetry snapshots): damage taken, seconds per intention, kills by victim class, own rounds stopped by shields; Healer self-heal, medkit regenerated, beam time, saves (teammate beamed below 35% health and alive 10 s later), medkit left; Tank lockout time, damage blocked while shielding a teammate, braced bumps. New **CLASS PERFORMANCE** section in the compilation report.
- **Performance readout** (`perf_overlay.py`, F3 toggles): fps, process CPU, sim/draw/scale ms per frame, steps per frame, render size vs window size and scale factor, drawn at window resolution under the arena. A maximised window looks softer because the 1440×860 canvas is upscaled; native-resolution drawing belongs to the UI makeover.
- Validation: 96 tests passed (new: Healer self-heal/regen, saves, Tank telemetry, class report, per-minute career columns, perf overlay; map tests updated for 11-unit walls). Before the wall change the all-Assault outcome hash was still the v0.16 value; the wall change alters Bastion/Harbour matches, so the new reference hash is `09ce3672…f7c9c4`. Headless render of the readout reviewed.
- **Step 2d class-mix round robin** (810 matches: six compositions, every pair on 9 maps × 3 seeds, sides swapped; Expanse left out; Healers by best healer fit, Tanks by best remaining tank fit):

  | Composition | Win% | Loss% | Survivors | Length |
  | --- | --- | --- | --- | --- |
  | 3A+2H | 77.4 | 17.8 | 3.17 | 73.5 s |
  | 4A+H | 61.5 | 36.3 | 2.15 | 70.6 s |
  | 3A+H+T | 55.6 | 38.5 | 1.97 | 75.3 s |
  | 5A | 33.0 | 64.1 | 0.97 | 65.3 s |
  | 3A+2T | 31.1 | 65.6 | 0.96 | 73.0 s |
  | 4A+T | 30.7 | 67.0 | 0.82 | 70.9 s |

  - Per class (per minute alive): Assault 323 damage, 0.89 kills, dies 72%. Healer 147 damage, heals teammates 192 and itself 134, 0.78 saves per match, dies 39% (72% in v0.18). Tank 203 damage, blocks 210, takes 195 (Assault 290), dies 66%; shield up 32% of life, breaks 0.16 per match, 22% of blocking done while shielding a teammate.
  - **Healers are now too strong** (self-heal is the big change); **Tanks make a team slightly worse** than a fifth Assault (4A+T vs 5A: 22–32). Fit matters most for Healers: higher-fit Healers die 29% vs 50%.
  - Cyan 289 / Coral 492 wins, but the draft depends only on the seed, so there are just three roster pairs; this is team strength, not evidence of a side bias.
  - Tuning proposed to the user, not applied.

## 0.19.0 — 2026-12-01

Stage 2c: the Tank. Choices agreed with the user: one-way shield, covers one teammate tucked behind, 300–600 HP with recharge and a 5 s break lockout, reloading allowed behind it, heavier body, no extra health, hold E, rifle kept (weapon may be revisited later).

- **Shield** (`abilities.update_shields`, `rifle.shield_block`/`absorb_shot`): an arc at 30 units, ±60° around facing. Only enemy bullets stop on it; teammates' rounds pass. Raising or lowering takes 0.3 s; no firing until fully lowered, turning at half speed while up; reloading continues. Shield HP 300–600 from tank fit; blocked damage is paid from shield HP. Recharges at 50 HP/s after 2 s fully lowered. At zero it breaks: 5 s lockout. It needs at least 40 HP to raise. Rounds on the shield reveal the shooter like hits do.
- **Heavier body:** `Fighter.mass` 1.6–2.0 from strength (1.0 for everyone else). Collisions use an inverse-mass split for impulse and overlap correction (equal masses give exactly the old result). Bullet knockback and recoil divide by mass. Tank launches ×0.85. A braced Tank (anchored or sliding) is immovable against bumps closing slower than 250 px/s and stays anchored.
- **Tank AI** (`tactics.py`): **Shield teammate** intention (2 s commitment, released at once when no ward is left). The ward is a teammate reloading, below 50% health, or beaming as a Healer, with threats known; one Tank per ward. The Tank heads for a spot 45 units in front of the ward on the threats' side, holds there, and raises the shield facing the threat nearest the ward. It also raises it under heavy fire (hit or shield struck within 1.5 s, and below 50% health or 2+ threats) and while reloading with enemies in sight; otherwise lowers it to shoot. Withdraw is 15 less attractive while the shield is ready. Withdrawing/reloading teammates value anchors within 90 units behind a ready Tank (+70).
- **Manual play:** hold **E** to raise the shield toward the mouse pointer. Releasing control lowers it.
- **Display:** amber arc that opens while rising, dims with shield HP and flashes white when struck; burst on break. Inspector line: shield HP, UP/down/BROKEN countdown, damage blocked.
- **Records:** shield HP, shield up, damage blocked and breaks in telemetry (shield up/break as change events); damage blocked, breaks, shield time, shield size and mass in career history; a Shields line in the compilation report.
- Validation: 90 tests passed (9 new in `test_tank.py`; the v0.18 Tanks-only replay test now checks that an all-Assault preset replays like a pre-class preset and that Tanks change play). All-Assault matches still give the v0.16 outcome hash. Headless render shows the shield arc in a match. Paired experiment, 64 matches per condition (seeds 42–49, Crossroads/Bastion/Harbour/Shatterbelt, each side in turn, same lineups and seeds as an all-Assault baseline):
  - **+Tank** (best tank fit): won 50.0% vs 48.4% baseline, lost 48.4% vs 48.4%; survivors 1.38 vs 1.30. About neutral on its own.
  - **+Tank +Healer** (best healer fit heals, best remaining tank fit tanks): won 57.8% vs 48.4%, lost 37.5% vs 48.4%; survivors 1.86 vs 1.30; 189 HP healed per match.
  - Shields: about 190 damage blocked per match, up for 28% of the Tank's life, **no breaks in 128 matches**. Tanks died in 56% (alone) / 44% (with Healer) of matches, 0.8–1.0 kills each. Tank intentions: Shield teammate 32–38%. Matches ran about 8–12 s longer (64–68 s vs 56 s).
  - All-Assault baseline by side: Cyan won 34.4%, Coral 62.5% (32 matches each), a stronger hint of a Coral-side bias than v0.16's sample. Step 2d should check it.
  - Small samples: suggestive, not proof. Native window and the E key not manually tested.

## 0.18.0 — 2026-12-01

Stage 2b: the Healer.

- **Sidearm** (`fighter_classes.WEAPONS`): Healers carry a 12-round sidearm firing single shots of 7 damage (about 60% of rifle damage per second), reaching 560 units instead of 760, with a reload of 0.45× their rifle time. Weapons are now per-fighter (`magazine`, `hit_damage`, `burst_*`, `weapon_range`); the rifle keeps the old constants.
- **Healing beam** (`abilities.py`): heals a living, injured teammate within 280 units with a clear line of sight and inside the healer's front 180°. The healer turns toward the patient and holds fire while beaming; the beam also works while the sidearm reloads. It never overheals, revives or heals enemies.
- **Medkit and rate from attributes:** pool 200–400 HP per round (about 300 at healer fit 50) and 16–32 HP/s, both scaled by healer fit.
- **Healer AI:** new **Heal teammate** intention (2 s commitment, released at once when the patient is topped up). The healer picks the most hurt, reachable, under-fire nearby teammate (one healer per patient), moves to an anchor in beam range out of enemy sight, holds while beaming, and reloads during healing. It also beams opportunistically during other intentions, except when withdrawing or engaging at point-blank range. Engage is less attractive for Healers. Wounded teammates (below 70%) prefer cover within reach of a Healer with medkit left.
- **Manual play:** a human-controlled Healer holds **E** to beam the injured teammate in range nearest the mouse pointer.
- **Display:** pulsing green beam, faint beam-range circle around a selected Healer, sidearm ammo (x/12), and medkit/healed totals in the inspector.
- **Records:** weapon, medkit, healing done/received and beam target in telemetry (beam start/stop as change events); healing done/received and medkit size in career history; a healing line in the compilation report.
- Validation: 81 tests passed (7 new in `test_healer.py`; the v0.17 "classes don't change play" test now checks Tanks only). All-Assault matches still give the v0.16 outcome hash. Paired experiment, 64 matches per condition (seeds 42–49, Crossroads/Bastion/Harbour/Shatterbelt, healer on each side; the side's best healer fit plays Healer, otherwise the same lineup and seed): healer side won 59.4% vs 48.4% without; losses 37.5% vs 48.4%; survivors at the end 2.03 vs 1.30; 186 HP healed and 6.8 s of beam per match; 54% of medkits used; healers died in 72% of matches and got 0.28 kills per match. Mean match length 60.1 s vs 55.8 s. Small sample: suggestive, not proof. Two renders showed top-healer-fit characters dying before 10 s, partly because high healer fit can come with low durability (e.g. Gamma: healer fit 94, durability 51). Native window and the E key not manually tested.

## 0.17.0 — 2026-12-01

Stage 2a: fighter classes (Assault, Healer, Tank). No abilities yet: every class still fights with the standard rifle until the Healer (2b) and Tank (2c) increments. Stage 2 decisions are recorded in `PROJECT_SPEC.md`.

- New `fighter_classes.py`: class list, colours, advisory fit, the seeded "Mixed by fit" assignment, and the rule for which classes a side gets.
- Class fit ratings derived from roster attributes (`characters.py`): Assault fit, Healer fit, Tank fit (1–99). Across the 123-character roster, best fits are Tank 49, Assault 47, Healer 27.
- Team builder: Asl/Heal/Tank fit columns (best fit in class colour), a class chip on each lineup row (click to cycle), best fit and all three fits for the inspected player, and a **Random-side classes** toggle (All Assault / Mixed by fit) saved in `team_presets.json`.
- Presets store an optional `classes` list beside `members`. The file stays schema 1, so older builds still read it. Presets without classes load as all Assault. Changing a class creates a new lineup revision, like changing a player; renaming alone does not.
- Match display: class badge beside the name (cross = Healer, square = Tank, none = Assault), class letter in Live Squads, class in the inspector and S panel.
- Records: fighter class in telemetry snapshots and header roster, random-class mode in the header, class and team classes in career history context, CLASS BREAKDOWN in the compilation report, classes in team-statistics match lines.
- Validation: 74 tests passed (6 new in `test_classes.py`). The same 12 full matches (seeds 42–44 on Crossroads, Bastion, Harbour, Shatterbelt) give an identical outcome hash on v0.16.0 and v0.17.0, so all-Assault play is unchanged; a mixed-class match also replays identically, because classes are labels until abilities arrive. Headless renders of the team builder and a mixed-class match reviewed, using a temporary presets file. Native window interaction not manually tested.

## 0.16.0 — 2026-12-01

Stage 1 completion pass: steadier decisions and real situational awareness.

- **Steadier intentions:** minimum hold of 2.5 s for Engage/Reposition and 2.0 s for Withdraw/Regroup (others 0.9 s). Emergencies (empty magazine, critical health, reloading, surprise hit) still interrupt. Withdraw stays valid while a threat is remembered (two seconds), so breaking line of sight no longer cancels a withdrawal at once.
- **Hits reveal the shooter:** `register_hit` (tactics.py), called from `World.damage_fighter`, marks the shooter as noticed, stores its position, adds it to known threats when in line of sight, and forces reassessment on the next step. A hit from an unnoticed shooter counts as a surprise (`surprise_hits`), may break commitment, and shows "Hit by unseen …" in the reason. Under fire (1.5 s) adds +15 to Withdraw, and +25 to Reposition when the shooter is out of sight.
- **View cone:** 110° either side of facing, plus 220-unit all-round near sense; line of sight still required. Noticed enemies stay known for two seconds. AI rifle targeting uses only known enemies (in view, recently noticed, or teammate-reported). Exposure metrics still count every enemy in line of sight. Selected fighters and D mode show the cone edges.
- Validation: 68 tests passed (2 new: view cone + memory expiry, surprise hit reveal/interrupt; 2 updated for the new rules). Smoke render passed. Same 24 seeded matches (seeds 42–47 on Crossroads, Bastion, Harbour, Shatterbelt) before → after: intention switches 26.7 → 16.9 per fighter-minute; quick flip-backs (A→B→A within 2 s) 30.9% → 6.9%; median hold 1.4 → 2.6 s; surprise hits 0 → 6.1 per match; covered reloads 87.9% → 77.9% (unnoticed enemies now catch some reloads); deaths 7.5 → 7.4 per match; mean length 58.8 → 56.0 s. Cyan/Coral wins went 10/13 → 7/16; the sample is too small to say whether that is a side bias.

## 0.15.0 — 2026-12-01

- Added spacing/support instructions, covering fire, regrouping, bounded reload staggering, short-lived sighting reports, and two-leg anchor planning with visual overlays. Instructions persist through match resets; physical momentum and manual overrides remain intact.
- Added tactical counters to saved history, team statistics, compilations, and single-run telemetry, including legacy exclusions and mixed-instruction grouping.
- Halved Harbour/Bastion wall strips from 45 to about 22 units. Repeated rifle impacts can breach a firing channel.
- Initial 65 tests passed; reviewed instructions and Harbour renders. Two 30-second diagnostics exercised support/regroup/route behavior under different instructions. Final suite: all 66 tests passed, including repeated rifle breaches and subsequent projectile passage on both thinner maps. Updated Harbour headless startup/render also passed.

## 0.14.0 — 2026-11-30

- Added Teams & presets to the main menu: search competitors, compare derived ratings, pick five active players, name/save/edit a preset, and assign saved lineups or random drafts to either side. Presets and next-match assignments persist locally in `team_presets.json` with atomic replacement; malformed files are preserved and reported.
- Saved presets have stable team IDs and lineup revisions. Match rosters are immutable snapshots; edits cannot rewrite a running or historical match. Shared competitors across opposing presets are rejected, and random drafts exclude selected players. Rematches/maps/new seeds retain saved lineups; Apply matchup explicitly resets the current round.
- Added team statistics with completed wins/draws/losses, win rate, combat totals/rates, per-player team performance, revision/map/version breakdowns, and recent lineups. Partial and human-involved filters remain explicit. Builder also shows average lineup ratings and the inspected player's completed AI career summary.
- Extended JSONL headers and existing SQLite context JSON with team identity, lineup revision, roster, opponent, and winner. Existing history is retained; random historical matches do not acquire preset credit. No benches, substitutions, roles, or relationship bonuses added yet.
- Validation: 55 regression tests passed. Tests cover persistence, revision updates, failed-write/file preservation, missing roster IDs, opponent conflicts, deterministic drafts, immutable snapshots, result counting/filtering, telemetry, and the actual menu build/save/assign/apply/rematch flow. Reviewed headless builder and team-statistics renders; native window interaction was not manually exercised.

## 0.13.1 — 2026-11-30

- Investigated a startup failure report. The user confirmed double-clicking failed while VS Code worked. The project environment renders the menu successfully; the system Python 3.11 interpreter raises `ModuleNotFoundError: No module named 'pygame'`.
- Added `run_gravity.bat` to select the project environment regardless of shell activation or current directory, and retain error output if startup fails.
- Added a VS Code project-interpreter default and explicit Run/Debug configuration; documented interpreter selection for existing workspaces.
- Validation: ran the new batch launcher from the parent directory with a headless menu preview; it selected pygame-ce 2.5.8 from the project environment and exited successfully. The user confirmed the normal VS Code launch works.

## 0.13.0 — 2026-11-30

- Added five arenas: Bastion (L walls), Switchback (staggered corridors), Harbour (open sheltered bays), Crossfire (broken partitions), and Shatterbelt (angular islands). Original five maps remain available.
- Added initial polygon masks using the existing localized destruction system. Body collision, bullets, cover, launch planning, and rendering use actual solid material; enclosing circles only provide bounds. Telemetry headers preserve initial polygon outlines.
- Added a main menu with ten map previews, start/resume, new roster, quit, and career statistics. Statistics reuse multi-run compilations with partial-round/human-play toggles and scrolling. Esc or the in-match Menu button opens the menu and freezes simulation; menu-only browsing creates no new telemetry runs.
- Extended map keys/tabs and CLI selection to all ten maps (0 selects map 10). Updated the project plan and controls documentation. Local AI navigation remains unchanged; coordinated corridor tactics are future work.
- Validation: all 48 regression tests passed, including movement/collision checks on every arena, open-bay cover and wall chipping, polygon telemetry, menu input isolation/pause/resume, and saved-statistics filtering. Headless rendering exercised the menu and a 15-second Harbour match; native-window interaction was not manually tested.

## 0.12.0 — 2026-11-29

- Replaced tangent-circle erosion with localized pixel-mask craters. Original obstacle centers/radii remain fixed; repeated shots make uneven holes and channels.
- Disconnected pieces detach from the largest remaining body and appear as cosmetic floating shards. Updated projectile/cover queries, body collision and sliding, launch planning, support checks, and rendering to use damaged geometry.
- Added crater histories to telemetry snapshots and a larger-radius carving interface for later explosive abilities.
- Added the Tank ram ability candidate to the project plan, including momentum, counterplay, terrain interaction, and the decision about its ability slot. No ram implemented yet.
- Validation: 43 regression tests passed, including notch collision, untouched far-side material, repeat impacts, and detached fragments; reviewed a 20-second rendered match.

## 0.11.0 — 2026-11-29

- Made multi-run Compilation the telemetry reader's default view: overall/character/map/version totals, chronological ten-run blocks, and historical attribute bands.
- Added GUI version/map/character filters and CLI --trends. Excludes incomplete and whole human-involved runs by default; exposes sample counts and repeated seed combinations.
- Uses weighted hit rates and alive-time-normalized damage/kills; labels low-sample characters and missing denominators. No causal or significance claims.
- Validated weighted calculations, filtering, complete/manual run handling, fixture compilations, and live database CLI output. Desktop widgets not interactively tested.

## 0.10.0 — 2026-11-29

- Added checkpointed SQLite character history keyed by run and immutable ID, preserving per-run ratings and context without modifying the source roster.
- Added aggregate and individual-history views in the telemetry reader, with partial/manual exclusions and CLI map/version filters.
- Rifle impacts chip circular islands from the impact side, emit visual material debris, alter collision/cover geometry, and release unsupported fighters. Small remnants disappear. This is tangent-circle erosion, not irregular craters; explosive deformation remains later work.
- Added terrain geometry/counts to telemetry, persistence and erosion tests, and fixed explicit SQLite connection closure for Windows.

## 0.9.0 — 2026-11-29

- Planning follow-up: reserved Stage 5b for persistent relationships, pair chemistry, and practiced set plays, with coordination hooks considered during Stage 3. Documentation only; no relationship bonuses are active yet.

- Added opt-out local JSONL telemetry with per-run metadata, settings changes, fighter transitions, half-second snapshots, and final summaries. Rotation on resets; no network transmission.
- Added standalone `telemetry_reader.py` with a Tkinter viewer, newest-run following, archived-file selection, and a CLI report mode.
- Reports combat/movement totals, intentions, and approximate reload downtime. Generated run files excluded from Git.
- Validated round trips, incomplete-line tolerance, file rotation, no-write mode, unchanged simulation positions/RNG, and real offscreen game-to-CLI output. Desktop viewer not interactively tested.

## 0.8.0 — 2026-11-29

- Updated the project plan with six stages: intentions, initial classes, team responsibilities, personalities/auditions, management/objectives, and roster/presentation expansion. Defined player-chosen class composition and separate responsibilities without mandatory quotas.
- Added local assessment, persistent Engage/Reposition/Reload safely/Withdraw intentions, tactical anchor scoring, safe holding, early reloads, and limited ammunition conservation.
- Added independent Defensive/Balanced/Aggressive team controls, preserved across resets; selected-fighter intention/reason overlay.
- Manual play overrides decisions; movement-only mode retains the original traversal. Team roles and coordinated actions remain future work.
- Validation: decision scenarios, existing regression checks, and offscreen UI review.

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
