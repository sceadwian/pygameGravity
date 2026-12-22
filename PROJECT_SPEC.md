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
| 2. Three complementary classes — done (2a v0.17.0, 2b v0.18.0, 2c v0.19.0, 2d v0.20.0) | Assault, Tank, Healer, initially one defining capability each: rifle pressure, shielding (extraction deferred), healing. | The abilities create meaningful support and rescue choices without replacing the physics. |
| 3. Team responsibilities — done (3a v0.28.0, 3b v0.29.0, 3c v0.30.0, 3d v0.31.0) | Assign holding, advancing, flanking, escorting, and supporting responsibilities. Add formation/spacing preferences and shared advance/withdraw signals. | Teammates preserve useful relationships instead of making five unrelated decisions. |
| 4. Personality — done (4a + 4c v0.32.0; 4b workshop dropped) | Aggression, subtle patience, risk judgment, and panic when nearly dead for low discipline + composure. Every fighter follows orders otherwise; loyalty is not used. | Distinct styles show in the trait sweep, including mistakes and tradeoffs, and no trait breaks a character. |
| 5. Objectives and management — complete, approved 2026-12-06 (5a v0.33.0, 5b v0.34.0, 5c v0.35.0, 5d v0.36.0, 5e v0.37.0) | Match modes (Elimination; Core as a second mode), three-round matches scored by survivor points, five starters and three substitutes, substitutions between rounds, tactical instructions, and match reports. | Different compositions and styles reward different management; passive hiding cannot win indefinitely. |
| Relationships, chemistry, and practiced plays — moved to a future career mode (user 2026-12-06) | Persistent pair relationships built through shared team experience; modest coordination benefits; prototype rehearsed two-character plays before squad-wide set plays. | Familiar partners coordinate visibly better in comparable situations without becoming universally stronger or executing guaranteed successes. |
| 6. Roster and presentation expansion — active (6a Sniper v0.38.0, 6b Grenadier v0.39.0, 6c Melee v0.40.1, 6d Shock v0.41.0, 6e Slinger v0.42.1; 6f step 1 v0.43.0, step 3 class sweep v0.44.0, step 4 Melee v0.45.0, Slinger v0.46.0; 6g sound v0.49.0, sound pass v0.60.0, approved 2026-12-09; stall fixes v0.61.0, approved 2026-12-11; impacts v0.62.0, approved 2026-12-12; animation v0.63.0, approved 2026-12-12) | Add Melee, Shock, Sniper, Grenadier, Slinger; complete attacks and powers, then deepen sound, impacts, and animation. | Each addition changes tactics and remains readable. |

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
| Random drafts | **User's choice** in the team builder: All Assault (comparable with older history, default) or Mixed by fit (best healer fit → Healer, best remaining tank fit → Tank, the other three their best attack class, at most one of each but Assault; v0.43). |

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

### Stage 4 decisions (agreed 2026-12-05)

| Topic | Decision |
| --- | --- |
| Which traits | Only where they make sense; the roster CSV is shared with other projects, so unused columns are fine. Aggression and risk judgment stay as they were. |
| Patience | Subtle: commitment time and anchor wait stretch at most 15% either way, switch margin 5-11 (8 average). It must never make a character stuck. |
| Obedience | Every fighter follows its role and the team call. Discipline and loyalty do not affect obedience; loyalty is not used. |
| Panic | Discipline + composure (half each, "steadiness") matter only when cornered: under 20% health with an enemy within 600. Below 50 steadiness, one roll per cornered spell, up to 40% at the lowest; aggression 50+ charges the nearest enemy, others bolt into the open. Lasts up to 5 s. |
| Who | Every AI fighter, random drafts included; new replay fingerprint. `World(personality=False)` replays v0.31 exactly. |
| 4b audition workshop | Dropped: characters are made and edited in the shared CSV. A small fixed test scene (1 v 1 or 1 v 2) may come later if wanted. |
| 4c trait sweep | Kept, to understand the engine: `trait_sweep.py` plays the same seeds with personality on and off. |

### Stage 5 decisions (agreed 2026-12-05)

| Topic | Decision |
| --- | --- |
| Squad | Five starters and up to three substitutes (not five). |
| Substitutions | Only between rounds; matches are too short for substitutions during a round. |
| Health | Every round starts at full health. |
| Modes | Elimination (today's game) stays the main mode; Core (a zone to control) is a second mode. Mode and format are picked before a match. Core (built 2026-12-06): a central zone opens at 30 s; a team scores control while only it is inside; 25 s of control or an elimination wins; at the time limit more control wins, level control is a draw (timings kept as agreed after measuring, user 2026-12-06). Fighters weigh the Core more as time passes and when behind; an Auto team call pushes when behind on the Core. |
| Format | Single round (today) or three rounds. Elimination with a single round must play exactly as before. Sides do not swap between rounds (built 2026-12-06: keeps colours and names fixed; user confirmed 2026-12-06 to keep it simple). |
| Three-round scoring | All three rounds are always played. Survivor points: the round winner scores one point per fighter left (1-5), the loser 0, a drawn round 0-0. More points wins the match; equal points is a draw. Tournaments keep 3/1/0 with point difference as the tiebreak. Plain round scores (2:0, 2:1, 1:1) were too samey. |
| Steps | 5a bench (v0.33.0, done); 5b three rounds, the round break and the format picker (v0.34.0, done); 5c Core mode and the mode picker (v0.35.0, done); 5d match report (v0.36.0, done; three-round matches count once in team records); 5e management sweep (v0.37.0, done: four builds x three styles in both modes; composition, style and roles all measurably matter, Core mostly decided by elimination, Defensive teams concede the Core). Relationships come after. |

### Stage 6 decisions (agreed 2026-12-06)

| Topic | Decision |
| --- | --- |
| Order | Relationships wait for a career mode (below); Stage 6 comes next. |
| Steps | One class per step, like Stage 2: 6a Sniper (v0.38.0, done; balance left for 6f, once the other classes are in, user 2026-12-06), 6b Grenadier (v0.39.0, done, approved 2026-12-06; friendly fire does a third of the damage, user 2026-12-06; balance left for 6f), 6c Melee (v0.40.0, built; blade only, no sidearm, user 2026-12-06; v0.40.1 mid-air lunge dash + 30% armour against guns and blasts, user 2026-12-06; done, approved 2026-12-06; balance left for 6f), 6d Shock (v0.41.0, done, approved 2026-12-07; design approved 2026-12-06: arc projector, jolt 0.8 s, guard 1.2 s, no chain arc; balance left for 6f), 6e Slinger (v0.42.0, built; design approved 2026-12-07 with the review changes: pry out of the surface, 0.6 s stagger, no wall slam for now, sharper targets, 15-22 damage; fit attributes shared with no other class, user 2026-12-07; v0.42.1 tuning, user 2026-12-07: every slug hit staggers, slug speed 1000, Healer jolt: beam cut 1.5 s and 30 medkit HP spilled, refill timer not restarted, beaming Healers targeted first), 6f class-mix sweep (plan agreed 2026-12-07: step 1 auto roles + "Mixed by fit" for all classes, v0.43.0; then a class-vs-class sweep where every team has at least one Tank and one Healer (user rule; `class_sweep.py`, v0.44.0, approved 2026-12-07: ten entrants round-robin, both modes, players and sides traded); then tune outliers one at a time with a sandbox comparison (user 2026-12-07: Melee first, v0.45.0 variant A: lunge every 2 s, a landed strike readies the next lunge within 1 s; then (user 2026-12-07) the Slinger, v0.46.0 wall slam; two Grenadiers not tuned (the user would not encourage that build); then a fresh class sweep to re-check two Healers and the Sniper: v0.46.0 sweep, every build 44-56% but two Grenadiers 41%; tuning closed by the user 2026-12-08; then the per-class attribute review: v0.47.0, the user's fits (almost no shared attributes) and +1 health per attribute above 90); no fit rework now: after 6f the user goes through which attributes matter for each class), then presentation: generated sound (6g, v0.49.0: design approved by the user 2026-12-08; O mutes because M is next arena), impacts, animation. |
| Every class | A fit from attributes already in the roster CSV (never written), its own look and builder icon, AI that suits it, tests, and a short sweep against the existing classes. The replay hash must stay the same for lineups without the new class. |
| Classes (proposed) | Grenadier (built): grenades fly straight, bounce off rock, explode on a fuse or on touching an enemy (friendly damage at a third, knockback, craters). Melee (built): no gun; lunges at an enemy within 380 from a surface or as a mid-air dash (x1.4 launch speed, every 4 s), takes 30% less gun and blast damage, and strikes on body contact, damage from closing speed; a raised Tank shield takes the blow. Shock (built): an instant arc (reach 300, six per cell, 14-20 damage) that jolts the target: no firing, launching or raising a shield for 0.8 s, then 1.2 s before it can be jolted again; a raised Tank shield takes it. Slinger (built): slugs (1000 speed since v0.42.1, reach 650, eight per load, 15-22 damage) pry an anchored light fighter loose, out of its surface and sideways along the slug, and it cannot catch a surface for 0.6 s; braced Tanks hold and a raised shield stops slugs; a drifting fighter is shoved and, since v0.42.1, cannot catch a surface for 0.6 s either; a hit Healer loses its beam for 1.5 s and 30 medkit HP. A wall slam was left out at first; it came back in 6f (v0.46.0): a staggered fighter hitting rock at 120+ takes 15-30, once per slug. |

### Career mode

**Steps (design approved by the user 2026-12-08):** C1 save + league + seasons (v0.50.0: 8-16 clubs, the player picks the club to control, the user's saved teams join as clubs and new clubs fill the league; squads 5 + 3, or 5 + 2 at 16 clubs because the roster has 123 characters), C2 money and contracts (v0.52.0, rules set by the user 2026-12-08: a fee paid every season, lower per season on 1-4 season contracts, the club bound to the player until the contract ends; price from the mean of 8 user-picked attributes; squads of 6-8; signing before and during the season, contracts end only at season end; the player picks free agents before computer clubs; income per match + a charisma bonus + prize money), C2 approved by the user 2026-12-08. **C2b player profile (added to the plan by the user 2026-12-08; built v0.53.0, approved 2026-12-08):** click a player's name (market, squad, table of a club) to open a profile: aptitudes (every class fit ranked, the match ratings durability/aim/grip/launch/mobility/handling/judgment, the 8 price attributes, value, fee, backstory), contract and club history, and stats for this season, each earlier season and the whole career: matches and rounds played, win %, kills, deaths, K:D, damage, damage per minute, damage taken, healing per minute, hit % (hits / shots), survival % (rounds survived), shield damage blocked per minute, heal saves, minutes played, classes played. Needs each career match to store one stats line per player (from the fighters at the end of every round, background matches included); matches played before C2b have no player stats. **C2c two tiers (added by the user 2026-12-08; built v0.54.0, approved 2026-12-08):** a new career defaults to two leagues of 8, League A and League B (16 clubs). At the end of a season the top 2 of League B go up and the bottom 2 of League A go down, as in English football. Prize money and match income are the same in both leagues, so a club that wins League B goes up with healthy money. Details (my proposal, confirmed by the user 2026-12-08): the strongest 8 clubs start in League A; you may pick a club in either league; both leagues play the same matchday together; a single league stays available in the new-career settings. **C2d uses for spare money (added by the user 2026-12-08; built v0.55.0, approved 2026-12-08: camp price 30% of the season fee, at least 20k; scout report 40k a club; the five attributes that do nothing in matches cannot be trained):** (1) training camp: pay to boost one attribute of your choice for one player for half a season; (2) scout: pay a scout to report how good an opposing squad is and their specific attributes, which are hidden by default. Details (my proposal, confirmed by the user 2026-12-08): a camp adds +5 to the attribute (max 99) for half the season's matchdays, the player still plays, one camp per player at a time, priced from the player's fee; other clubs' players show their attributes as hidden until scouted, free agents stay visible in the market, a report on a club lasts the rest of the season. Camps change match ratings, so they affect matches, but only inside a career. C3 transfers between clubs (computer clubs buy, sell and release too; built v0.56.0 and approved 2026-12-08, with the user's rules of 2026-12-08: computer clubs bid only for listed players, offers arrive together, unlisted players only at 100%+ of the standard fee, form judged within each class, confirmation before every buy, sale and release, release = pay the rest of the contract), C4 development (playing time and `learning`, capped, stored in the save only; built v0.57.0 and approved 2026-12-08: 2-6 points a season for a full season, class-fit attributes, +10 cap per attribute, players under a quarter of the matchdays lose 1-2 points of growth (the user's change); no ageing: roster birth years run from 1856 to 2015 and include ghosts and undead), C5 injuries (built v0.58.0 and approved 2026-12-08, with the user's rules: one injured player per club at a time, 1-3 injuries per club a season, resilience sets the chance and recovery the length of 1-4 matchdays, bench stand-ins for the match only, a new-career setting), C6 relationships (approved v0.59.0 2026-12-09 at +5, built 2026-12-08 to the user's design: familiarity per pair from matches together, fading after a season apart; each pair has one bond attribute, coordination, tactical awareness or composure, and a player gets up to +5 to their best starter partner's bond attribute through the match boosts; coordination rules in the match code were tried first and measured no gain, so the simulation code has none).


**Built in C6 (v0.59.0, 2026-12-08; approved 2026-12-09 at +5):** the user chose a simple attribute boost over coordination rules after sweeps showed the coordination rules gave no measurable gain; the notes below are kept as background for any later set-play work.

**User direction (2026-12-06):** relationships belong to a career mode like Football Manager: a save or campaign where the manager builds a team, with salaries, recruitment and the rest. Relationships grow within one save and do not exist in a new game; they are not an always-on part of the game. Tournaments stay as they are. The notes below still describe how relationships should work once career mode exists.

### Relationships and practiced plays — future consideration

**User priority:** characters who play together frequently should develop relationships and familiarity that modestly improve their joint strategy. They learn to anticipate each other's movement and intentions, coordinate timing, and plan plays together. Consider manager-designed or selected set plays once coordinated actions exist.

**Timing:** establish the shared-action hooks in Stage 3 (team responsibilities); revisit personality compatibility in Stage 4; implement persistent relationship growth after Stage 5, once stable squads, lineup history, and save-state persistence exist. Do not add passive statistical bonuses to the current random-roster sandbox as a substitute for coordination.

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
