# Development log

Current version: **0.31.0**. Application version lives in `version.py` and appears in the window title and sidebar.

Record each user-visible development increment here, newest first, with its version, date, changes, and validation. Keep `version.py` synchronized. Earlier version numbers below were assigned retrospectively from this project's development history; they do not represent Git tags or published releases.

## 0.31.0 — 2026-12-04

Role sweeps and role telemetry, step 3d of Stage 3 (Stage 3 complete). The user approved 3c and the 3d plan.

- **`role_sweep.py`** (+ `run_role_sweep.bat`): headless sweeps on several processes; report and JSON in `sweep_results/`. Builds teams from the roster itself; never records telemetry or touches `team_presets.json`, `tournament.json` or the character history. Nine setups from Team A's side: roles with call Auto, roles with call Off, roles vs roles (both Auto), all Free vs all Free (control), and each role alone (others Free, call Off). Same seeds in every setup, each played twice with sides swapped. Options: `--quick` (10 seeds), `--seeds`, `--first`, `--setups`, `--no-swap`, `--workers`, `--out`.
- **Role telemetry** (`tactical_metrics.py`, sampled every 0.1 s, AI fighters only): time with a role and time on task, Escort distance to its partner, crossfire (widest angle between two teammates' lines onto the enemy both fired at within 0.5 s; share at 45 degrees or more). Fighters remember their last shot's target and time for this (`rifle.py`).
- **Call telemetry:** the world keeps seconds in each call and own fighters lost under each call per team; each call change is its own JSONL line; headers carry `roles` and `call_mode`; fighter states carry `role`; SQLite observations add `role`, `call_mode`, `call_seconds`, `call_losses`, `call_changes`.
- **Reports:** BY ROLE and BY TEAM CALL tables in the compilation (Career statistics page and telemetry reader). Older records show as not measured.
- Nothing here changes play: no RNG, no decisions read the new numbers.

**First full sweep** (v0.31.0, seeds 1000-1039, 10 maps by seed, sides swapped, 80 matches per setup, 720 matches; Team A Assault x3 / Healer / Tank with Advance / Flank / Escort-the-Healer / Support / Hold). Score = win 1, draw 1/2; noise = two standard errors.

| Setup | W-L-D | Score | Noise | A lost | B lost | Length |
|---|---|---|---|---|---|---|
| Roles, call Auto | 41-35-4 | 54% | +-11 | 2.96 | 3.41 | 73 s |
| Roles, call Off | 42-27-11 | 59% | +-10 | 2.74 | 3.52 | 75 s |
| Roles vs roles | 34-29-17 | 53% | +-10 | 2.94 | 3.05 | 85 s |
| All Free (control) | 35-34-11 | 51% | +-10 | 3.21 | 3.29 | 79 s |
| Only Advance | 39-30-11 | 56% | +-10 | 3.00 | 3.42 | 81 s |
| Only Flank | 40-35-5 | 53% | +-11 | 3.15 | 3.23 | 74 s |
| Only Escort | 34-42-4 | 45% | +-11 | 3.38 | 3.06 | 77 s |
| Only Support | 27-34-19 | 46% | +-10 | 3.34 | 3.14 | 85 s |
| Only Hold | 39-32-9 | 54% | +-11 | 3.01 | 3.50 | 79 s |

- **Results:** every band overlaps the control's. A full role team (call Off) leans ahead (59% vs 51%, and 2.74 vs 3.21 fighters lost per match) but not beyond noise at 80 matches. The call on Auto does not beat Off (54% vs 59%), matching the 3c measurement. Alone, Escort and Support lean slightly negative; nothing is clear.
- **Time on task** (roles, call Off): Escort 64%, Support 57%, Hold 33%, Advance 33%, Flank 31%. Hold, Advance and Flank spend about two thirds of their role time off their spot: fights, reloads and withdrawals pull them away, as 3b found for Flank. Escort averages 343 units from its partner (it aims for 240 at Balanced spacing; on task means within 360).
- **Crossfire:** about half the moments when two teammates fire at one enemy are 45 degrees or more apart, for every role and for Free fighters alike (45-54%); roles do not change it.
- **Team call** (roles, Auto): time Push 38% / Hold 35% / Fall back 27%; own fighters lost per team-minute 1.1 / 2.1 / 4.8; 3.0 changes per match. Fall back follows losses, so its higher rate is expected, not caused by it.
- **Run time:** 73 minutes for the 720 matches on 15 processes. The five polygon maps (Bastion, Switchback, Harbour, Crossfire, Shatterbelt) cost 30-70 s of CPU per match against 3-12 s on the circle maps; the new role sampling adds no measurable time (same match timings with it switched off). `--quick` is about a quarter of that.
- Validation: `test_role_telemetry.py` (9 tests: on-task rules per role and with Fall back, Support isolation, crossfire angle and staleness, a match fills role and call numbers and plays identically, losses counted under the current call, JSONL call lines / header roles / fighter role, BY ROLE and BY TEAM CALL in the compilation, older records not measured, sweep setups and jobs, a one-seed sweep writes only its own two files and leaves `team_presets.json`, `tournament.json` and the history database unchanged). Full suite: 156 tests OK. All-Assault replay hash unchanged.

## 0.30.0 — 2026-12-04

Team call, step 3c of Stage 3. The user approved 3b and the 3c plan.

- **The call** (`team_call.py`): one shared plan per team, **Push**, **Hold** or **Fall back**.
  - Twice a second the team compares strength: the health share of each living fighter, with a fighter reloading or low on ammo (a quarter of the magazine or less) counting 70%. Both sides use only what the scoreboard shows. Edge = (ours - theirs) / the larger.
  - Thresholds by mentality: Aggressive pushes at an edge of 0 or more and falls back at -0.40; Balanced +0.20 / -0.25; Defensive +0.35 / -0.15. A call lasts at least 4 s, and the edge must move 0.1 back past a threshold to leave it.
  - No RNG is used. Each change is kept in `world.call_history` (time, team, call, why, e.g. "2 up, healthier").
- **What a call does** (`tactics.py`, `roles.py`), small nudges like the role ones:
  - Push: Engage +10, Withdraw -8, Regroup -6; preferred fighting range 60 closer; Hold zones, the Advance line and flank lanes 10% of the width forward.
  - Fall back: Withdraw +10, Regroup +12, Reload safely +5, Engage -8; range 80 further; up to 80 for spots nearer the own wall; zones and lanes 10% back, Advance stops at the middle.
  - Hold: nothing (today's behaviour). Every fighter follows the call, Free ones too; roles still shape how. A reason line gets "Push call: " / "Fall back call: " when the call tipped the choice.
- **Auto / Off:** a TEAM CALL row on the Orders page (G). Saved teams with at least one role start on Auto; random drafts and all-Free teams start Off, which is exactly the old behaviour. Switching off returns the team to Hold at once. The switch survives rematches and map changes; new teams get their default.
- **On screen:** a chip under each Auto team's name (lit for a moment after a change; hover for since when and why), the call in the sidebar team header, and a chip on the inspector's intention line.
- **Measured** (headless, measure only; the same players and seeds with Team A's call on Auto vs Off; 40 seeds per setup, maps 1-9, rounds to the end; descriptive only):

  | Team A vs Team B | A wins-losses-draws, Off | Auto | Call changes per match | Time Push / Hold / Fall back |
  | --- | --- | --- | --- | --- |
  | Roles vs Free | 21-12-7 | 23-12-5 | 2.9 | 42% / 34% / 25% |
  | Roles vs Roles (B Off) | 13-21-6 | 15-20-5 | 3.2 | 26% / 41% / 33% |
  | All Free vs Free | 16-19-5 | 16-19-5 | 3.0 | 32% / 37% / 31% |

  Fair check (A fighters lost per minute while the edge says "behind", and B fighters lost per minute while it says "ahead", Off vs Auto):

  | Setup | Behind: A lost/min, Off → Auto | Ahead: B lost/min, Off → Auto |
  | --- | --- | --- |
  | Roles vs Free | 4.59 → 4.76 | 4.11 → 5.20 |
  | Roles vs Roles | 4.53 → 4.95 | 5.65 → 4.62 |
  | All Free vs Free | 5.63 → 5.66 | 5.03 → 4.84 |

  - The call reads well: about 3 changes a match, no flicker.
  - Outcomes barely move. Falling back does not save fighters when behind, and pushing when ahead does not finish the fight faster on average. Win counts move by one or two in 40, within noise.
- **Validation:**
  - New `test_team_call.py` (9 tests): thresholds and margin, defaults, strength and why-line, 4 s minimum with no RNG use, Off holds and switching off returns to Hold, zones / Advance line / lanes move with the call, preferred range and own-side bonus, the Orders row, the scoreboard chip only for Auto teams.
  - `test_roles.py`: the 3b positioning test now runs with the call Off (it measures roles alone).
  - All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Full suite: 147 tests OK.
  - Screenshots are in `ui_screens_v0_30/`.

## 0.29.1 — 2026-12-03

Flank crossfire check. The user asked how to tune Flank crossfire; it was measured, one fix was tried and reverted, and Flank is now described as side-lane pressure. Game behaviour is the same as 0.29.0.

- **Wording:** the Flank note in the team builder and the README now say the Flanker "presses the enemy from the side", not that it looks for crossfire angles.
- **Measured** (headless, measure only; Team A slot 2 is the Flanker when A has roles; 40 seeds per setup on maps 1-9, rounds to the 120 s limit, sampled 6-90 s). Setups: Free vs Free, roles vs Free, Flanker only vs Free, Free vs roles, roles vs roles.
  - The 0.29.0 line "the Flanker sees enemies about half as often" was wrong: it compared sample counts over 8 seeds. As a rate it sees enemies 54% of the time vs 58% as Free, and its crossfire is about the same (0.51 vs 0.48).
  - A 35-degree spot is on offer at about 90% of its push-offs, but most push-offs happen while reloading, withdrawing or repositioning, where safety rightly leads. The Flanker is engaging only about 12% of the time it sees enemies.
  - Flanker only (the rest of the team Free) changes crossfire hardly at all; time in its lane is 30% vs 11%.
- **Tried and reverted:** in contact, keep 35% of the lane preference and raise the crossfire bonus from 120 to 250.

  | Roles vs Free | In its lane | Crossfire while engaging | Engaging with a good angle |
  | --- | --- | --- | --- |
  | Free vs Free (baseline) | 11% | 0.54 | 61% |
  | 0.29.0 weights | 34% | 0.49 | 49% |
  | Tried weights | 21% | 0.54 | 58% |

  - Engage push-offs picked a good angle 89% of the time (58% before), but they are only about 20 of 340 push-offs, so whole-match crossfire only reached Free's level, while lane time fell and the "Flankers keep their lane" test failed. The 0.29.0 weights are kept.
- **Validation:** All-Assault outcome hash unchanged (`09ce3672…f7c9c4`); full suite: 138 tests OK.

## 0.29.0 — 2026-12-03

Team roles, step 3b of Stage 3. The user approved 3a and the 3b plan. This step adds Flank and Escort; the team call follows in 3c. Roles are still set only in the team builder (changing them during a match was discussed and left for later).

- **Flank** (`roles.py`, `tactics.py`):
  - Each Flanker gets a lane at match start: the top or bottom 30% of the height, between 36% and 66% of the width out from its own wall. The highest-spawned Flanker takes the lane nearer its spawn (with several Flankers, the top), and the next one takes the other lane, so they spread out. No RNG is used.
  - It prefers anchors inside its lane, and anchors that see the nearest threat from a different angle than the rest of its team (crossfire: full value at 90 degrees or more).
  - It engages a little more inside its lane, regroups less, and repositions toward the lane when outside it.
  - Reasons: "Flank: Working the top lane", "Flank: Moving to the bottom lane", "Flank: Crossfire on SIG; …" (shown when the angle is at least 35 degrees).
- **Escort:**
  - Each Escort guards a partner, another member of the team.
  - It stays at the team's spacing distance from its partner (at most 300 units), covers its partner first when the partner is reloading or hurt, and regroups to its partner rather than to the nearest ally. A Tank on Escort shields its partner first.
  - If it falls more than 420 units (or twice the spacing) behind, it moves to catch up.
  - If the partner goes down, the Escort plays as Free for the rest of the round ("Escort: partner down; …").
  - Reasons: "Escort: Guarding DEH", "Escort: Catching up with DEH".
- **Saved teams:** an optional `partners` list (competitor ids, None for non-Escorts), saved only when the team has an Escort. Like roles, it keeps the lineup revision. A missing partner gets the default (an unguarded Healer first); a partner that is not another member is refused, and a bad saved list is reported on load.
- **Team builder:**
  - The role chip cycles Free / Hold / Advance / Flank / Escort / Support. An Escort's chip shows the slot it guards ("Escort 4"); right-click the chip to pick the next teammate. If the partner leaves the lineup, the Escort gets a new default partner.
  - **Auto roles** now uses all roles: Healers support; the first Tank holds and a second Tank escorts the Healer; some Assaults hold if no Tank does; the other Assaults take Advance, Flank, then Escort for an unguarded Healer. For 3 Assaults + Healer + Tank: Advance, Flank, Escort (the Healer), Support, Hold. Saved teams keep their roles.
  - New warnings: two Escorts guarding each other, three or more Flankers, an Escort following an Advancer. Flank now counts as going forward for "No one advances".
- **In a match:**
  - Roster shapes: Flank is a chevron pointing to its lane, Escort two linked dots.
  - The inspector chip reads "FLANK TOP" / "FLANK LOW" or "ESCORT" plus the partner's short name.
  - Select a Flanker or Escort, or press **D**, to see the flank lane (a band) and the escort link (gold dashes; the green help line is left out when it would cover it).
- **Measured** (headless sweep, same players and seeds, roles team Advance / Flank / Escort / Support / Hold vs the same team all Free, opponent all Free, 8 seeds x 90 s, 8 maps; descriptive only):

  | Measure | With roles | Same players, all Free |
  | --- | --- | --- |
  | Escort within 1.5x spacing of its partner | 60% | 33% |
  | Flanker inside its lane | 40% | 14% |
  | Flanker's crossfire while seeing threats (1 = 90 degrees) | 0.45 (35+ degrees 48% of the time) | 0.49 (54%) |

  - Escort and Flank positioning work. Crossfire does not improve yet. (Corrected in 0.29.1: the "sees enemies about half as often" reading here came from sample counts over 8 seeds and was wrong.)
- **Validation:**
  - `test_roles.py` now has 11 tests. New: partners saved, kept and checked; builder right-click partner and re-homing; Flank lanes spread and lane / crossfire scoring; Escort spacing scoring and partner-down Free; Escorts stay near their partner and Flankers in their lane clearly more than as Free (pooled over 4 seeds).
  - All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Full suite: 138 tests OK.
  - Screenshots are in `ui_screens_v0_29/`.

## 0.28.0 — 2026-12-03

Team roles, step 3a of Stage 3 (team responsibilities). The user approved the design: six roles, a shared team call and four build steps. This step adds Free, Hold, Advance and Support. Flank and Escort come in 3b, the Push / Hold / Fall back call in 3c, and measurement in 3d.

- **Roles** (`roles.py`): each player gets one role, separate from its class. Roles only shift preferences. They never grant an ability, never override an emergency (empty rifle, under 20% health, surprise hit) and never cancel momentum.
  - **Free:** the default, exactly the old behaviour.
  - **Hold:** keeps a home zone on its own side. The zone sits 32% of the width out from its own wall, reaches 10% of the width forward and back, and covers 22% of the height around its starting lane. It holds still there when it can engage, heads back after reloading, withdraws a little later, and is less keen to leave to cover or regroup.
  - **Advance:** prefers anchors further forward, up to 72% of the width. It engages more, at about 120 units closer range, and keeps closing instead of trading shots from far away.
  - **Support:** stays at least 110 units behind the most advanced non-Support teammate. Covering, healing, shielding and regrouping score higher; engaging scores lower.
- **How it works** (`tactics.py`):
  - Role bonuses only touch intentions that are already possible.
  - Anchor choice adds a role term. Its weight depends on the situation: weakest while withdrawing or reloading, stronger while helping a teammate, strongest otherwise.
  - When no enemy has been seen yet, Hold, Advance and Support use their role instead of the old wall-to-wall crossing.
  - The reason line starts with the role, e.g. "Hold: In home zone, watching for threats".
- **Saved teams:** an optional `roles` list, one entry per member, in member order. Saving roles keeps the lineup revision, like the kit. Leaving roles out keeps them only while the members stay the same. Older teams and random drafts are all Free. Roles carry into tournaments through the team snapshot. Career records store `team_roles` in the match context.
- **Team builder:**
  - Each lineup row has a role chip; click it to cycle Free / Hold / Advance / Support.
  - **Auto roles** suggests roles from the classes: Healers support, the first Tank holds, Assaults advance, and some Assaults hold if no one else does.
  - Advisory warnings under the lineup, for example "No one holds" or "A Healer on Advance". Nothing is enforced.
- **In a match:**
  - Roster cards show a role shape next to the class letter: a triangle pointing at the enemy wall for Advance, a block for Hold, a ring for Support. Shapes are used because A and H already mean Assault and Healer.
  - The inspector shows a role chip.
  - The selected Holder's home zone is outlined; with **D**, every Holder's zone is outlined.
- **Measured** (headless sweep, same players and seeds, roles team vs the same team all Free, opponent all Free, 12 seeds x 120 s, 4 maps; descriptive only):

  | Measure | With roles | Same players, all Free |
  | --- | --- | --- |
  | Holders' time in zone | 27% | 15% |
  | Holders' time in zone while landed | 33% | 15% |
  | Advancers' average depth (share of width) | 0.54 (rest of team 0.39) | 0.60 (rest of team 0.55) |
  | Support Healer's position vs teammates' average | level with it (depth 0.47) | slightly ahead of it (depth 0.55) |

  - Support's effect is mild, because a Healer already stays near its patients.
  - Single matches vary a lot: early deaths and fights near home can hide the effect. In 60-second runs of seeds 0 and 3, the Advancers were not further forward than the Holders.
- **Validation:**
  - The new `test_roles.py` has 7 tests:
    - roles saved without a new revision
    - bad roles refused
    - builder chip, Auto roles and save
    - Auto roles and warnings rules
    - an all-Free role list replays identically to no roles
    - Holders spend clearly more time in their zone than as Free (pooled over 4 seeds)
    - anchor preferences lean forward for Advance, back for Support and into the zone for Hold
  - All-Assault outcome hash unchanged (`09ce3672…f7c9c4`).
  - Screenshots are in `ui_screens_v0_28/`.

## 0.27.0 — 2026-12-03

Reactions, step C of the team looks work. A concept sheet (`ui_screens_v0_26/concept_reactions.png`) showed six reactions. The user chose the three that read best at match size.

- **Hit flinch:** for 0.3 s after a bullet lands, the body twists away from the shooter, shifts a little away from the shot, and snaps its head back. A small spark shows on the side that was hit. It is read from `last_hit_time` and `last_hit_by`.
- **Reload:** while `reload` runs (7.5 s), the rifle swings across the chest. The free hand pulls the old magazine, fetches a fresh one from the hip, brings it up and seats it.
  - At the start, the spent magazine is thrown back and to the right. It drifts off spinning and fades over 2.5 s.
  - These magazines exist only in the drawing.
- **Medkit empty:** while a Healer restocks, the cross on the pack turns amber and blinks.
- **Not built** (shown on the sheet, too faint at match size): the badly-hurt look, sparks from a broken Tank shield, and a fist after a kill.
- **Drawing only:** `PoseTracker.reactions()` and `spent_mags()` read the world and keep their own memory, but never write to the world. Spin direction comes from the fighter number, not the random generator.
- **Validation:** 127 tests passed. New tests in `test_fighter_art.py` check that:
  - every reaction draws for every class
  - a flinch moves away from the shot
  - over 30 s the tracker reports flinches and reloads, drops magazines, and leaves fighters and the random state untouched

  All-Assault outcome hash unchanged (`09ce3672…f7c9c4`).

## 0.26.0 — 2026-12-02

Team kits, step A of the team looks work, built from the concept sheet the user approved (`ui_screens_v0_26/concept_team_kits.png`).

- **A kit per saved team:** colour (as before), a **trim colour** and a **helmet pattern**.
  - Trims: Dark (a darker shade of the team colour, the look before v0.26), White, Black, or any palette colour.
  - Patterns: stripe, split, chevron, band, dots, plain.
  - The trim shows on the helmet pattern and across the back of the shoulders.
- **Saved in `team_presets.json`** as optional `trim` and `pattern` fields (still schema 1). Teams saved before v0.26 keep working with Dark trim and a stripe. Changing the kit keeps the lineup revision, like a colour change.
- **Team builder:** the COLOUR button is now **KIT**. It opens one picker with:
  - a live preview (Assault, Healer and Tank at 3x and at true size)
  - the team colour swatches
  - the trims
  - the helmet patterns, each drawn in the team's kit

  The picker stays open while you choose and closes on a click outside. A trim too close to the team colour (distance under 90) is struck through and refused. Picking a colour that would hide the current trim resets the trim to Dark. Saved teams in the list show their trim as a ring around the colour dot.
- **In a match:** each side wears its kit. The clash rule is unchanged: if both teams are too alike, the right side moves to another colour. It keeps its trim and pattern, unless the trim would vanish on the new colour, in which case it falls back to Dark. Random drafts wear the Dark trim with a stripe. Tournament snapshots carry the kit with the team.
- **Tank plates:** on a team coloured like the usual gold plates (Gold), the Tank's shoulder plates turn silver so the class still shows.
- **Drawing only:** the kit never reaches the simulation.
- **Validation:** 124 tests passed. The new `test_team_kits.py` covers:
  - saving a kit without bumping the revision, and keeping it when it is left out
  - refusing bad trims and patterns, and an unknown pattern in the file
  - match kits following the clash rule
  - the pattern list matching the drawing code
  - silver Tank plates on Gold

  All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Screenshots are in `ui_screens_v0_26/`.

## 0.25.0 — 2026-12-02

Fighter bodies, step B of the team looks work. The user chose a top-down view (the match is watched from above) at size A, after two concept sheets: a side view, which was turned down, and the top-down one.

- **Bodies seen from above** (`fighter_art.py`) replace the circle with side marks:
  - a helmet in the team colour, with a trim stripe and a dark visor showing where the fighter looks
  - shoulders in the team colour
  - arms and weapon that follow the aim
  - legs that show the physics
- **Class shapes:**
  - Assault: long rifle and a slim pack.
  - Healer: white med-pack with a green cross on the back and a shorter carbine; reaches out an arm with the emitter while healing.
  - Tank: broader shoulders with gold shoulder plates, a forearm projector, and a bigger back pack.
- **Poses**, read from what the sim already tracks:
  - On a wall: legs point at the wall.
  - Catch: about 0.3 s after landing, legs compressed and a hand reaching to the wall.
  - Skid: while sliding, legs braced and a hand dragging.
  - Push-off: for 0.35 s after leaving a wall, body stretched along the flight path with the arms tucked.
  - Drifting: legs trail behind the motion.
  - Tumble: when spinning fast, arms and legs spread.
  - Down: limp and grey, fading out over 3 s, replacing the old cross.
  - Firing: muzzle flash and a small recoil.
  - Healing and shield up: shown on top of the current pose.
  - A hit still flashes the body white.
- **Kit:** each team has a main colour, a trim colour and a helmet pattern. For now every team uses its palette colour with a darker trim and a stripe. Step A will let teams choose the trim and a pattern (stripe, split, chevron, band, dots, plain), and the drawing code already supports them.
- **How it's drawn:** each body is drawn at 3x on a small surface, then scaled down for smooth edges, at about 0.2 ms per fighter. The `PoseTracker` only remembers when each fighter last changed state, for drawing. It never writes to the world.
- **Removed:** the green anchor tick and the separate rifle line. The legs and the drawn weapon now show both.
- **Validation:** 119 tests passed. The new `test_fighter_art.py` covers:
  - every class, pose and action draws at three scales
  - every kit pattern draws
  - the angle helper
  - over 12 simulated seconds, the tracker sees on-wall, push-off, drifting and catch poses and never changes a fighter or the random state

  All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Screenshots are in `ui_screens_v0_25/`.

## 0.24.0 — 2026-12-02

UI makeover, part U4 of 4: statistics screens. The user approved U3 and tournament mode. This completes the makeover.

- **Career statistics** (`stats_screen.py`) is now tabbed instead of one long text page:
  - **Players:** sortable table (click a heading; click again to reverse) with a soft bar behind every number, scaled to the column's best value. Players with fewer than 5 matches are marked with an amber *. Clicking a player opens a profile: class chips, rates against the average (white tick, green when better), the latest rating snapshot as bars, and a chart of their latest matches (damage per match, green if they survived, amber dots for kills, hover for details).
  - **Classes:** per-class table (damage, damage taken, kills, deaths, healing, self-heal, blocks, saves) and a stacked bar of time per intention for each class, with kills per match on each class.
  - **Arenas** and **Versions:** sortable tables with a comparison chart that follows the sorted column, with the overall average marked.
  - **Trend:** column chart over time, about 20 columns whatever the history length, with chips for Dmg/m, Hit%, K/m, Death% and Shots/m and a dashed line for the whole selection.
  - **Full report:** the previous text report, unchanged and scrollable.
- **Filter chips:** Partial rounds and Human-involved on/off, plus Version and Arena (click for next, right-click for previous). They apply to every tab, including the full report.
- **Team statistics:** title in the team's colour. Tabs: Overview (played / wins / draws / losses / win rate tiles, a win-draw-loss bar, form of the latest 20 matches with hover details, combat per minute, top players for the team in the team colour, results by opponent), Matches (newest first, result chips, opponent, arena, seed, revision, class letters, version), Players, Revisions, Arenas, Full report. `team_report` takes the version and arena filters too.
- **Fighter stats in a match (S):** team colour stripes, class letters, health bars, a bar behind hit rate and ratings, and ALIVE / DOWN chips. Rows stay where they were, so clicking a row still selects the fighter.
- Validation: 115 tests passed (new `test_stats_screen.py`: tables and sorting, player selection, version/arena chips, team overview and matches, every tab draws with and without records; `test_menu.py` reads the old text from the Full report tab). All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Screenshots in `ui_screens_v0_24/` taken from a sandbox copy of the user's history database.

## 0.23.0 — 2026-12-02

UI makeover, part U3 of 4 (menu and team builder), plus tournament mode. The user asked for a tournament mode: pick a few saved teams, play a league, and the best two meet in a final.

- **Team colours:** each saved team picks one of ten colours (Cyan, Coral, Lime, Sky, Rose, Gold, Teal, Magenta, Red, Ice), stored as `color` in `team_presets.json`. Changing only the colour keeps the lineup revision. If both teams in a match have similar colours, the right side switches to Coral, Cyan or the next colour that is far enough away (`theme.match_colors`). Arena, cards, scoreboard, tactics pills, summary and menus all use the resolved colours. A random side keeps Cyan / Coral.
- **Main menu:** arena cards show the real terrain in miniature (rocks, walls, each team's starting wall). A "Current match" panel shows both teams' names, colours and lineups with class letters. New Tournament button; an amber dot on it means a tournament is in progress.
- **Team builder:** the roster sorts by any column (click a heading; click again to reverse). Ratings sit on soft shaded bars. Saved presets show their colour dot. Lineup cards have a colour stripe and empty slots. A COLOUR button opens a ten-swatch picker; a dot marks colours used by other teams. Average-rating bars use the team colour. The side buttons read "Assign to left / right side" and "Random left / right"; NEXT MATCH shows both names in their match colours.
- **Tournament mode** (`tournament.py` rules and bookkeeping, `tournament_ui.py` screens):
  - Setup: pick 3–8 saved teams (teams that share players are refused), single or double league, and which arenas to rotate through (Expanse off by default).
  - League: everyone meets everyone (twice with sides swapped in a double league); sides balanced so each team starts on the left about half the time. Win 3, draw 1, loss 0. Ties: survivor difference, damage difference, head-to-head, then name.
  - Final: first against second. A drawn final is replayed with sides swapped, up to 3 replays; if still level, more damage in the last replay wins.
  - Each match can be watched in the arena (normal match screen, orders start Balanced and can be changed with the tactics pills) or simulated without drawing (one match or the rest of the league), with a progress bar in the fixture list. Only the first finish of a fixture counts; rematches never overwrite it.
  - Hub screen: league table (FINAL tags on the top two), fixture list with scores and arenas, next-match card, champion card when finished, Abandon (asks twice).
  - The tournament keeps snapshots of the teams as they were when it started, and is saved after every result in `tournament.json` next to `team_presets.json`, so it survives closing the game. Watched and simulated tournament matches go into career history like other matches when recording is on.
  - During a tournament match the top bar shows the stage, and the summary says "RESULT SAVED" with buttons back to the tournament table or the menu.
- Validation: 110 tests passed (new `test_tournament.py`: schedule and side balance, shared players, table + final + replay + champion, save/load, a real match recorded, colour clashes, colour saved without a new revision, setup → simulate league through the menu in a sandbox folder). All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Screenshots in `ui_screens_v0_23/` (menu, team builder with colour picker, tournament setup, league in progress, champion, match in team colours).

## 0.22.1 — 2026-12-02

Healer medkit fix (user's choice "Yes, recommended fix"): Healers kept drifting around with an empty medkit instead of letting it refill.

- An emptied medkit now **locks**: no beam and no self-heal until it has refilled to 30% (`RESTOCK_UNTIL`).
- While restocking, the medkit refills **twice as fast** when the Healer is anchored and not exposed (`RESTOCK_STILL`).
- New AI intention **Restock medkit**: a restocking Healer looks for cover, lands and holds still unless under fire (reasons: "holding still in cover to restock faster", "exposed, finding cover to restock", "landing to restock"). Teammates stop counting on it for healing meanwhile.
- Fighter cards and the inspector show an amber RESTOCK on the medkit bar. Telemetry adds `restocking`; career statistics add restock time, still time and restock count.
- Measured over the same matches, per Healer: share of time with a low medkit 36% → 21%, time completely empty 12.4 s → 2.7 s, medkit regenerated 15 → 72 HP, teammates healed 205 → 229 HP. Restocking takes 27% of alive time (13% anchored, 14% still drifting).
- Validation: 102 tests passed (new: empty medkit locks and refills faster when hidden; restocking Healer holds still in cover). All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Class-mix round robin re-run, same 810-match design:

  | Composition | Win% v0.20.1 → v0.22.1 | Loss% | Survivors |
  | --- | --- | --- | --- |
  | 3A+2H | 68.1 → 64.8 | 29.3 | 2.49 |
  | 3A+H+T | 60.7 → 61.5 | 33.7 | 2.21 |
  | 4A+H | 55.6 → 58.1 | 37.0 | 2.12 |
  | 5A | 38.5 → 39.3 | 59.6 | 1.05 |
  | 3A+2T | 38.1 → 34.4 | 61.9 | 1.02 |
  | 4A+T | 33.0 → 30.0 | 66.7 | 0.87 |

  - Healer: deaths 54% → 48%, teammates healed 272 → 302 HP/min, self-heal 68 → 80 HP/min, saves 1.04 → 1.2 per match, medkit regenerated 96 HP per match. Intentions: Heal teammate 31%, Restock medkit 25%.
  - Tank unchanged in itself (damage 270 per minute, deaths 66%); lineups with Tanks dropped a little because Healer lineups got stronger. A lone Tank is still weaker than a fifth Assault.

## 0.22.0 — 2026-12-02

UI makeover, part U2 of 4: the match screen. The user approved U1 and asked for two additions: team instructions usable during a match (small but noticeable), and the arena dials kept but made smaller and moved lower.

- **Top bar:** title with version and seed; scoreboard with each team's name, fighters still alive in large team-coloured numbers, and the match clock with LIVE / PAUSED / FINAL.
- **In-match tactics:** under the scoreboard each team has a CYAN / CORAL TACTICS tag and three pills (Mentality, Spacing, Support) showing the current setting with a team-coloured caret. Clicking a pill opens a three-option picker that applies at once (same `World.set_order` as the orders page). Hovering explains the setting. The pill outlines pulse gently until a picker has been opened once. Clicking the team tag opens the full orders page (G).
- **Arena picker:** the row of ten map buttons became one "ARENA / resets the match" pill with a dropdown list.
- **Sidebar:** status chip, speed -/+, close; Orders / Menu / Rifles buttons; ten fighter cards in two team groups (class letter, health bar, shield or medkit bar, HP, ammo or reload countdown, kills, YOU when played; eliminated cards dimmed); inspector for the selected fighter (intention, state, reason, HP / shield / medkit / ammo bars, kills, damage, hit rate, ratings, play button). The intention box no longer covers the arena.
- **Arena dials tucked away:** one "ARENA DIALS" line at the bottom of the sidebar shows all four values; clicking it opens the sliders just above it.
- **Wider windows:** the match screen's logical width grows with the window (`Painter.for_window(grow=True)`); the arena keeps the map's proportions and sits beside the sidebar, the pair centred. Menus keep 1440×860.
- **End-of-match summary:** result in the winner's colour, arena / time / seed, team-against-team bars for survivors, kills, damage, accuracy, healing and shield blocks, each team's top performer, and buttons for Rematch (R), New seed (N), Fighter stats (S) and Hide (H; H brings it back).
- **Clearer arena:** violet halo on the selected fighter (matching its card), soft team-coloured glow under every fighter.
- Validation: 100 tests passed (new `test_match_hud.py`: tactics pill and picker, arena picker, dials, click-away closing, wide-window painter). All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Screenshots in `ui_screens_v0_22/` (1440×860, 2560×1440, 2560×1080; tactics picker, dials open, summary).

## 0.21.0 — 2026-12-02

UI makeover, part U1 of 4: sharp drawing and a shared style kit. Choices agreed with the user: keep the dark sci-fi look with more colour and depth; per-team colours from a palette (U3); the arena grows on wide screens (U2); an end-of-match summary (U2); one part at a time with screenshots for approval.

- **Native-resolution drawing:** screens keep their 1440×860 layout coordinates but are painted straight onto the window at its real size by `paint.Painter` (uniform scale, centred, letterboxed when the window shape differs). Text is rendered at the scaled pixel size and line widths scale, so a maximised or 4K window is sharp instead of a stretched 1440×860 picture. The arena is drawn through a nested painter in world units; mouse clicks map back through the same transform.
- **`theme.py`:** one place for colours (layered navy surfaces, violet interface accent kept apart from the team colours, amber, good/danger), fonts (Bahnschrift for headings and controls, Consolas for numbers) and corner radius.
- **Shared components in `paint.py`:** buttons (normal / primary / danger, active toggles, hover and pressed states, drop shadow), panels with a top highlight, chips, bars, text inputs, background gradient.
- **Restyled screens (same layout and click areas):** match screen header, mentality and arena buttons, live alive counts, sidebar (status chip, sliders as bars with knobs, squad rows with hover), class chip in the inspector; menu with map cards that highlight on hover and primary/danger buttons; team builder rows, inputs, lineup cards, class chips and average-rating bars; team instructions panels with team-colour accents.
- **Performance readout:** drawn at the window's resolution; the scaling time is gone (nothing is stretched any more) and it shows the native scale. On menu pages it sits in the top-right corner, clear of the buttons.
- Validation: 97 tests passed. All-Assault outcome hash unchanged (`09ce3672…f7c9c4`); the UI touches no simulation code. Screenshots at 1440×860 and 2560×1440.

## 0.20.1 — 2026-12-02

Balance pass after the 2d class mix (user chose option 1).

- **Healer self-heal** now a quarter of beam rate (was half) and only after 2 s without taking damage (`Fighter.last_damage_time`, `SELF_HEAL_CALM`).
- **Tank shield AI:** raised to cover a teammate only while an enemy is actually in sight (remembered threats no longer hold it up); for itself only when below 35% health under fire (was below 50% or 2+ threats); still raised while reloading with enemies in sight.
- Validation: 97 tests passed (new: calm requirement for self-heal, Tank self-shield threshold). All-Assault outcome hash unchanged (`09ce3672…f7c9c4`). Class-mix round robin re-run, same 810-match design:

  | Composition | Win% v0.20.0 → v0.20.1 | Loss% | Survivors |
  | --- | --- | --- | --- |
  | 3A+2H | 77.4 → 68.1 | 30.4 | 2.48 |
  | 3A+H+T | 55.6 → 60.7 | 36.7 | 2.11 |
  | 4A+H | 61.5 → 55.6 | 42.6 | 1.90 |
  | 5A | 33.0 → 38.5 | 60.4 | 1.02 |
  | 3A+2T | 31.1 → 38.1 | 58.5 | 1.10 |
  | 4A+T | 30.7 → 33.0 | 65.6 | 0.92 |

  - Healer: self-heal 134 → 68 HP/min, deaths 39% → 54%, teammates healed 192 → 272 HP/min, saves 0.78 → 1.04 per match.
  - Tank: damage 203 → 269 per minute, shield up 32% → 17% of life, blocked 210 → 106 per minute, deaths 66% → 65%, breaks 0.02 per match.
  - Tank + Healer now beats a second Assault (3A+H+T 60.7% vs 4A+H 55.6%; head-to-head 26–26), but a lone Tank is still slightly worse than a fifth Assault (4A+T vs 5A 20–33).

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
