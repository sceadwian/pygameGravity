# Gravity Arena — Project Spec

Working title: **Gravity Arena**. Project folder: `pygameGravity`.

## Vision

A 2D zero-gravity combat management game. Two teams each field five fighters and keep five substitutes. The manager selects players, roles, tactics, and substitutions; autonomous fighters execute those decisions through physical movement and combat.

Pillars, islands, and arena walls provide cover and anchors. Fighters launch from surfaces, drift, grapple, and catch new surfaces. Committing to a trajectory creates risk. Coordinated attacks, interceptions, failed catches, and physical rescues create the drama.

The eventual roster includes Assault, Healer, Melee, Tank, Grenadier, Shock, Sniper, and Slinger. Each has two standard attacks and one cooldown-limited power move. Combat should communicate force through recoil, impacts, directional blood effects, and restrained camera shake for large explosions. Exact balance and match objectives will be developed after movement is proven.

## Core design priorities

- **Enjoyable to watch:** readable anticipation, commitment, impact, and recovery.
- **Meaningful physics:** momentum and terrain affect decisions; midflight steering cannot erase a bad launch.
- **Distinct players:** ability determines execution; personality determines choices. Higher aggression is not automatically better.
- **Understandable autonomy:** show what a fighter intends to do and why a mistake occurred.
- **Create by observing:** adjust or randomize a player, watch a short audition, and save the behavior you like.

## Current development plan — decision-led management

**Destruction correction (v0.12.0):** obstacles must lose local material, not shrink uniformly or move their centers. Pixel masks now preserve the original bounds while rifle impacts carve small craters. Repeated damage can open uneven channels and sever sections, which detach as cosmetic floating debris. Remaining material governs cover, bullets, launch planning, and body collisions. Extend the same carving mechanism to larger explosive radii later; physical debris collisions and material-specific fracture are not implemented yet.

**Class ability candidate — Tank ram:** consider a committed body/shield charge that physically rams opponents, dislodges anchors, and opens space. Evaluate during Stage 2's Tank prototype and develop as a distinct cooldown move during Stage 6. Keep Extraction as an existing candidate; decide whether ram replaces a standard attack or becomes an alternative power/loadout rather than silently granting an extra ability. Design around mass, relative velocity, approach angle, wind-up, limited steering, recoil, recovery, and counterplay through dodging or bracing. Later assess interaction with weakened terrain and coordinated set plays. This is a planned ability, not active gameplay.

**Longitudinal metrics:** retain per-character observations across matches by immutable ID, with attribute snapshots, engine version, map, seed, team context, manual control, and completion status. Compare weighted hit rates, survival, damage, and movement outcomes; use controlled experiments to investigate attribute effects rather than assuming correlations are causal. The initial SQLite history/reader is implemented in v0.10.0; deeper comparison dashboards and experimental sweeps are future work.

**Destructible terrain:** rifle impacts remove local chunks and change physical cover during the round. v0.12.0 replaced the earlier shrinking-circle approximation with pixel-mask craters and detached cosmetic flakes. v0.13.0 extends the same collision, cover, and carving rules to polygon walls and angular islands. Before explosives, evaluate material durability, larger blast removal, collision stability, and AI re-evaluation when anchors disappear. Keep terrain changes observable in telemetry and reset maps at the start of each match.

**Arena variety and navigation (v0.13.0):** retain the original five arenas and add Bastion (L walls), Switchback (broad staggered corridors), Harbour (roomy open bays), Crossfire (broken partitions), and Shatterbelt (angular islands). Provide enough clearance for imperfect landings, body collisions, and exits from temporary cover. Future navigation work should assess routes around walls and choose sheltered reload anchors deliberately; current AI still makes local launch choices. Avoid tiny pockets that trap fighters. Use these maps as repeatable scenarios before adding more terrain complexity.

**Main menu and feedback (v0.13.0):** map previews, start/resume, new seeded roster, quit, and a saved career-statistics page. Freeze simulation while browsing; begin telemetry only when play starts. Statistics compile multiple matches with explicit partial-round and human-play filters. Keep the separate telemetry reader for more detailed filtering. Later add team selection, roles, tactics, and the player workshop here as those systems become available.

This sequence supersedes the original phase ordering retained below. The existing 5v5 physics, rifles, characters, manual takeover, five maps, and playback tools are the working foundation.

| Stage | Deliverable | Acceptance checkpoint |
| --- | --- | --- |
| 1. Situational awareness and intentions — done (v0.16.0) | Engage, reposition, reload safely, withdraw; assess health, ammo, exposure, nearby support, and reachable anchors. Add team mentality controls and explanations. | A low-ammo, exposed fighter tries to reach cover and reload. Decisions remain stable long enough to read; failed execution remains possible. |
| 2. Three complementary classes — active (2a v0.17.0, 2b v0.18.0, 2c v0.19.0, 2d v0.20.0 done) | Assault, Tank, Healer, initially one defining capability each: rifle pressure, shielding (extraction deferred), healing. | The abilities create meaningful support and rescue choices without replacing the physics. |
| 3. Team responsibilities — done (3a v0.28.0, 3b v0.29.0, 3c v0.30.0, 3d v0.31.0) | Assign holding, advancing, flanking, escorting, and supporting responsibilities. Add formation/spacing preferences and shared advance/withdraw signals. | Teammates preserve useful relationships instead of making five unrelated decisions. |
| 4. Personality and audition workshop | Tune aggression, patience, discipline, loyalty, risk judgment, and execution skills; save characters and repeat scenarios. | Distinct styles are recognizable in comparable auditions, including mistakes and tradeoffs. |
| 5. Objectives and management | Movement-driving objectives, lineup selection, five substitutes, tactical instructions, substitutions, and match reports. | Different compositions and styles reward different management; passive hiding cannot win indefinitely. |
| 5b. Relationships, chemistry, and practiced plays | Persistent pair relationships built through shared team experience; modest coordination benefits; prototype rehearsed two-character plays before squad-wide set plays. | Familiar partners coordinate visibly better in comparable situations without becoming universally stronger or executing guaranteed successes. |
| 6. Roster and presentation expansion | Add Melee, Shock, Sniper, Grenadier, Slinger; complete attacks and powers, then deepen sound, impacts, and animation. | Each addition changes tactics and remains readable. |

### Manager influence and class/role policy

Use this hierarchy: **team plan → assigned responsibility → situational judgment → chosen action → physical execution**. Team instructions influence preferences and risk tolerance; they do not guarantee perfect obedience or execution. Start with independently selectable Defensive, Balanced, and Aggressive mentalities for each squad. Later add spacing, preferred engagement distance, pressure, and regrouping instructions, exposing only controls that have implemented effects.

**Class and role are different:** class defines equipment/abilities; role defines responsibility. For example, an Assault could hold a lane, advance, or escort. A Tank can hold ground or support an advance. Roles must respect capabilities: assigning “healer” to a rifle fighter cannot grant healing.

**The manager chooses the composition and role counts.** Do not require one tank, one healer, or fixed role slots. Permit duplicates and unconventional five-fighter lineups; show advisory warnings for missing capabilities or conflicting instructions rather than enforcing quotas. Offer optional balanced presets and automatic role suggestions. Class selection comes in Stage 2; editable responsibilities in Stage 3; full lineup/bench management in Stage 5. Neither class selection nor role assignment is implemented by the current mentality buttons.

### Stage 2 decisions (agreed 2026-12-01)

Increments: **2a** class setup (v0.17.0, done) → **2b** Healer (v0.18.0, done: 280-unit beam, 200–400 HP medkit, 16–32 HP/s, 12-round sidearm) → **2c** Tank (v0.19.0, done: one-way 300–600 HP front shield, mass 1.6–2.0, 15% slower launches) → **2d** class-mix measurement (both sides swapped; doubles as the Cyan/Coral bias check).

| Topic | Decision |
| --- | --- |
| Healer range | Short **healing beam** across a gap with line of sight (Overwatch Mercy-like), not touch range. |
| Healer weapon | A **weak sidearm** instead of the rifle. |
| Healing limit | **Medkit pool per round, about 300 HP**, actual size from the character's attributes. |
| Tank shield | **Front shield with its own HP**; no firing while raised; Tanks are **heavier** (collisions and launches). |
| Tank details (agreed for v0.19.0) | One-way: enemy fire blocked, teammates shoot through. Arc covers the Tank plus one teammate tucked behind. Shield 300–600 HP by tank fit, recharges once lowered, 5 s lockout when broken. Reloading behind the raised shield allowed. Mass 1.6–2.0 by strength, 15% slower launches, harder to knock loose. No extra health. Hold **E** (shared class-ability key). Rifle for now; a different Tank weapon may be revisited later. |
| Extraction | Deferred until after Stage 2. The ram also stays a later candidate. |
| Stats and abilities | Ability strength comes from the character's attributes, so some characters make good Assaults, some good Healers, some good Tanks. Class fit ratings (v0.17.0): Assault = dexterity, perception, composure, agility, courage, aggression; Healer = empathy, technical aptitude, focus, composure; Tank = strength, resilience, courage, loyalty. |
| Random drafts | **User's choice** in the team builder: All Assault (comparable with older history, default) or Mixed by fit (best healer fit → Healer, best remaining tank fit → Tank, rest Assault). |

| v0.20.0 adjustments (agreed 2026-12-01) | Shield average 200 HP (130–270). Healer option A: medkit regenerates 3–5 HP/s after 3 s unused; Healer self-heals at half beam rate from the medkit. Bastion/Harbour walls halved to 11 units. Career statistics per minute. Expanded class telemetry. Performance readout (F3). v0.20.1 (option 1): Healer self-heal at quarter rate after 2 s without damage; Tank shield mainly for teammates, for itself only below 35% health under fire, lowered when no enemy is in sight. |

Class fit is advisory only: any player can take any class, duplicates allowed, no quotas.

**Next after Stage 2 (user's priority, 2026-12-01):** a **UI makeover** (more colours, better layout, drawing at the window's native resolution so a maximised window stays sharp), then a **tournament mode** built on saved presets and class choices.

**UI makeover plan (agreed 2026-12-02):** dark sci-fi kept, more colour and depth; each saved team picks its own colour from about 10, clashes prevented; the arena grows on wide screens; end-of-match summary; delivered in four parts, each approved from screenshots:
- **U1 (v0.21.0, done):** native-resolution drawing (`paint.Painter`), `theme.py`, shared buttons/panels/chips/bars/inputs with hover, Bahnschrift + Consolas, all screens restyled on their existing layouts.
- **U2 (v0.22.0, done):** match screen — scoreboard top bar, in-match tactics pills (user request), arena picker dropdown, sidebar with fighter cards and inspector (sections instead of tabs), arena dials folded into one line (user request), selected-fighter halo, end-of-match summary, wider layout on wide windows.
- **U3 (v0.23.0, done):** menu with real-terrain map cards and a match-up panel; team builder with sortable roster, rating bars, lineup cards, team-colour picker (10 colours, clash resolved per match by switching the right side).
- **Stage 3 plan (agreed 2026-12-03):** six roles: Free (the old behaviour, the default), Hold, Advance, Flank, Escort (with a partner) and Support. There is also a shared team call (Push / Hold / Fall back, held at least 4 s, with thresholds set by mentality). Roles are edited in the team builder and saved per team without a new revision; random drafts stay Free, so the replay hash holds. Steps:
  - **3a (v0.28.0, done):** roles saved, builder chip, Auto roles and warnings, plus Hold, Advance and Support behaviour, role shapes, reasons and the Hold zone outline.
  - **3b (v0.29.0, done):** Flank (side-lane pressure in a top / bottom lane; v0.29.1 found crossfire tuning does not pay) and Escort (partner saved per team, right-click to choose, covers and shields its partner first, Free once the partner is down); Auto roles uses all six roles; lanes and escort links in the D overlay. Roles stay builder-only (mid-match role changes discussed, left for later).
  - **3c (v0.30.0, done):** team call Push / Hold / Fall back from strength (health, with reloading or low-ammo fighters counting 70%), mentality thresholds, held at least 4 s with a 0.1 margin; everyone follows it (Free too), roles shape how; Auto for teams with roles, Off for random drafts and all-Free teams (Off = old behaviour); chip under the team name, sidebar header, inspector; Auto / Off row in G.
  - **3d (v0.31.0, done):** `role_sweep.py` headless sweeps (nine setups, same seeds, sides swapped, report in `sweep_results/`) comparing teams with roles to all-Free teams, plus new telemetry: time on task per role, escort distance, crossfire angle, team-call time, losses and changes; BY ROLE and BY TEAM CALL tables. Stage 3 complete.
- **Team looks, step C (v0.27.0, done):** reactions: hit flinch (direction from the shooter), reload hands with a spent magazine drifting away, blinking amber cross on an empty medkit. Hurt look, broken-shield sparks and kill fist were sketched but left out (too faint at match size). Drawing only.
- **Team looks, step A (v0.26.0, done):** team kits: colour + trim (Dark, White, Black, palette) + helmet pattern (stripe, split, chevron, band, dots, plain), saved as optional preset fields, chosen in the builder's KIT picker with a live preview; trims too close to the team colour refused; clash rule unchanged, the moved side keeps trim and pattern; silver Tank plates on Gold teams. Drawing only. Step C (finer reactions: flinches, reload hands) can follow.
- **Team looks, step B (v0.25.0, done):** top-down bodies (helmet + visor, shoulders, arms and weapon following the aim, class gear on the back), legs driven by existing movement states (anchored, catch, skid, push-off, drift, tumble, down), size A. Drawing only, never feeding back into the simulation. Step A (team kits: trim colour + helmet pattern chosen per team, kit clash check) is next when wanted; finer reactions (flinches, reload hands) can follow.
- **U4 (v0.24.0, done):** statistics screens as tabs with sortable tables (bars in the cells), filter chips (partial, human-involved, version, arena), player profile, class intention bars, trend chart, team overview with form and results by opponent; the old text report kept as the last tab.

**Healer medkit restock (v0.22.1, user approved):** an emptied medkit locks beam and self-heal until 30%; refill doubles while anchored and not exposed; AI intention "Restock medkit" seeks cover and holds still.

**Tournament mode (v0.23.0, user request 2026-12-02):** 3–8 saved teams, no shared players; single or double round-robin league; win 3 / draw 1 / loss 0; ties by survivor difference, damage difference, head-to-head, name; final between the top two, a drawn final replayed with sides swapped up to 3 times, then more damage wins. Arenas rotate through a chosen list, seeds count up. Matches watched (orders reset to Balanced) or simulated without drawing; the first finish counts. Team snapshots and results in `tournament.json`. Possible later: knockout brackets, best-of-three finals, bench players, season history.

### Relationships and practiced plays — future consideration

**User priority:** characters who play together frequently should develop relationships and familiarity that modestly improve their joint strategy. They learn to anticipate each other's movement and intentions, coordinate timing, and plan plays together. Consider manager-designed or selected set plays once coordinated actions exist.

**Timing:** establish the shared-action hooks in Stage 3 (team responsibilities); revisit personality compatibility in Stage 4; implement persistent relationship growth in Stage 5b, after stable squads, lineup history, and save-state persistence exist. Do not add passive statistical bonuses to the current random-roster sandbox as a substitute for coordination.

- Track meaningful shared participation and coordinated actions by persistent character-ID pair. Store relationship/progression data in simulation saves, separately from the canonical character CSV. Distinguish tactical familiarity from friendship or trust; their exact interaction remains a design question.
- Prefer small, bounded coordination benefits: better prediction of a partner's launch, more consistent staggered reloads, quicker responses to support requests, and tighter attack/rescue timing. Avoid blanket damage, health, or accuracy boosts.
- Start with a two-fighter play such as **cover my reload**, **hold while I cross**, or **draw attention then flank**. Later consider manager-assigned set plays with participants, roles, triggers, stages, and abort conditions.
- Rehearsal can improve timing and reliability, but geometry, momentum, enemy action, injuries, and poor judgment can still interrupt a play. Familiarity must not bypass physics, grant knowledge of unseen opponents, or guarantee success.
- Expose relationship development and play familiarity to the manager. Use telemetry to compare familiar and unfamiliar pairs, tracking support response time, synchronized actions, and failed/aborted plays.
- Decide through testing: growth rate and cap, diminishing returns, persistence through transfers, decay during separation, trust after failures, personality compatibility, and whether specific plays need separate practice. Avoid making established pairs so strong that substitutes and new recruits become unusable.

### Stage 1 implementation and limits

**v0.16.0 awareness pass:** perception uses a 110° half-angle view cone plus a 220-unit all-round near sense; noticed enemies stay known for two seconds; AI rifles target only known enemies. Hits reveal the shooter, trigger an immediate reassessment, and a surprise hit may break commitment. Engage and Reposition are held for at least 2.5 s. Exposure metrics still use all enemies in line of sight. Flanking is now possible; whether teams should deliberately use it belongs to Stage 3.

The initial evaluator runs about every 0.35 simulated seconds, with a minimum 0.9-second commitment and a switching margin; empty magazines and critical danger may interrupt. Visible threats within 900 units, nearby allies, health, ammunition, and terrain visibility feed intention scores. Defensive mentality favors earlier reloads, withdrawal, longer firing distances, and lower exposure; Aggressive favors engagement and shorter distances. Individual aggression and judgment still influence execution/choices.

Reachable first-contact anchors are scored for visibility to known threats, distance from threats, and travel cost. Cover-seeking uses only current local observations, not all enemies across the map. Local memory, covering fire and two-leg planning are now implemented; full-map pathfinding and projectile prediction remain future work. Momentum is never cancelled to satisfy an intention. A fighter may miss a catch or have to finish an unsafe drift before acting.

Low-ammo fighters seek cover before requesting a reload, conserve rounds except against close threats, and hold a safe anchor during reloading. If cover is not reached after three seconds, they commit to a reload anyway; empty rifles reload immediately. The selected fighter displays its intention and reason. Manual control overrides autonomous intentions; rifles-off mode retains the crossing exercise. Mentalities persist through rematches and map changes.

## Original foundation plan — movement audition lab

Build a small, playable desktop sandbox for creating and evaluating autonomous fighters. This phase proves movement and behavioral differences before introducing combat or team management.

**Starting scope, updated November 29, 2026:** begin with two squads of five moving back and forth, rather than one fighter. Include player-to-player collisions, momentum transfer, surface grip, arrival-angle-dependent catches, sliding, and bouncing. First tune shared physics in this busy environment; individual player creation and grappling follow later. No weapons in this increment.

**Follow-up experiment:** add a simple automatic rifle to the 5-versus-5 sandbox to evaluate shooting alongside movement. Include three-round bursts, physical bullets blocked by terrain, drift recoil, hit feedback, 30-round magazines, and reloads. Keep all ten fighters active using hit counters without eliminations; allow rifles to be toggled off. This is an early exception to the weapons deferral below, not the full class or health system.

**Current extension, superseding training-only rules:** derive arena ratings from the universal character CSV without modifying it. Add health, damage, deaths lasting the round, elimination results, and a character/match statistics panel. Slow burst pacing and derive reload speed, movement skills, aim, and durability from the master ratings. See `CHARACTER_STATS.md` for implemented formulas, controls, and measured pacing. Roles, healing, headshots, and tactical combat movement remain later work.

**Facing and arena variety:** rifles aim only in the front 180 degrees relative to visible body orientation, with gradual turning to acquire rear targets. Keep an always-visible ten-fighter table of health, shots, and actual hit rate. Offer the original Crossroads plus Twin Moons, Slalom, and Debris Field; map changes restart the same seeded matchup for comparison.

**Interactive play and larger arenas:** allow takeover of one living fighter with manual aiming, firing, surface launch, and limited thruster correction under the same physics/combat rules. Add screen-readable ammunition counts and adjustable slow motion down to 0.1x. Arena 5, Expanse, doubles both dimensions without increasing movement speed or weapon range; the whole map fits into the viewport and mouse controls account for that scale.

### What we will build

1. **Arena:** one readable map with boundary walls and several fixed obstacles, leaving clear routes and risky crossings.
2. **Physical fighter:** visible orientation and velocity; surface attachment, deliberate push-off, free drift, limited correction, collision, and surface catching. Approach speed, angle, and grip affect whether a landing sticks, slips, or bounces.
3. **Grappling:** visible cable, restricted reach, attachment to valid terrain, tension that redirects momentum, and release. Grapples must respect obstacles and cannot act as teleportation.
4. **Autonomous movement:** select reachable surface destinations, launch, attempt a catch, recover from mistakes, and continue exploring. Begin with a simple, inspectable decision system.
5. **Live dials:** launch precision, grip, grapple skill, movement judgment, movement aggression, and preferred travel distance. Add brief explanations of what each dial changes. Shooting, teamwork, and rescue traits arrive when their behaviors can actually be demonstrated.
6. **Audition controls:** pause, normal speed, slow motion, fast-forward, restart with the same seed, new seed, and randomize candidate. Restart preserves the selected attributes; randomizing attributes is a separate action.
7. **Player persistence:** name and save a candidate to a versioned JSON file, then load it with the same attributes. Store the audition seed and scenario settings so comparisons are reproducible.
8. **Feedback:** optional destination, trajectory, velocity, grapple, and intention overlays; compact counts for launches, successful catches, failed catches, and time drifting. Metrics explain behavior rather than declare one personality the winner.

### How we will develop it

- Use **Python + pygame-ce**, with the existing project-local `.venv`.
- Keep simulation state and update logic separate from rendering, UI, and player-file storage. Start with a few small modules, not a large framework.
- Advance physics with a fixed timestep and seeded randomness. Playback speed changes how many simulation steps run, not the size of each step. Keep render effects out of the simulation's random sequence.
- Use simple custom 2D collision and movement rules first. Tune for believable, readable behavior rather than strict realism.
- Build in small runnable increments and watch each one before adding another system.
- Use focused automated checks for collision edge cases, repeatable seeded runs, and save/load round trips. Assess movement feel through actual playback.

### Build order and review gates

| Increment | Deliverable | What we review |
| --- | --- | --- |
| 1. Physics playground | Arena, two squads of five, autonomous crossing routes, launch/drift/body collisions/catches, shared physics sliders | Do movement and failed landings look convincing and remain stable with ten bodies? |
| 2. Autonomous audition | Destination selection, movement dials, intentions, repeatable restart | Do different candidates make visibly different choices and recover from mistakes? |
| 3. Grappling | Cable attachment, tension, swing, release, AI use | Does grappling create useful terrain interactions without removing commitment? |
| 4. Player workshop | Sliders, randomization, playback speeds, save/load, audition metrics | Can the user quickly discover, compare, and keep a distinctive player? |

### Focus and completion criteria

Prioritize movement feel, visible personality, readable decisions, and a quick edit/watch/repeat loop. Use simple shapes and clear animation before detailed artwork.

Phase 1 is complete when:

- A fighter can repeatedly launch, drift, catch, grapple, and recover without escaping the arena, passing through terrain, or remaining permanently stuck.
- Low and high skill settings produce recognizable execution differences; cautious and aggressive settings produce recognizable choice differences.
- The same candidate, seed, scenario, and simulation version reproduce the same run, including at different playback speeds when no live edits occur.
- Saving and loading preserves a candidate's attributes, and the controls make experimentation straightforward.
- A several-minute audition remains responsive and interesting enough to watch. Review this with the user before expanding scope.

### Explicitly outside Phase 1

Weapons, health, blood, explosions, class abilities, teammate rescue, full matches, benches, substitutions, progression, networking, and polished art/audio. These remain part of the wider vision; they should build on movement that already works.

## After Phase 1

**Saved team foundation (v0.14.0):** a main-menu team builder selects five active competitors by immutable character ID, saves named presets, assigns either match side, and compares ratings and historical performance. Match snapshots preserve team identity, lineup revision, membership, and opponent name. Results count once per match; unfinished matches do not become draws or losses. Presets survive restarts and never modify the source character CSV. Keep five-player lineups for the current engine; expand to benches/substitutions when those mechanics exist. This supplies team identity for the planned relationships and set-play work without granting chemistry bonuses yet.

Add a small combat audition with a target opponent and endangered teammate to develop aim, recoil, aggression under fire, awareness, and rescue behavior. Then build a three-versus-three match with Assault, Tank, and Healer before expanding to the complete roster and five-versus-five management game. Choose a movement-driving match objective during the small-team prototype.

## Tactical teamwork and thinner walls (v0.15.0)

Open **Team instructions** in the menu or press **G** during play. Choose mentality, Compact/Balanced/Wide spacing, and Independent/Balanced/Supportive support priority per side. Instructions survive rematches and map changes; saved presets still store players only. Menus pause play.

Fighters can cover reloading/endangered teammates, regroup when locally outnumbered, and seek clearer firing angles. Optional reload staggering lasts roughly 2.5 seconds, checked at the next 0.35-second assessment. Urgent needs override it. Sightings and nearby teammate reports retain last-seen positions for two seconds. Bounded two-leg anchor planning uses actual terrain; D shows intended next legs and support links. Landings remain imperfect and plans are reassessed; this is not full-map pathfinding.

Team statistics and telemetry now include exposed/isolated time, reload damage, isolated deaths, successful regrouping and covering activity. Instruction comparisons label mixed-order runs; older records are excluded from new metric denominators. These are descriptive measures, not balance conclusions.

Harbour and Bastion wall strips are now about **22 units thick instead of 45**. Repeated localized rifle impacts can bore a firing channel. The impact that removes material stops; subsequent bullets can pass through. Harbour's separate square islands retain their size.
