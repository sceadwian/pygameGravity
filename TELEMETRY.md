# Local engine telemetry

## Roles and team call (v0.31.0)

JSONL headers add `roles` (one per fighter, world order) and `call_mode` (per side, 0 Off / 1 Auto). Fighter states add `role`. Each team-call change is written as its own line: `{"type": "call", "t", "team", "call", "reason"}`.

Each fighter's `tactical` dictionary (JSONL and the SQLite observation `settings`) adds, sampled every 0.1 s while shooting is on, AI fighters only:

| Key | Meaning |
|---|---|
| `role_seconds` | alive seconds with an active role other than Free (an Escort whose partner is down counts as Free) |
| `on_task_seconds` | of those, seconds on task: Hold inside its zone; Advance at or past its line, within 10% of the width (the line moves with the call, and is the middle on Fall back); Flank in its lane; Escort within 1.5 x its spacing gap of its partner; Support behind the team's front line by its gap and not isolated |
| `escort_distance_sum`, `escort_samples` | Escort distance to its partner, summed over samples |
| `crossfire_samples` | samples in which a teammate fired at the same enemy within the last 0.5 s |
| `crossfire_angle_sum`, `crossfire_wide` | the widest angle (0-180 degrees) between the two lines onto that enemy, summed, and the count of samples at 45 degrees or more |

SQLite observation `settings` also add `role`, plus the fighter's team's `call_mode`, `call_seconds` and `call_losses` (per call: Push, Hold, Fall back) and `call_changes`. The team values repeat in all five of a team's observations; the **BY TEAM CALL** table counts each team once per run. Older observations are reported as not measured, never as zero.

Fall back is called when a team is already behind, so more losses under Fall back are expected and do not show that the call causes them. Compare Auto against Off on the same seeds (`role_sweep.py` does this) before judging the call.

## Saved-team history (v0.14.0)

**Teams & presets → Selected team statistics** reports matches played under that preset's stable ID: completed wins/draws/losses and win rate, combat totals, weighted rates, per-player contributions, lineup-revision/map/version breakdowns, and recent matches with historical member IDs. Default filters exclude incomplete and whole human-involved runs. Unfinished runs, when included, contribute combat observations but never results. Old random drafts are not assigned to presets retroactively.

JSONL headers add a two-element `teams` array: each entry is null for a random draft or a snapshot of `id`, `name`, `revision`, and five `members`. Existing SQLite observation `settings` JSON adds `team_id`, `team_name`, `team_revision`, `team_roster`, `opponent_name`, and `winner` (side 0/1, or null). No existing observations are rewritten or schema tables replaced. Historical names and membership remain attached to the played match even after a preset changes. Match counts/results group by run, not by five player observations. Team rate denominators remain summed fighter alive time.

Back up both `team_presets.json` and `telemetry_runs/character_history.sqlite3` to preserve preset identities and their accumulated history. These are local user data and ignored by Git.

## In-game access and polygon maps (v0.13.0)

Open **Menu / Career statistics** for the same saved multi-run compilation. Scroll through character comparisons, map/version groups, chronological blocks, and attribute bands. Partial rounds and human-involved matches are excluded by default, with separate toggle buttons to include them. The match freezes while any menu is open; Refresh reloads the database. The standalone reader remains available for finer filtering.

Menu-only map browsing does not start recordings. Recording begins on Start/Resume; switching away from a played map closes its existing recording. Polygon-map headers add `terrain_polygons`, ordered to match the initial terrain bounds in the first snapshot. These are initial world-coordinate solid outlines; combine them with snapshot `terrain_cuts` for damage history. Empty polygon lists preserve original circular layouts. Bounds are broad-phase circles, not solid geometry on maps 6–10.

## Compilations and larger trends (v0.11.0)

The viewer defaults to **Compilation** instead of a single run. It summarizes the existing history database across runs: overall totals, character comparisons, map breakdowns, engine-version breakdowns, chronological blocks of up to ten runs, and bands of historical aim/grip/launch/mobility/handling/judgment/aggression/durability ratings. No new games are required to compile records already in the database.

Each table reports distinct runs, fighter-run observations, distinct characters, shots, weighted hit rate, damage and kills per alive minute, and deaths per observation. Character rows with fewer than five runs get an asterisk. Zero denominators display `--`. Timeline blocks follow UTC run-filename order, not frame timestamps. This is a descriptive tabular trends view, not a chart or significance test.

Use the **Compilation / Character detail / Single run** dropdown. Enter an exact engine version, map name, or character ID and press Enter or Refresh; leave blank to combine all. Completed rounds are selected by default. Enable partial runs explicitly if needed. Compilation excludes whole human-involved runs by default, rather than keeping their AI opponents. This is stricter than the older character-detail view, which excludes only manually controlled character observations.

```powershell
.\.venv\Scripts\python.exe telemetry_reader.py --trends
.\.venv\Scripts\python.exe telemetry_reader.py --trends --include-partial
.\.venv\Scripts\python.exe telemetry_reader.py --trends --version 0.10.0 --arena Crossroads
.\.venv\Scripts\python.exe telemetry_reader.py --trends --character CHR0009
```

Repeated seeds remain included and the report displays distinct version/map/seed combinations; these are not automatically treated as independent evidence or deduplicated. Historical attribute snapshots determine each observation's band. Different versions, tactics, teams, maps, and exposure confound outcomes; compare controlled scenarios before attributing differences to a rating. Partial runs particularly bias death rates. The tables deliberately do not claim causal effects.

The desktop compilation controls have been import-checked, but not interactively exercised in this session. The aggregation logic and CLI are tested with known multi-run fixtures and the local database.

## Persistent character history

From v0.10.0, recording also updates `telemetry_runs/character_history.sqlite3` every snapshot and on normal exit. One row per run and immutable character ID is updated in place, so refreshes do not double-count a match. Separate rematches are separate observations. Preserve/back up this database even if deleting bulky JSONL logs; deleting the directory also deletes career history. `--no-telemetry` disables both stores. Existing older logs are not automatically backfilled.

Stored observations include alive simulated seconds, shots, hits, kills, damage, deaths, launches, catches, derived and used source attribute snapshots, version, map, seed, team, final physics/mentality context, completion status, and whether the fighter was manually controlled. JSONL retains the configuration-change timeline; the database context is the final setting. Crashes leave partial observations up to the latest checkpoint. Incomplete and manually controlled observations are excluded from default aggregates, but selectable in the reader.

```powershell
.\.venv\Scripts\python.exe telemetry_reader.py --careers
.\.venv\Scripts\python.exe telemetry_reader.py --careers --include-partial
.\.venv\Scripts\python.exe telemetry_reader.py --careers --character CHR0009 --version 0.10.0 --arena Crossroads
```

The desktop reader adds **Character history**, **Include partial runs**, **Include manual play**, and a **Character ID** field. Refresh after typing an ID; leave blank for all characters. Character detail lists the latest 20 matching observations and their attribute snapshots. Version/map filtering is currently CLI-only.

Hit rates are weighted by total shots; damage/minute uses time alive. These are descriptive comparisons, not causal estimates: opponents, teammates, maps, instructions, human intervention, sample size, repeated seeds, and engine changes all matter. A fighter tagged AI-only may still have faced a human-controlled opponent; this is recorded in per-run context. Use controlled seeded comparisons before attributing differences to a particular rating. No automatic correlations or significance claims are made.

Terrain snapshots include remaining island geometry and terrain-hit counts. Terrain resets each match.

From v0.12.0, circular terrain entries are original bounds, not the remaining solid shape. `terrain_cuts` records each damaged island's original bounds and ordered crater centers/radii. The deterministic mask carving and component-removal rules define remaining material. Do not infer remaining material area from the original radius alone.

Run the game normally. Recording is enabled by default and writes separate timestamped JSONL files under `telemetry_runs/`, relative to this project. Nothing is uploaded. Files include character names and IDs; the directory is excluded from Git. There is no automatic retention policy: delete old runs manually when no longer needed.

Open a second terminal in this folder and run:

```powershell
.\.venv\Scripts\python.exe telemetry_reader.py
```

The standalone Tkinter reader follows the newest run every two seconds. Use **Open run** for an older file, or **Refresh** to reread it. Live files and interrupted runs are readable; malformed/incomplete lines are counted and reported. Python's Tkinter support is required only for the desktop viewer.

For a text report without opening a window:

```powershell
.\.venv\Scripts\python.exe telemetry_reader.py --summary
.\.venv\Scripts\python.exe telemetry_reader.py --summary telemetry_runs\your_run.jsonl
```

Disable recording with `python main.py --no-telemetry`.

## Captured data

- Header: schema version, engine version, UTC start stamp, seed, arena dimensions/name, roster IDs/names and derived ratings.
- Configuration: physics settings, both mentalities (-1 defensive, 0 balanced, 1 aggressive), playback speed, on the first simulation tick where they change.
- Change events: fighter states, intentions/reasons, manual takeover, shots/hits/kills, launches/catches, reload start/end, and death. Timestamps are simulated seconds, not wall-clock seconds.
- Snapshots every approximately 0.5 simulated seconds: position, speed, health, ammo, reload timer, combat/movement counters, intentions, and global collision/missed-catch counts.
- End record: final fighter totals and result, or unfinished status on exit/restart. Each restart, new draft, or map change opens a separate file. A completed round closes its file immediately.

The reader shows final/current fighter totals, actual hit rates, collision/failed-catch counts, approximate intention occupancy and reload downtime, last configuration, and the latest 20 intention/death transitions. All raw transitions remain in the file. Occupancy and downtime are sample estimates; short events between snapshots can be missed by those aggregate estimates.

This first version measures gameplay behaviour, not CPU/frame-time performance, shot trajectories, exact inputs, or deterministic replay. Decision events contain the chosen intention and reason, not every rejected option. An abrupt process kill can leave no end record; samples are flushed while running. Disk-write failure disables telemetry with a console warning rather than stopping the game.

Validation: recorder/reader round trip, malformed trailing-line handling, disabled logging, file rotation, unchanged simulation RNG/positions, and an actual offscreen game run read by the CLI. The desktop viewer has not been interactively exercised in this session.

## Tactical teamwork and thinner walls (v0.15.0)

Open **Team instructions** in the menu or press **G** during play. Choose mentality, Compact/Balanced/Wide spacing, and Independent/Balanced/Supportive support priority per side. Instructions survive rematches and map changes; saved presets still store players only. Menus pause play.

Fighters can cover reloading/endangered teammates, regroup when locally outnumbered, and seek clearer firing angles. Optional reload staggering lasts roughly 2.5 seconds, checked at the next 0.35-second assessment. Urgent needs override it. Sightings and nearby teammate reports retain last-seen positions for two seconds. Bounded two-leg anchor planning uses actual terrain; D shows intended next legs and support links. Landings remain imperfect and plans are reassessed; this is not full-map pathfinding.

Team statistics and telemetry now include exposed/isolated time, reload damage, isolated deaths, successful regrouping and covering activity. Instruction comparisons label mixed-order runs; older records are excluded from new metric denominators. These are descriptive measures, not balance conclusions.

Harbour and Bastion wall strips are now about **22 units thick instead of 45**. Repeated localized rifle impacts can bore a firing channel. The impact that removes material stops; subsequent bullets can pass through. Harbour's separate square islands retain their size.
