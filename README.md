# Gravity Arena — Movement and Rifle Lab

Current version: **0.28.0**. Version history and development notes are in `DEVELOPMENT_LOG.md`.

The game now starts at a **main menu** with previews of all ten arenas. Select a map, then **Start match**, or draft a new roster and start. During play, click **Menu** or press **Esc** to pause the simulation and return here; **Resume match** continues the current match. **Quit** closes the application. Choosing a different map resets the match with the same seed and roster. Browsing maps does not create telemetry runs; recording begins when play starts.

**Career statistics** in the menu shows saved multi-match totals, character comparisons, map/version breakdowns, time trends, and attribute bands. Scroll with the wheel, arrow keys, or Page Up/Down. Completed AI-only rounds are shown by default; toggle **Partial rounds** to include unfinished experiments and **Human-involved** to include manually controlled matches. Refresh reloads the local database. The separate telemetry reader retains its more detailed map/version/character filters.

The telemetry reader now opens on **Compilation**: all-run totals, character comparisons, map/version breakdowns, chronological 10-run blocks, and attribute-band comparisons. Use the View dropdown for individual character details or a single match. Version, map, character, partial-run, and manual-play filters are available in the window. CLI: `python telemetry_reader.py --trends` (add `--include-partial` to include unfinished games).

Character metrics now accumulate in `telemetry_runs/character_history.sqlite3`. In the reader, enable **Character history**, optionally include partial runs/manual play, and enter a character ID to inspect its per-run attribute snapshots. Or run `python telemetry_reader.py --careers`. Recording must be enabled; this starts collecting new observations and does not backfill old logs. Back up the database to preserve long-term history.

Rifle impacts carve small local craters into islands, leaving uneven edges rather than shrinking or moving the entire circle. Repeated impacts deepen holes; sections severed from the largest connected body flake off as floating cosmetic shards. The remaining pixel mask controls bullets, cover checks, body collisions, and launch planning. Fighters detach if their supporting surface disappears. Detached debris does not collide, boundary walls remain indestructible, and maps reset each round. The carving function accepts larger radii for future explosives; explosive weapons and material-specific fracture are not implemented yet.

Local telemetry now records each run in `telemetry_runs/`. Run `python telemetry_reader.py` alongside the game for the viewer, or `python telemetry_reader.py --summary` for a terminal report. See `TELEMETRY.md` for commands, fields, and limits.

Character data and its schema live in `lbs_references/`. The roster path is resolved relative to the application, so launching from a different working directory works too.

A zero-gravity prototype: two squads of five cross an arena of destructible islands and walls while firing rifles. Fighters now have derived character stats, health, and round-long deaths. Both teammates and opponents collide while alive. See `CHARACTER_STATS.md` for exact formulas and balance measurements.

## Run in VS Code

**Quick launch:** double-click `run_gravity.bat`. It always uses this project's `.venv` and keeps any error visible. Double-clicking `main.py` may instead use system Python, which does not have pygame installed on this machine.

With `pygameGravity` opened as a folder in VS Code (including as a folder in a multi-root workspace), choose **Run and Debug → Gravity Arena (project Python)**. That launch configuration explicitly selects the project interpreter. If the Python extension already remembers another interpreter for the normal Run button, use **Python: Select Interpreter** and select `pygameGravity/.venv/Scripts/python.exe`.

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

## Teams and saved presets

Open **Teams & presets** from the main menu:

1. Click **New preset**, enter a name, and choose five competitors. Search by name or ID; scroll the roster with the wheel. Click a selected competitor or a lineup row to remove them.
2. Compare individual aim/grip/jump/judgment/aggression ratings and the lineup's average ratings. The last inspected competitor also shows career matches, hit rate, kills, and shots from completed AI-only games.
3. Click **Save team**. Select a saved preset from the left to edit it later. A lineup edit creates a new revision under the same team identity; changing only its name preserves the revision.
4. **Assign to left side** or **Assign to right side**, then **Apply matchup / reset round**. Return to the main menu and start. Both sides can use saved teams; **Random left/right** returns that side to a seeded random draft. Opposing lineups cannot share competitors, and random opponents exclude selected players.
5. Click **Selected team statistics** to inspect wins/draws/losses, win rate, combat totals, weighted hit rate, damage/kills per alive minute, player performance while representing that team, lineup revisions, map/version groups, and recent matches. Scroll and use the partial/human-play filters as on the career page.

Teams and next-match selections persist in `team_presets.json`. Back up this file together with `telemetry_runs/character_history.sqlite3`. Saving or assigning teams does not alter a live round; Apply explicitly resets it. At the next app launch, the saved assignments become the starting matchup. Rematches and map changes preserve active team presets. **N / New seed & start** preserves saved lineups while changing the simulation seed and redrafting any random sides.

This increment supports **five active competitors** per team, each with a class (v0.17.0). Benches, substitutions, role assignment, relationship bonuses, and set plays remain future work. Ratings are potentials, not predicted win probabilities. Team history begins with matches using a saved preset; older random matches remain in individual career history. Editing a preset never changes its historical lineup snapshots. If no matching completed rounds exist yet, enable Partial rounds to inspect an ongoing or unfinished experiment. Recording must be enabled to accumulate history.

## Match controls

| Control | Action |
| --- | --- |
| Space | Pause / resume |
| Tab | Cycle 0.1x, 0.25x, 0.5x, 0.75x, 1x, 2x, and 4x speed |
| - / + or sidebar buttons | Slower / faster playback, including during manual play |
| R | Restart the same seed with the current slider settings |
| N | New seed; retain saved lineups and redraft any random sides |
| S | Toggle character ratings and live match statistics; click a row to inspect |
| 1–9 / 0 | Switch arena (0 selects arena 10); restart with the same lineup and seed |
| H | Hide / show the end-of-match summary |
| Tactics pills | Change a team's mentality, spacing or support during the match |
| M | Cycle to the next arena |
| Arena pill | Pick the arena from a list; starts a fresh round |
| Click a fighter or its card | Inspect health, state, intention, rifle, kills, and damage |
| Arena dials line, then drag a slider | Change physics live |
| T | Toggle movement trails |
| D | Show landing points, velocity lines, and front firing arcs for everyone |
| F | Toggle automatic rifle fire; switching off clears airborne bullets |
| Escape / Menu button | Open main menu and freeze simulation; Escape again resumes |
| Upper-right X button | Close the application |

The window can be resized. The whole interface scales to fit.

The sidebar lists all ten fighters as cards: class letter, health bar (with a shield bar for Tanks and a medkit bar for Healers), HP, ammo or reload countdown, and kills. Click a card to inspect that fighter; eliminated fighters stay listed, dimmed. S still opens the detailed ratings panel.

## Play a character

Select a living fighter in the arena or sidebar, then press **P** or click **Play this fighter**. A gold ring and YOU label mark your character. Takeover keeps slow-motion settings and reduces faster playback to 1x; the other nine fighters remain autonomous. Use -/+ or the sidebar buttons to change speed at any time. Ammo counts appear beside each fighter and become amber countdowns during reloading.

- **Mouse:** aim and gradually turn your body. You must lead moving targets yourself; the forward-only firing arc still applies.
- **Hold left mouse:** fire with the normal burst cadence. Only clicks inside the arena fire.
- **Right mouse:** push off toward the cursor when anchored or sliding. Aim away from the surface. Launch precision still affects departure angle.
- **Arrow keys:** small directional thruster corrections while drifting. Releasing them preserves momentum; thrust opposite your travel to slow down. Catches remain automatic and depend on grip and approach angle.
- **Q:** start a full-length reload early; empty magazines reload automatically.
- **P:** return your current fighter to AI. To switch fighters, select another sidebar card and press P.

Space still pauses. R remains rematch (not reload). S opens detailed stats and suppresses player input while open. UI clicks cannot fire. Switching away from the window pauses manual play; return and press Space to resume. Death stops your control; select another living fighter or restart. Restarting or changing maps clears takeover. Arrow movement is world-relative, not relative to facing.

## Arena layouts

The top tabs and keys 1–5 select **Crossroads** (the original five-island layout), **Twin Moons** (two large obstacles), **Slalom** (staggered islands and long crossing lanes), **Debris Field** (many small anchors and interrupted sightlines), and **Expanse** (2120 × 1400 units: twice the width and height, four times the area). Expanse keeps launch speed, projectile speed, range, and fighter sizes in world units unchanged, so travel takes longer. The view zooms out to show the whole arena, while labels remain readable. Mouse aiming and selection account for the zoom.

Switching maps resets health, time, ammunition, and results, but retains the same ten characters, seed, playback speed, and physics sliders. R and N retain the selected map. For a specific startup map, use `python main.py --map 5`.

Five additional arenas use destructible polygon terrain at the original 1060 × 700 scale:

| Arena | Layout |
| --- | --- |
| 6 — Bastion | Opposed L walls with sheltered inner corners |
| 7 — Switchback | Staggered long walls and broad corridors |
| 8 — Harbour | Roomy open bays for temporary shelter and reloads |
| 9 — Crossfire | Broken partitions, firing gaps, and long lanes |
| 10 — Shatterbelt | Angular islands with irregular faces and open flanks |

Solid geometry is shared by body collisions, rifle hits, cover checks, and launch planning. Bullets chip walls locally, just like islands. The AI uses local anchor choices with two-leg lookahead and basic teammate support; full corridor pathfinding and scripted plays remain future work. Keys 1–9 and 0, the ten arena tabs, or the menu select every map. Use `--smoke --menu --no-telemetry` for a headless menu preview.

## What to watch

### Team mentality and intentions

Use the **Defensive / Balanced / Aggressive** buttons above the map tabs independently for Cyan and Coral. They change engagement, acceptable exposure, preferred firing distance, withdrawal, and early-reload thresholds. Instructions persist through resets and map switches, and influence AI rather than manual control.

The selected fighter's intention and reason appear at the top-left of the arena. Fighters assess health, ammo, visible enemies, nearby allies, and terrain every 0.35 simulated seconds. They commit briefly to **Engage**, **Reposition**, **Reload safely**, or **Withdraw**. Reachable anchors are evaluated for cover, engagement distance, and travel time. Safe reloaders hold position; exposed low-ammo fighters seek cover, then reload after three seconds if they have not reached safety. They conserve their last rounds except against close threats.

This now includes local covering fire, regrouping, and bounded two-leg route planning; it is not full-map pathfinding. Assigned roles and class selection come later. The revised roadmap in `PROJECT_SPEC.md` separates class abilities from manager-assigned responsibilities and allows freely chosen class/role counts. Disable rifles for the original crossing exercise.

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

Deaths last for the round. Defeated bodies visually drift and fade without blocking survivors. The last surviving team wins after airborne bullets settle; an unfinished match at 120 seconds draws. R rematches and N drafts a new lineup. No headshots, healing, or weapon audio yet. F returns to movement-only play; press R afterward for a clean restart with shooting disabled.

### Movement

Physics runs at 120 fixed steps per simulated second. Free drift has no gravity or artificial drag. Surface catches dissipate energy; player collisions use equal-mass impulses. Push-offs add energy. An explicit small recovery-thruster pulse helps fighters recover from very slow drift, and is shown in the inspector.

Fighters choose outward launch directions by evaluating the first surface along possible routes. In combat, local intentions alter route scores and holding behaviour. Without visible threats, or with rifles disabled, they traverse toward the opposite edge. Team coordination, grappling, editable individual personalities, saved players, and audio remain future work.

Bodies use circular collision shapes; limbs are visual. Fast movement is handled with small fixed steps, not continuous collision detection. Physics settings are intentionally bounded to the tested range. Same seed, settings, and code version reproduce simulation outcomes; particles use a separate random generator.

## Development checks

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe main.py --smoke
```

The smoke run uses an offscreen display, runs six simulated seconds, and writes `movement_preview.png`. Tests cover free drift, body collision momentum and energy, grip/angle effects, seeded replay, and two-minute stability at three settings, including extremes.

Rifle and character checks also cover cover obstruction, teammate blocking, moving-target hits, reloads, recoil, disabling weapons, repeatable combat, stat mappings, deaths, round completion, and preservation of the source CSV. `balance_check.py` runs eight seeded rounds and prints pacing statistics.

`simulation.py` contains physics and round state; `rifle.py` contains weapons, facing control, and projectile collisions; `arena_maps.py` defines the four layouts; `characters.py` adapts the read-only CSV; `main.py` contains rendering and controls. The wider roadmap is in `PROJECT_SPEC.md`.

## Team roles (v0.28.0, Flank and Escort v0.29.0)

In **Build a team**, click the role chip on each player to give them a job. You can give any role to any class, and repeats are allowed. **Auto roles** suggests a set from the classes. Warnings point out unusual mixes but never block them. Roles only change what fighters prefer; physics, ammunition and emergencies still decide what happens.

- **Free:** decides alone, exactly as before roles existed. This is the default, and random drafts are always Free.
- **Hold:** keeps a home zone a third of the way from its own wall and returns there after reloading. Select a Holder, or press **D**, to see its zone.
- **Advance:** moves up toward the enemy wall and fights at closer range.
- **Flank:** works the top or bottom lane in the middle of the arena and presses the enemy from the side. Flankers on one team spread over both lanes. It leans a little toward side-on angles, but measured crossfire is about the same as a Free fighter's: what it adds is lane presence.
- **Escort:** stays with a partner and covers them first; a Tank on Escort shields its partner first. The chip shows who it guards ("Escort 4" guards lineup slot 4); right-click the chip to pick another teammate. If the partner goes down, the Escort plays Free for the rest of the round.
- **Support:** stays behind the front line. Covering, healing and shielding come first.

On the roster cards, a triangle means Advance, a block Hold, a chevron Flank (pointing to its lane), two linked dots Escort and a ring Support. The selected fighter's reason line starts with its role. Select a fighter, or press **D** for everyone, to see Hold zones, flank lanes and escort links.

## Team call (v0.30.0)

Each team can have one shared call: **Push**, **Hold** or **Fall back**. Twice a second the team compares its strength with the enemy's: the health share of each living fighter, with a fighter who is reloading or low on ammo counting 70%. Both sides use only what the scoreboard shows.

| Mentality | Push when the edge is at least | Fall back when the edge is at most |
| --- | --- | --- |
| Aggressive | 0 (even or better) | -0.40 |
| Balanced | +0.20 | -0.25 |
| Defensive | +0.35 | -0.15 |

The edge is (ours - theirs) / the larger of the two. A call lasts at least 4 s, and the edge must move 0.1 back past a threshold to leave it.

- **Hold:** today's behaviour.
- **Push:** engaging is a bit more likely and withdrawing or regrouping a bit less; fighters prefer to fight about 60 units closer; Hold zones, the Advance line and flank lanes move 10% of the width forward.
- **Fall back:** withdrawing, regrouping and safe reloads are more likely and engaging less; fighters prefer to fight about 80 units further away and like spots nearer their own wall; Hold zones and flank lanes move back, and Advance stops at the middle.
- Every fighter follows the call, Free ones too; roles shape how. A reason line starts with the call (for example "Fall back call: …") when the call tipped the fighter's choice.

**Auto / Off:** the fourth row on the Orders page (**G**). Saved teams with at least one role start on Auto; random drafts and all-Free teams start Off, so they play exactly as before. The switch survives rematches and map changes. The call shows as a chip under the team name (it lights up briefly when it changes; hover it for why), in the sidebar team header, and in the inspector.

## Role sweeps and role telemetry (v0.31.0)

**Sweeps:** double-click `run_role_sweep.bat` (or run `.venv\Scripts\python.exe role_sweep.py`). It plays matches with no window on several processes and writes a text report and a JSON file to `sweep_results/`. It never records telemetry and never touches saved teams, tournaments or the character history.

- Nine setups, all from Team A's side: roles with the call Auto, roles with the call Off, roles vs roles, all Free vs all Free (the control), and each role on its own (the other four Free, call Off).
- The same seeds in every setup, so the same ten players meet on the same map. Each seed is played twice with the teams swapped left and right.
- 40 seeds by default: 720 matches, about 70 minutes on this PC (the polygon maps are the slow ones). `--quick` runs 10 seeds (about 20 minutes); `--setups roles_auto,free_vs_free` and `--seeds N` pick less. The first full sweep's results are in DEVELOPMENT_LOG.md (0.31.0).
- The report gives wins-losses-draws, a score (win 1, draw 1/2) with its noise band, fighters lost per match, match length and call changes, then a role table and a call table per setup.

**New telemetry** (recorded only; it does not change play, and the All-Assault replay hash is unchanged):

- Per fighter: time with a role and time on task (Hold in its zone, Advance at or past its line, Flank in its lane, Escort near its partner, Support behind the front with an ally in reach), Escort distance to its partner, and crossfire: when two teammates fire at one enemy, the angle between their lines.
- Per team: every call change goes into the match log; the history keeps time in each call, own fighters lost under each call and the number of changes.
- Career statistics (menu) and the telemetry reader show two new tables, **BY ROLE** and **BY TEAM CALL**. Records from before v0.31.0 show as not measured.

## Reactions (v0.27.0)

- **Hit:** the fighter flinches away from the shot, with a spark on the side that was hit.
- **Reloading:** the rifle comes across the chest and the hands swap the magazine. The empty magazine drifts away.
- **Healer restocking:** the cross on the pack blinks amber while the medkit is empty.

## Team kits (v0.26.0)

In **Teams & presets**, the **KIT** button next to the team name opens the kit picker:

- **Team colour**, as before.
- **Trim:** Dark, White, Black or a palette colour. It shows on the helmet and across the back of the shoulders. A trim too close to the team colour is struck through.
- **Helmet pattern:** stripe, split, chevron, band, dots or plain.

A preview shows the kit on an Assault, a Healer and a Tank, at close-up and at true size. Click outside the picker to close it, then **Save team** to keep the kit. If two teams' colours clash, the right side still switches colour, but keeps its trim and pattern.

## Fighter bodies (v0.25.0)

Fighters are drawn from above:

- **Facing:** the visor and the weapon show where a fighter is looking and aiming.
- **Class:** a white med-pack with a green cross means Healer; gold shoulder plates mean Tank.
- **Legs:** they show what the physics is doing:
  - toward the wall when anchored
  - compressed on a catch
  - braced in a skid
  - stretched out on a push-off
  - trailing in flight
  - spread in a tumble
- **Downed fighters** drift limp and grey, then fade out.

## Statistics screens (v0.24.0)

**Career statistics** (main menu) and **Selected team statistics** (team builder) open in tabs:

- **Players:** click a column heading to sort, again to reverse. Click a player to see their profile: their rates against the average, ratings, and their latest matches as a chart. `*` marks players with fewer than 5 matches.
- **Classes:** what each class does per minute, and how each class spends its time (hover the coloured bar).
- **Arenas / Versions** (career), **Revisions / Arenas** (team): sortable tables with a comparison chart for the sorted column.
- **Trend:** how a number changed over time; pick the number with the chips at the top right.
- **Team Overview:** record, form of the last 20 matches (hover a square for details), combat per minute, top players and results by opponent. **Matches** lists every match.
- **Full report:** the complete text report as before.

The chips under the title filter everything: partial rounds, human-involved matches, engine version and arena (click for the next value, right-click for the previous one).

In a match, **S** shows the fighter table with health bars and ratings; click a row to select that fighter.

## Tournament mode (v0.23.0)

Open **Tournament** from the main menu.

1. Tick 3 to 8 saved teams (teams that share a player cannot enter together), choose **Single league** or **Double league** (every pair twice, sides swapped), and the arenas to rotate through. Click **Start tournament**.
2. The tournament screen shows the league table, every fixture and the next match. **Watch in arena** plays it on the normal match screen (orders start Balanced; change them with the tactics pills). **Simulate match** or **Simulate rest of league** plays without drawing.
3. Win 3 points, draw 1, loss 0. Ties: survivor difference, then damage difference, then head-to-head. The top two meet in the final; a drawn final is replayed with sides swapped (up to 3 times), then more damage wins.
4. The first finish of each match counts; rematches do not change it. The tournament is saved after every result in `tournament.json`, so you can close the game and continue later. An amber dot on the Tournament button means one is in progress. **Abandon tournament** (click twice) deletes it.

The tournament uses the teams as they were when it started; editing a preset later does not change it.

## Menu and team builder (v0.23.0)

- **Main menu:** each arena card shows the real map in miniature. The Current match panel shows both teams, their colours and lineups.
- **Team colours:** click **COLOUR** in the team builder to pick one of ten colours; a dot marks colours other teams use. If two teams in a match look too similar, the right side switches to a clearly different colour for that match.
- **Team builder:** click a column heading to sort the roster (again to reverse). Ratings have shaded bars; lineup cards show empty slots.

## Match screen (v0.22.0)

- **Scoreboard** at the top: each team's name and how many fighters are still alive, with the match clock in the middle.
- **Team tactics during the match:** under the scoreboard each team has three pills: **Mentality**, **Spacing** and **Support**. Click one to pick a new setting; it takes effect immediately. Hover a pill for a short explanation. The pills' outlines pulse softly until you first use them. Click the CYAN / CORAL TACTICS tag (or press G) for the full orders page.
- **Arena pill** (centre): pick another map from its list; this resets the match.
- **Sidebar:** speed and pause status, Orders / Menu / Rifles buttons, a card per fighter (class, health, shield or medkit, ammo, kills), and details of the selected fighter with the Play button.
- **Arena dials** (launch power, grip, elasticity, traffic) are folded into one line at the bottom of the sidebar. Click it to open the sliders, click again to close.
- **End of match:** a summary compares the teams (survivors, kills, damage, accuracy, healing, shield blocks) and names each team's top performer. R rematch, N new seed, S fighter stats, H hides or shows the summary.
- On wide windows the screen uses the extra width; the arena keeps the map's shape and stays next to the sidebar.

## UI makeover, part 1: sharp drawing and a new look (v0.21.0)

- The game now draws every screen at your window's own resolution, so a maximised or large window stays sharp. The layout keeps its proportions and is centred, with dark margins if the window shape differs.
- New look: dark navy panels with depth, a violet accent for buttons and selections, amber for messages, cyan and coral for the teams. Buttons light up when the mouse is over them and press down when clicked.
- Headings and buttons use Bahnschrift; numbers and tables use Consolas.
- The makeover finished with U4, the statistics screens (v0.24.0).

## Healer medkit restock (v0.22.1)

When a Healer's medkit runs dry it stops healing until the medkit is back to 30%. While restocking, the Healer looks for cover and holds still, because a Healer anchored out of sight refills twice as fast. Its card shows RESTOCK in amber.

## Class polish, statistics and performance readout (v0.20.0, tuned in v0.20.1)

- **v0.20.1 tuning:** Healer self-heal is slower and waits for 2 calm seconds. Tanks raise the shield mainly to cover a teammate, for themselves only when below 35% health under fire (or while reloading), and lower it as soon as no enemy is in sight, so they shoot more.

- **Tank shield** lowered to **130–270 HP** (about 200 for an average Tank), so it can actually break.
- **Healer medkit regen and self-heal:** an unused medkit refills at 3–5 HP/s (by healer fit) once it hasn't been used for 3 s, up to its maximum. A Healer who isn't beaming a teammate heals itself at a quarter of its beam rate once it hasn't taken damage for 2 s (v0.20.1), paid from the same medkit.
- **Thinner walls:** Bastion and Harbour wall strips are now **11 units** thick (were 22). Two hits on the same spot open a hole; in real fire, spread makes it take longer. Harbour's square islands are unchanged.
- **Career statistics per minute:** Shots/m, K/min, Dmg/min and Launch/m use minutes alive (matches vary in length); Death% is deaths per run; Catch% is catches per launch. Team statistics show per-minute combat too, and the team builder shows Kills/min and Dmg/min.
- **Class telemetry:** every match now saves damage taken, time per intention, kills by victim class, own shots stopped by shields; Healer self-heal, medkit regenerated, beam time, saves (a teammate beamed below 35% who is alive 10 s later) and medkit left; Tank lockout time, damage blocked while shielding a teammate, and braced bumps. The compilation report has a **CLASS PERFORMANCE** table (per-minute rates, intention shares, kills by victim class).
- **Performance readout:** small grey numbers under the arena: frames per second, process CPU (100% = one core), milliseconds for simulation and drawing, simulation steps per frame, and the window size with its scale. **F3** hides or shows it. Since v0.21.0 everything is drawn at the window's own resolution, so a maximised window stays sharp.

## Tank (v0.19.0)

- **Shield:** a Tank can raise a front shield, an arc a little wider than its body, so one teammate tucked in behind is covered too. Enemy bullets stop on it; teammates shoot straight through. It takes 0.3 s to raise or lower, and while it is up (or moving) the Tank can't fire and turns more slowly. It can still drift, catch surfaces and reload.
- **Shield HP:** 130–270 from the character's tank fit (300–600 in v0.19.0). Blocked rounds cost shield HP instead of health. A shield that has been down for 2 s recharges at 50 HP/s. At zero it breaks and can't be raised again for 5 s. Fire from the side or behind goes around it.
- **Heavier body:** mass 1.6–2.0 from strength (everyone else is 1). In collisions a Tank pushes light fighters further and is pushed less, bullet knockback and recoil move it less, and it launches 15% slower. A braced Tank (anchored or sliding) shrugs off weak bumps; only a hard hit (closing speed 250+) knocks it loose. No extra health.
- **AI:** new **Shield teammate** intention. The Tank picks a teammate who is reloading, badly hurt or healing under threat, moves in front of them on the threats' side, faces the threats and raises the shield. It also raises it under heavy fire and while reloading with enemies in sight; otherwise it lowers it and uses the rifle. Wounded and reloading teammates prefer cover just behind a Tank with a ready shield.
- **Display:** an amber arc in front of the Tank opens as the shield rises, dims as its HP drops and flashes when hit; a burst marks a break. The inspector shows shield HP, UP/down/BROKEN and damage blocked.
- **Play a Tank:** hold **E** to raise the shield toward your mouse pointer (E is the class-ability key for Healers and Tanks).

## Healer (v0.18.0)

- **Healing beam:** a Healer heals an injured teammate up to 280 units away, with a clear line of sight and the patient in front of them. A green beam shows it working. The Healer turns toward the patient and doesn't shoot while beaming, but the beam keeps working during a reload. No overhealing, no reviving.
- **Medkit:** each Healer has a medkit pool, 200–400 HP (about 300 for an average healer), and heals 16–32 HP per second. Since v0.20.0 it slowly refills when unused and the Healer can heal itself. Both come from the character's healer fit. The inspector shows medkit left and HP healed; a faint circle around a selected Healer shows beam range.
- **Sidearm:** Healers carry a weak 12-round sidearm (single shots, 7 damage, shorter range, quick reload) instead of the rifle.
- **AI:** Healers pick the most hurt teammate nearby, move into beam range while staying out of enemy sight, and hold position while healing. Wounded teammates fall back toward a Healer.
- **Play a Healer:** hold **E** to beam the injured teammate in range nearest your mouse pointer.

## Fighter classes (v0.17.0)

Every fighter has a class: **Assault**, **Healer** or **Tank**. Healers have their beam and sidearm (v0.18.0); Tanks have their shield and heavier body (v0.19.0).

- **Team builder:** the roster shows each competitor's Assault/Heal/Tank fit (1–99, from their attributes); the best fit is coloured. Click the class chip on a lineup row to cycle its class, then **Save team**. Fit is advice only: any player can take any class, and duplicates are allowed.
- **Random sides:** the **Random-side classes** button switches between *All Assault* (default, comparable with older history) and *Mixed by fit* (best healer fit plays Healer, best remaining tank fit plays Tank, the rest Assault). It applies at the next reset.
- **In a match:** a cross beside the name marks a Healer, a square marks a Tank. Live Squads shows A/H/T, and the inspector and S panel show the class.
- Older presets load with everyone as Assault. Telemetry, career history and the compilation report now record classes.

## Awareness and steadier decisions (v0.16.0)

- **View cone:** fighters notice enemies inside 110° either side of their facing (a little wider than the 90° firing arc), or anything within 220 units in any direction. Line of sight is still required. A noticed enemy stays known for two seconds after dropping out of view. Teammate reports still share last-seen positions. AI rifles only target enemies the fighter knows about, so a flanker behind a fighter can shoot unanswered until noticed. Selecting a fighter (or pressing D) shows the cone edges as faint lines outside the firing arc.
- **Getting shot reveals the shooter:** a hit marks the shooter as noticed and records its position, and the fighter reassesses on the next step. A hit from an unnoticed shooter is a *surprise* and may break the current commitment; the reason line reads "Hit by unseen …". Being under fire (1.5 s after a hit) makes Withdraw a little more attractive, and Reposition more attractive when the shooter can't be seen.
- **Steadier choices:** Engage and Reposition are held for at least 2.5 s (other intentions 0.9 s) before a better-scoring option can replace them. Emergencies (empty magazine, critical health, reloading, surprise hits) still interrupt immediately.
- **Exposure statistics** still count every enemy with line of sight, noticed or not, so they keep measuring real danger.

## Tactical teamwork (v0.15.0)

Open **Team instructions** in the menu, or press **G** during play. Choose mentality, **Compact / Balanced / Wide** spacing, and **Independent / Balanced / Supportive** support priority for each side. Instructions survive rematches and map changes; team presets currently save players, not instructions. Menus pause play.

Fighters can cover a reloading or endangered teammate, hold a firing position while allies cross, regroup when locally outnumbered, and seek a firing angle around teammates. Optional reload staggering lasts about 2.5 seconds, checked at the next 0.35-second assessment; urgent ammunition/health needs override it. Direct sightings and nearby teammate reports retain last-seen positions for two seconds rather than tracking hidden enemies.

Launch planning compares first-contact anchors and looks one landing ahead when useful. **D** shows tentative next legs and support links. Precision, collisions and missed grips can invalidate a plan; fighters reassess after landing. This is bounded local planning, not guaranteed navigation.

Team statistics and telemetry compilations now include exposed/isolated time, reload damage, isolated deaths, successful regrouping, and covering activity, plus instruction-group comparisons. Older records are excluded from these denominators. These are descriptive measures, not evidence that a particular style is stronger.

Harbour and Bastion wall strips are now about **22 units thick instead of 45**. Repeated localized rifle hits can bore a channel through them. A shot that removes material stops there; later shots can pass through the opening. Harbour's separate square islands retain their size.

## Tactical teamwork and thinner walls (v0.15.0)

Open **Team instructions** in the menu or press **G** during play. Choose mentality, Compact/Balanced/Wide spacing, and Independent/Balanced/Supportive support priority per side. Instructions survive rematches and map changes; saved presets still store players only. Menus pause play.

Fighters can cover reloading/endangered teammates, regroup when locally outnumbered, and seek clearer firing angles. Optional reload staggering lasts roughly 2.5 seconds, checked at the next 0.35-second assessment. Urgent needs override it. Sightings and nearby teammate reports retain last-seen positions for two seconds. Bounded two-leg anchor planning uses actual terrain; D shows intended next legs and support links. Landings remain imperfect and plans are reassessed; this is not full-map pathfinding.

Team statistics and telemetry now include exposed/isolated time, reload damage, isolated deaths, successful regrouping and covering activity. Instruction comparisons label mixed-order runs; older records are excluded from new metric denominators. These are descriptive measures, not balance conclusions.

Harbour and Bastion wall strips are now about **22 units thick instead of 45**. Repeated localized rifle impacts can bore a firing channel. The impact that removes material stops; subsequent bullets can pass through. Harbour's separate square islands retain their size.
