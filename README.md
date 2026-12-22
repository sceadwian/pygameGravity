# Gravity Arena — Movement and Rifle Lab

Current version: **1.15.0**. Version history and development notes are in `DEVELOPMENT_LOG.md`.

## Version 1.0

- **Matches:** zero-g 5v5 on ten arenas of destructible rock; eight classes (Assault, Healer, Tank, Sniper, Grenadier, Melee, Shock, Slinger), each with a class power on a 30 s charge; Elimination and Core modes; three rounds with survivor points; a bench of three.
- **Teams:** the team builder with roles (Hold, Advance, Support, Flank, Escort), mentality, team calls and personalities; Mixed by fit; your own fighter (W for its power).
- **Tournament** mode and the **career**: the Morfigo Floater League in two tiers, money and contracts, camps and scouts, transfers, growth, injuries, relationships, awards and the Hall of Fame, the I Am'nt Cup, retirement and renewal, market search and scouting reports.
- **Screens and feel:** match reports, stats and league stats pages, impacts and animation (Effects Full/Light/Off), sound (O mutes), laptop window fit and F11.
- **Tools:** class, management, role and trait sweeps; telemetry and its reader.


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

1. Click **New preset**, enter a name, and choose five competitors; picks after the fifth go to the bench (v0.33.0). Search by name or ID; scroll the roster with the wheel. Click a selected competitor or a lineup row to remove them.
2. Compare individual aim/grip/jump/judgment/aggression ratings and the lineup's average ratings. The last inspected competitor also shows career matches, hit rate, kills, and shots from completed AI-only games.
3. Click **Save team**. Select a saved preset from the left to edit it later. A lineup edit creates a new revision under the same team identity; changing only its name preserves the revision.
4. **Assign to left side** or **Assign to right side**, then **Apply matchup / reset round**. Return to the main menu and start. Both sides can use saved teams; **Random left/right** returns that side to a seeded random draft. Opposing lineups cannot share competitors, and random opponents exclude selected players.
5. Click **Selected team statistics** to inspect wins/draws/losses, win rate, combat totals, weighted hit rate, damage/kills per alive minute, player performance while representing that team, lineup revisions, map/version groups, and recent matches. Scroll and use the partial/human-play filters as on the career page.

Teams and next-match selections persist in `team_presets.json`. Back up this file together with `telemetry_runs/character_history.sqlite3`. Saving or assigning teams does not alter a live round; Apply explicitly resets it. At the next app launch, the saved assignments become the starting matchup. Rematches and map changes preserve active team presets. **N / New seed & start** preserves saved lineups while changing the simulation seed and redrafting any random sides.

Each team has **five starters**, each with a class (v0.17.0) and role (v0.28.0), and since v0.33.0 a **bench of up to three substitutes**. Substitutions between rounds, relationship bonuses, and set plays remain future work. Ratings are potentials, not predicted win probabilities. Team history begins with matches using a saved preset; older random matches remain in individual career history. Editing a preset never changes its historical lineup snapshots. If no matching completed rounds exist yet, enable Partial rounds to inspect an ongoing or unfinished experiment. Recording must be enabled to accumulate history.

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
| O | Sound on / off (mute); the volume is on the main menu (v0.49.0) |
| Arena pill | Pick the arena from a list; starts a fresh round |
| Click a fighter or its card | Inspect health, state, intention, rifle, kills, and damage |
| X | Make the inspected enemy your team's focus; again to clear it (v1.13.0) |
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

## A steady market and clubs that keep their stars (v1.7.0)

- **Computer clubs renew one player a season.** When a season closes, each computer club keeps its strongest player whose contract ends, for one more season on the same terms as yours (see Renewals below). Its other players with ending contracts leave. The same player can be renewed again next season, so stars stay longer while the rest of the squad changes. A club that cannot pay for its best tries the next best. Players in their final season are not renewed. Your own contracts are still your choice.
- **The market is cut back to 64 when a season starts.** You pick first in the pre-season as before, then the computer clubs sign. After that only 64 free agents stay. Those longest without a club leave first, the weakest first among equals. They wait unseen and can come back later as new arrivals, so the 16 a season do not run out.
- **Season news:** the **Renewed** button on the Retired panel shows who stayed with which club (it shows by itself when nobody retired). The **Left** button on the New free agents panel shows who left the market when that season started. Seasons closed before v1.7.0 have no such records.
- A player who left the market says "No club, not on the market now" on their profile. The profile's contract list marks renewals.
- Saved careers follow the new rules from their next season change. Old saves do not know how long a player has waited, so the first cut takes the weakest.
- The hub's messages now stand above the bottom buttons instead of under them.

## Records and the simulation pool (v1.6.0)

**Statistics now count only matches played with the fighting rules as they are now.** Each record carries a mark of the engine it was played with; any change to the fighting code or its numbers starts a new group. Older records stay in the file and appear with **Engine: All**. Matches played with moved arena dials or rifles off are kept apart in the same way.

There are two files in `telemetry_runs/`:

- `character_history.sqlite3`: the matches you watched, career matches included (a bug kept those out until v1.6.0).
- `simulation_pool.sqlite3`: matches nobody watched. Career background matches and simulated tournament matches go there by themselves. Deleting this file only empties the pool.

On the statistics screens, **Matches** switches between all, watched and simulated ones. The team builder's "Career" line uses both files, current engine only.

**To fill the pool while the computer is idle,** double-click `run_simulation_batch.bat`. It plays random teams from the whole roster for an hour (about 540 matches on the laptop it was built on, or 8 per player); everyone plays about equally often. For a night, run `.venv\Scripts\python.exe simulation_batch.py --minutes 480`. You can stop it at any time; finished matches are already saved. The screens read at most the newest 20,000 pool records (about 2,000 rounds).

If records cannot be saved, a red line at the bottom left of the game says so and why.

## Less match revenue (v1.5.1)

- **League matches pay 30% less** (the user's call: money still piled up after v1.4.0). That covers the league share, tickets, the win or draw bonus and the charisma bonus, in every league. Season prizes, cup money and player fees are unchanged. Saved careers use the new rate from their next match on.

## Season news and backstories (v1.5.0)

- **Season news page:** after the awards ceremony, a page shows the season just closed: every league's final table with UP and DOWN by the clubs that move, each league's champions, the I Am'nt Cup's top four and its best player, the season's awards, who retired (your players first) and the new free agents (strongest first, with class and strength). A line at the top says how your club did. Click any player to open their profile. **To the pre-season** (or Escape) goes on to the hub. You can open it again later from the Hall of Fame (**Season news**), where the arrows go through the earlier seasons. A one-league career shows its table in two columns.
- **Backstories:** the 72 characters from games and music (`GAX560`-`GAX631`) have longer backstories: how they came to the league, and a habit or two.
- Careers saved before v1.5.0 did not record each season's new free agents; for those seasons the page says so.

## Four leagues, free agents arriving, new characters (v1.4.0)

- **Four leagues of 8 (32 clubs)** are the new default: **League A, B, C and D** (New career > Leagues: One league, Two of 8, Three of 8 or Four of 8). Your 16 saved teams and the 16 new clubs make 32. The strongest 8 start in League A, the next 8 in B and so on (an empty-squads start draws the leagues at random). Every league plays every matchday. At the season's close the **top 2 of each lower league go up and the bottom 2 of the league above go down**.
- **Prize money is lower and drops by league** (the user's call: there was too much money about): the season prizes are 80% of the old scale in League A (or a single league), 70% in B, 60% in C and 50% in D. Champions win 320k / 280k / 240k / 200k; last place 32k / 28k / 24k / 20k. Match income and the cup stay as they were.
- **The I Am'nt Cup** takes all 32 clubs: a round of 32, then 16, quarter-finals, semi-finals and the final (five cup days).
- **Free agents arrive season by season.** Squads use 320 characters; only 64 more are on the market at first (an empty-squads start: enough for every squad plus 64). The rest wait, unseen: they cannot be signed, scouted or drafted. When a season closes, 16 of them arrive, plus one for every player who retired; the pre-season shows how many are new.
- **Screens:** the hub table has League A-D buttons; the pick page shows one column per league; the matchday list shows your match and your league first, then a count of the rest; the cup bracket fits a round of 32; the Hall of Fame shows all four champions.
- **Saved teams: one player, one team.** Four players were on two saved teams (Athena, Urist, Doug Funnie, Ingout), which kept Saint Orla, Armory Town and Bee Sanctuary out of careers. Each now stays on one team (Athena: Meme Nigz; Urist: Saint Orla; Doug Funnie: SRV; Ingout: Armory Town); Bee Sanctuary and Moss Bucket moved a bench player up. In Teams & presets, a player already on another saved team is greyed out and cannot be picked.
- **Roster:** the 64 made-up humans among `GAX001`-`GAX100` are gone (the 29 made-up elves, mossfolk, dwarves, turtles, ghosts and the fly stay, and so do the 7 humans your saved teams use). 72 new characters (`GAX560`-`GAX631`) come from World of Warcraft, Stardew Valley, Super Mario, The Legend of Zelda, nu metal and 1980s-2000s music, all on races the roster already had (Gerudo and Hylians are human, Kel'Thuzad undead, Rosalina celestial, King Boo a ghost, Diddy Kong a monkey, Krobus a monster, Ghirahim a fiend, Fi and the Great Deku Tree spirits). Same average as the other extras with a wide spread: Tingle and Mayor Lewis near the bottom, Ganondorf, Freddie Mercury, Malfurion Stormrage and Kel'Thuzad near the top.

## Characters from the Woopie Library (v1.3.1)

100 new career characters (`GAX460`-`GAX559`) from the 57 books of the Woopie Library: 57 named in the books (Fifi, Vando the Frox, Captain Flippers, Princess Armpit Hair, Ilar Fen, Eyrethin, Augustinium, Borin Slateborn, Durni Goodstone, Aelthar, Alyosha ...) and 43 figures the books leave unnamed, named here (the Anvil Bay shipwright Joss Knock, the beacon keeper Old Tamsin, the purple Do-Not-Poke, Minister Sock ...). Each description names its book and has an arena backstory. Same average strength as the other extras, but a much wider spread: Minister Sock, Cici and Nella are near the bottom of the whole roster, and Eyrethin, Malgrath, Augustinium and Sir Galdrien are among the very best (and priced to match). Every class has 9-15 of them. Mr. Putty Putty, Alice, Athena and Gerald were already in the master roster and were not repeated.

## Colours, kits and new clubs (v1.3.0)

- **24 team colours** (were 10): the ten neon ones, six more bright ones (Orange, Mint, Peach, Bubblegum, Violet, Pearl) and a deep set (Navy, Forest, Maroon, Plum, Bronze, Olive, Steel, Sand). Trims can use every colour too.
- **12 helmet patterns** (were 6): cross, ring, quarters (also one shoulder), twin, cap and spot are new.
- **Away colour:** in the kit picker, under the team colour. When two teams' colours are too close, the right side wears its away colour (with its own trim and pattern) instead of plain Cyan or Coral. Without a chosen one it is automatic: the trim colour when that is clear of the team colour, else a strongly contrasting colour. Click the chosen away colour again for automatic. The picker shows the away kit under the home preview.
- **New career clubs:** your saved teams join first as before, then Big Bay FC, Blue Woods, Botzinger Valley, AC Dry Falls, Fuh Qu, Furth Forest Ferns, Eitch Qu Island, StX Angels, White Forest FC, Attica, La Pichard, Minato, Heidelberg, Kalevipoeg, Minecraft IF and Kent Kno Hau (they replace the v0.50 clubs). A new career shows six saved teams under their new names: Poop as PoopieMan67, Black Glass Village as Black Glass Athletics, Spawn Point as Spawn Point Derpies, Turtle Neck as Turtle Neck United, Goopie as Goopie FC, SRV as Sprot SRV. Rename them in the team builder to see the new names everywhere. Saved careers keep their clubs.

## Career: bigger squads, more injuries, the spotlight (v1.2.0)

- **Squads of 8 to 10** (were 6 to 8): 5 starters and up to 5 on the bench. A new drafted career deals 5 + 5; computer clubs fill toward 10, and an empty-squads draft takes computer clubs to 9. Every healthy bench player can come on between rounds (the round break shows up to five substitutes). Existing saves keep their squads and grow to 8-10 at the next pre-season (your club must have 8 to start a season).
- **Injuries are more common:** a club can have up to **two** injured players at once (was one), and they come about twice as often: about 4-5 a club a season, with nobody injured on about 42% of matchdays, one on 42% and two on 16%. A club with two injured cannot take on another injured player in a transfer. The new-career setting reads "On: up to 2 injured at a time".
- **Spotlight** under the league table (leagues of 8, so both tiers of a two-league career): each matchday a different angle on the season's player stats, five names each, in a cycle that repeats through the season: **Top rookies** (points a minute, against the whole league; both leagues; from season 2), **Hardest hitters** (damage a minute and how that compares with their own class), **Top healers** (healing and saves), **Deadliest** (K:D), **Shield wall** (damage blocked) and **Last ones standing** (share of rounds survived). Rates need at least half the matches of the busiest player. In the pre-season it shows last season's final numbers. Your players are highlighted; click a name for the profile.

## Class powers (v0.70.0, tuned in v0.70.1, v0.70.2 and v1.1.0)

Every class has one extra power on a shared charge. The charge starts empty each round and fills in 30 s; every 25 damage dealt (healing done, for a Healer) takes another second off. Using the power empties it, so a fighter usually gets it twice a round, three times in a long or busy one. A thin ring round each fighter shows the charge; it glows when full. The AI waits for the right moment; when you play a fighter, press **W**.

- **Slinger, Knockout slug:** a heavy slug (35 damage) thrown hard enough to slam. A Tank's shield is knocked down for 3 s, a Healer's beam is cut for 3 s and 60 medkit HP spill, and anyone hit cannot catch a surface for 1.2 s. Braced Tanks are thrown too.
- **Melee, Blood blade:** for 7 s every strike that lands heals the Melee by the damage it did (used as a lunge starts, once hurt).
- **Healer, Bubble:** 4 s of invulnerability under fire (2 s before v1.1.0); it keeps healing.
- **Assault, Thruster:** in mid-flight, a burst toward the safest spot it can see, with a 3.5 s bubble (2.5 s before v1.13.0); the burst also reloads the rifle.
- **Tank, Shield charge:** a fast launch with the shield up at an enemy up to 475 away; the first enemy it hits takes a Melee-like strike (40 at the reference speed) and loses its grip for 1 s. The raised shield is wider than the body: an enemy within 40 in front is rammed without touching and pushed off its rock (v1.1.0). From v1.13.0 a ram that lands heals the Tank by the damage it did.
- **Sniper, Proximity mine:** left on its rock, one at a time. An enemy within 90 (60 before v1.1.0) sets it off for 30 damage and a push; a Shock caught in it cannot arc and a Healer cannot heal for 3 s. From v1.13.0 a teammate that close who is missing 30 health or more sets it off too: it gives every hurt teammate in reach 30 health instead of hurting them. The Sniper does not set off its own mine, but is healed when someone else does.
- **Grenadier, Concussion grenade:** a light blast (20 damage to each enemy caught; a raised shield takes it) and no friendly fire; enemies within 160 of the burst (110 before v1.1.0) are dazed for 2.5 s (wider aim, slower turning). A Melee caught is dazed for 5 s and cannot lunge while dazed (v1.1.0); it can still strike on contact. From v1.15.0 the AI throws it at a Melee first, then at the biggest crowd.
- **Shock, Drain arc:** the next arc that hits does 28 damage and heals the Shock by what it took.

The inspector shows a POWER bar with the time left and the uses so far. `class_sweep.py --no-powers` plays without powers (exactly as v0.69).

## Retirement, renewals, market search, scouting (v0.69.0)

- **Retirement:** every player starts at 0 seasons. A season counts when they play at least one match. Careers last 9-12 played seasons, set by lifespan, resilience, recovery and stamina. At Close season, players who reach their length retire for good. Profiles show "Season N of M" or "Final season", and the squad page and market tag final seasons. Award winners who retire join the Hall of Fame's **Retired legends** tab.
- **Renewals:** during the season, a contract that ends this season can be renewed for 1 season at the higher rate (current fee or 1-season market fee). You also pay a renewal fee now: 25% of that, at least 10k. Close season first lists your ending contracts with Renew buttons. The profile has a Renew button too.
- **Market search:** type in the search box to match names and descriptions (for example "Football" or "Woopie"). Class and race buttons filter the free agents.
- **Scout report** (hub, Your match panel): your next opponent beside your club, with league place, last 5 results, most dangerous player, class makeup, starting five, head-to-head and this season's stat comparison bars.

## The I Am'nt Cup (v0.68.0)

- A knockout cup every career season: all clubs (both leagues together) drawn at random; with fewer than 8 or 16 clubs, some get a bye. Each cup round has its own matchday between league matchdays; clubs that are out rest that day.
- One match per tie (your career's format). A draw goes to one sudden-death round; drawn again, more damage goes through. The last cup day has the final and the match for third place.
- Prizes: winners 250k, runners-up 150k, third 100k, fourth 60k; 20k for every tie won; each cup match 7.5k tickets and 8k to the winner.
- **Career > hub > I Am'nt Cup:** the bracket (scores, "sd" = sudden death, your club highlighted, places 1-4) and Cup stats (cup matches only). League tables and stats never count cup matches.
- Season end: an "I Am'nt Cup winners" card and a Cup MVP award in the ceremony; the Hall of Fame shows each season's cup winners and the most cups.

## Season awards and the Hall of Fame (v0.67.0)

- **Awards ceremony:** when you close a season, a card per award: the champions (League A and B), then Player of the Season (best points a minute), Top Killer, Best Healer, Best Shield (damage blocked) and Best Newcomer (first season in this career). Rate awards need half the most matches anyone played. Next / Skip (Escape skips). Honours only: nothing changes a player's attributes or price.
- **Career > hub > Hall of Fame:** every season's champions and award winners (click a name for the profile) and the all-time records (most kills, damage, healing, blocked, heal saves, matches, rounds won, awards, league titles). A player's profile lists their awards.
- **RndW%** (stats page): the share of rounds a player's side won while they played, counted from v0.67 matches on.

## Stats pages and deleting careers (v0.66.0)

- **Career > hub > Stats:** Your squad, Players (the whole league, filter by club and class), Clubs and Leaders. Click a column to sort (click again to flip), page with the wheel or Previous/Next, click a player for the profile; the arrows at the top right pick a season or All seasons.
- **Tournament > Stats:** Players, Teams and Leaders for the tournament (player lines are kept from v0.66 on; earlier matches show team totals only).
- **Delete** next to each saved career asks first, then moves the save into `careers/deleted` (move it back to bring it back).

## Empty-squads career, career roles, stats close (v0.65.0)

- **New career > Squads > Empty: build from scratch.** The same clubs as a normal career (your saved teams' names and kits too, then the league's clubs), but every club starts with no players and 1,100,000 credits; every character is a free agent at the usual price (season fee from the 8 price attributes, 1-4 season discounts), paid when signed. Picking your club opens a draft: every club, yours too, takes one free agent a round in a new random order every round (Draft page: Draft, Pass or Done; 6-8 players for you, computer clubs take 7 and a Healer and a Tank first; v1.2.0: 8-10 for you, 9 for computer clubs). Healers are scarce (14 for 16 clubs): take one early. After the draft the market opens. The squad page warns if you have no Tank or no Healer.
- **Saved setups (v1.14.0):** your squad page has three slots. **Save** keeps who starts and sits on the bench, everyone's class, the starters' roles and flank sides, and the focus-fire rule. **Load** brings it back; hover over it to see the players, classes and roles. Saving over a used slot asks for a second click. If a saved starter has left the club, the best fit for that class takes the place and the page says so. Setups are kept in the career file.
- **Roles in careers:** every club now plays Auto roles for its classes (before, the league's own clubs played everyone Free). On your squad page click a starter's role to change it, or "Auto roles" to go back; a lineup change returns to Auto roles.
- **Stats panel (S):** a Close (Esc) button; Esc closes the panel instead of opening the menu.

## Idle fixes (v0.64.0)

With nothing to shoot, fighters now face the fight (what they or a teammate in contact last saw, else the enemy side) instead of the wall they landed on. A fighter holding its role's spot with no enemy in sight for 8 s, while teammates fight somewhere it cannot see, moves to another spot its role allows that has a view of the fight ("Fight out of view: moving up to see it"). Healers restocking an empty medkit still hold still in cover on purpose. Code: `rifle.py` (`fight_point`, `idle_facing`), `tactics.py` (`watching`, `watch_bonus`).

## Animation (v0.63.0)

Fighters crouch toward the wall just before they push off, press flat for a moment when they land, and stretch along their flight when moving fast. Each shot flashes a glow at the weapon's tip (bigger for the Sniper, Grenadier and Slinger), the Slinger's band snaps forward, and Melee lunges leave fading afterimages with a crescent sweep on a landed strike. These extras follow the **Effects** setting (Off leaves only the bodies). Drawing only; results are unchanged. Code: `animation.py`, `fighter_art.py`.

## Impacts (v0.62.0)

Every kind of event has its own look: hits spray sparks out of the far side of the body, away from the shot; rock hits throw dust and stone chips out of the crater; grenade blasts send out a shockwave ring with burning debris and smoke; shields ripple where they are hit and shatter when they break; eliminations burst into slow-cooling embers. On the main menu, **Effects** steps Full / Light (fewer pieces, for slower computers) / Off, and **Screen shake** (blasts shake the arena) is Off by default; both are saved with the team presets. Effects are capped (at most 360 pieces at once on Full) and are drawing only, so results and replays are unchanged. Code: `impacts.py`.

## Stall fixes (v0.61.0)

- **No more idle stand-offs:** after 10 seconds in which nobody on either side has fired, lunged or struck (from 20 seconds into the round on), players who were waiting (Hold in its home zone, Support behind the line, Flank working its lane) stop waiting and roam the arena to find the enemy; their reason line reads "No contact for 10 s: hunting". An Escort keeps following its partner, who hunts. The first attack puts everyone back on their roles.
- **No more jittering in bullet holes:** a slow bump (under 90 px/s) always grabs the wall or rock, and the small recovery thruster never points back into a surface the fighter just bounced off. Before, a slow drifter could keep pulsing into a crater or the arena wall and bounce off, never able to grab it.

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

## Slinger (v0.42.0, tuned in v0.42.1 and v0.46.0)

The fifth Stage 6 class: a sling gun whose heavy slugs pry enemies off their anchors. Fit column **Sln**; letter `L`.

- **Slugs:** a little slower than rifle rounds (1000 against 1050; 800 before v0.42.1), reach 650. Eight per load, one every 1.2 s, a reload of about 4 s. 15-22 damage per slug from Slinger fit. Rock stops them; a raised enemy Tank shield takes them like any round.
- **Pry:** a slug that hits an anchored light fighter knocks it loose. The push points out of the surface it holds and sideways along the slug's travel, so it works even from the front, with the rock behind the target. A pried fighter cannot catch a surface again for 0.6 s. Braced Tanks hold, as against blasts. A slug that hits a drifting fighter shoves it along the slug's line, and from v0.42.1 it cannot catch a surface for 0.6 s either, so it sails past the rock it was heading for. A staggered fighter reads `NO GRIP`.
- **Wall slam (v0.46.0):** a fighter a slug knocked loose or shoved that hits rock or the arena wall at 120 or more (straight in) before its 0.6 s stagger ends takes 15-30 damage, more the harder it hits, credited to the Slinger. Once per slug. A slam kill reads like a slug kill.
- **Set-up (v1.13.1):** an enemy knocked loose or shoved by a slug takes 20% more damage from the Slinger's teammates for 7 s (v1.13.2; until it grabbed a surface before), also while it holds on. Every new slug starts the 7 s over. Four lime ticks around it show how long this lasts. Braced Tanks are not knocked loose, so they take no extra damage. The extra counts as the Slinger's damage, not the teammate's; the kill still goes to whoever lands the last hit. `Set up N` in the inspector is that extra.
- **Healer jolt (v0.42.1):** a slug that hits a Healer cuts its beam for 1.5 s (it reads `BEAM CUT`) and spills 30 HP from its medkit. The medkit's refill timer is not restarted (the user's call).
- **AI:** fights from about 500 units, like a Grenadier but a little closer. It fires first at a beaming Healer (anywhere, from v0.42.1) or a Sniper on an anchor, then (Core) an enemy inside the Core, then anyone who has held one spot for 2 s, then the nearest. Auto roles treat it like an Assault (Flank was measured in v0.43 and did worse).
- **Fit:** `slinger_fit` is balance .30, creativity .25, risk assessment .25 and adaptability .20. No attribute was shared with any other class fit (the user's call; since v0.47.0 the Healer also uses creativity), so a good Slinger is not simply a good Sniper, Grenadier or Shock: its fit correlates at most .40 with any other across the roster.
- **In a match:** lime class colour; a slug pouch on the back and a thick, short gun with a flared muzzle; slugs fly as fat grey balls with a short trail; a pried fighter trails a lime streak; a flying-slug badge; `Pried N  Cuts N  Slams N` in the inspector. Slug kills read `X flattens Y` in the report.
- Career history records `slugs`, `slug_hits`, `knock_offs` (enemies pried loose), `grab_blocks` (drifting enemies staggered) and `beam_cuts`, and for every fighter `times_knocked` and `medkit_spilled`. The builder's columns moved left again to fit the Sln column.
- **Measured (v0.46.0, class sweep pairings):** one Slinger scores 51% against the nine other entrants (v0.45: 39%), 44% against two Tanks (25%). A Slinger averages 0.72 kills, 247 damage, 2.5 slams and survives 45% (v0.45: 0.50, 206, 34%).
- **Measured (v0.42.1):** mid-table. A team with one Slinger in place of an Assault scored 46% in Elimination and 44% in Core (v0.42.0: 31% / 24%); with two, 28% / 32% (19% / 18%). The standard build scores 59% / 56%; one Shock 47% / 53%. A Slinger averages 0.51 kills, 204 damage, 1.3 enemies pried, 8.5 drifting enemies kept off a rock and 2.1 Healer beams cut a match, and survives about 24%. See DEVELOPMENT_LOG 0.42.1. Further balance is left for 6f.

## Shock (v0.41.0)

The fourth Stage 6 class: an arc projector that briefly shuts enemies down. Fit column **Shk**; letter `X`.

- **Arc:** instant, no bullet flight, reach 300, stopped by rock. It hits the first enemy whose body is on the aim line, and passes teammates by (the AI does not fire with one in the lane). Six arcs per cell, one every 0.9 s; the cell recharges in about 2 s. 14-20 damage per arc from Shock fit.
- **Jolt:** a hit enemy cannot fire, launch, use its thrusters or raise its shield for 0.8 s. Drifting and reloading go on. When the jolt ends, that enemy cannot be jolted again for 1.2 s, though arcs still hurt it.
- **Shields:** a raised enemy Tank shield facing the Shock takes the arc, its damage and its jolt.
- **AI:** lands about 250 units from the enemy and arcs from the anchor while one is in reach. It aims first at an enemy it can jolt now, then one that is shooting at a teammate, then a Sniper, Grenadier or Healer, then the nearest. An empty cell does not send it off to reload. Auto roles: the first Shock escorts an attacker (Advance or Flank first), a second advances. A Shock on Hold or Support gets a warning.
- **In a match:** violet class colour; a power cell on the back and a projector with coils and a forked emitter; a jagged arc on each shot; jolted fighters crackle and read `JOLT` under the body; a lightning badge; a `CELL` bar and `Jolts N` in the inspector. Arc kills read `X shocks down Y` in the report.
- Career history records `arcs`, `arc_hits`, `jolts`, `jolt_time` (enemy seconds taken away), and for every fighter `times_jolted` and `jolted_time`. The builder's rating columns moved left a little to fit the Shk column.
- **Measured:** a team with one or two Shocks in place of Assaults scored about 47% in Elimination. In Core, one Shock scored 53% and two 48%. The standard build scores 59% / 56%. A Shock averages 0.74 kills, 276 damage and 9 jolts a match. See DEVELOPMENT_LOG 0.41.0. Tuning is left for 6f.

## Melee (v0.40.0, tuned in v0.45.0)

The third Stage 6 class: a blade and no gun at all (the user's call). Fit column **Mel**.

- **Lunge:** from an anchor or a slide, or in mid-air as a dash (v0.40.1: the drift is replaced by the lunge), with a known enemy within 380 and a clear path, it launches straight at where that enemy will be, at 1.4x normal launch speed (about 420 px/s), once every 2 s (4 s before v0.45.0), or every 3 s on Hold, Advance or Flank (v1.13.0). Its other moves are ordinary launches.
- **Chain (v0.45.0):** a strike that lands readies the next lunge within 1 s (1.5 s on Hold, Advance or Flank), so a Melee can go straight on to the next enemy.
- **Armour (v0.40.1):** a Melee takes 30% less damage from guns: bullets, slugs and arcs. Blades cut it at full strength and, from v1.13.0, so do blasts: grenades (its own team's too), concussion grenades and mines.
- **Strike:** touching an enemy at a closing speed of 150 or more is a blade strike: 34-48 damage (from Melee fit), times closing speed / 300, kept between x0.6 and x1.4, so a full lunge hits for about 48-67. At most one strike every 0.8 s. The contact still bounces both bodies, knocking the victim off its anchor (a full lunge beats a braced Tank too). Teammates are never struck.
- **Shields:** a raised enemy Tank shield facing the Melee takes the blow; what the shield cannot hold goes through.
- **AI:** lands about 250 units from the enemy (less when Aggressive or on Advance), seen by one enemy at most, then waits for the next lunge (`next lunge in 2.1s`). It prefers targets that are alone, reloading or unshielded. It never reloads and does not try to give covering fire. Auto roles put Melees on Advance, then Flank; a Melee on Hold or Support gets a warning.
- **In a match:** crimson class colour, a blade with a guard and an empty sheath on the back; a slash arc on each strike; a blade badge, `M` in Live Squads, `BLADE` instead of ammo, a `LUNGE` bar and `Strikes N` in the inspector, and the lunge timer under the body. Blade kills read `X cuts down Y` in the report.
- Career history records `lunges`, `strikes`, `strike_hits`, `strikes_blocked` and `strike_damage`. The builder's fit line now uses class letters so six classes fit.
- **Measured:** in v0.40.0 a team with one Melee in place of an Assault scored about 24% (two Melees about 10%). With the v0.40.1 dash and armour, both builds score about 34% in Elimination, against the mirror control's 56%. In Core, one Melee scores about 40% and two about 29%, against 46%. Melees do best when Aggressive. See DEVELOPMENT_LOG 0.40.1. Final tuning is left for 6f.

## Grenadier (v0.39.0)

The second Stage 6 class. Pick it in the team builder like any class (fit column **Grn**).

- **Launcher:** four grenades, one every 1.4 s, reach 620, a slow reload. A grenade flies straight (no gravity), bounces off rock and the walls, and goes off when its fuse runs out or when it touches an enemy. The Grenadier sets the fuse for the grenade to reach its target, so most burst in the air beside it.
- **Blast:** radius 85. 51-68 damage at the centre (from Grenadier fit; 46-62 before v1.13.0), down to 35% of that at the edge. Rock shields fighters behind it, and a raised enemy Tank shield takes the blast for whoever it covers. Each blast bites a crater (radius 40; 26 before v1.13.0) out of nearby rock.
- **Friendly fire:** teammates, and the Grenadier itself, take a third of the damage an enemy would. A teammate eliminated this way is no kill; the report says `caught in X's blast`.
- **Knockback:** the blast pushes fighters away. A light fighter on an anchor is knocked loose; a braced Tank keeps its anchor.
- **AI:** fights from about 450 units, holds its anchor while lobbing, backs off from enemies closer than 150, and will not fire at an enemy with a teammate near it. From v1.15.0 it aims at a Melee first when it can lob safely. Auto roles treat a first Grenadier like an Assault; from v0.43 a second Grenadier goes on Support (measured against Hold, and against Support / Hold for both).
- **In a match:** grenades are dark shells with a team-coloured band and a light that blinks faster near the end of the fuse; blasts flash orange. A round bomb badge, `G` in Live Squads, `Blast hits N` in the inspector. Its hit rate is the share of grenades that hurt at least one enemy.
- Career history records `blasts`, `blast_hits` and `friendly_damage`. The builder's kit preview now shows the classes in rows of three.

## Sniper (v0.38.0)

The first Stage 6 class. Pick it like any class: click the class chip on a lineup or bench row in the team builder.

- **Long rifle:** five heavy single shots (38-52 damage each, from the player's Sniper fit), a slow bolt (2.2 s between shots), reach 1150 (the rifle's is 760), a faster round (1700 against 1050) and a slightly quicker reload. Shots from an anchor are very tight; while drifting they spread widely. A drifting target it hits is knocked harder.
- **Weak up close:** it turns more slowly with the scope up and fires slowly. Its AI only fires while drifting at an enemy closer than 320 (a snap shot).
- **AI:** the scope lets it pick out enemies as far as it can shoot. It prefers spots about 880 units from the enemy (less when Aggressive or on Advance, as for everyone) with one clear line rather than many. It holds its anchor while a target is in reach and moves back to range when an enemy gets within 320 (`Sniping from 940 units`, `too close, moving back to range`). From v1.15.0 it aims at a Shock first, however far away, unless another enemy is within 320.
- **Sniper fit** (the new **Snp** column in the builder) comes from perception, focus, patience and memory since v0.47.0 (see Class fits) in the roster file, which is only read. Auto roles put a Sniper on Hold if nobody holds yet, otherwise on Support; a Sniper on Advance gets an advisory warning.
- **In a match:** a ring beside the name, `S` in Live Squads, a longer and brighter streak for its rounds, and `Long N` in the inspector (hits from beyond 760). Career history records `long_hits`.
- Random sides: since v0.43.0 *Mixed by fit* can draft a Sniper (and every other class); *All Assault* stays the default.

## Management sweep (v0.37.0)

**Sweep:** double-click `run_management_sweep.bat` (or run `.venv\Scripts\python.exe management_sweep.py`). Like the role sweep it plays matches with no window on several processes and writes a text report and a JSON file to `sweep_results/`; it never records telemetry and never touches saved teams, tournaments or the character history.

- Team A tries every build (standard: Assault x3, Healer, Tank; two tanks; two healers; all Assault; from v0.38 one or two Snipers, from v0.39 one or two Grenadiers, from v0.40 one or two Melees, from v0.41 one or two Shocks, from v0.42 one or two Slingers, in place of Assaults) with every style (Defensive, Balanced, Aggressive), using the builder's suggested roles and the call Auto; `standard_free` has no roles and the call Off.
- Team B is always the standard build with suggested roles, Balanced, call Auto, so `standard_balanced` is the mirror match (about 50% expected).
- Every setup plays the same seeds in Elimination and in Core, single rounds, each seed twice with the teams swapped.
- 12 seeds by default: 2064 matches with the Sniper, Grenadier, Melee, Shock and Slinger builds, about 65 minutes on this PC (v0.37: 624, 20 minutes). `--quick` runs 4 seeds; `--setups`, `--modes elimination` and `--seeds N` pick less.
- The report has a table per mode (score with its noise band, how wins and losses came, margin, fighters lost and killed, length, Core control), then averages by build and by style, Team A's fighters by class (v0.38), and the change from Elimination to Core per setup. The first sweep's results are in DEVELOPMENT_LOG.md (0.37.0).

## Extra characters (v0.51.0 - v0.51.2)

567 extra characters for careers live in `lbs_references/gravity_extra_characters.csv`: 100 made up (`GAX001`-`GAX100`; since v1.4.0 only 36 remain), since v0.51.1 50 from Game of Thrones, Dune and Battlestar Galactica (`GAX101`-`GAX150`), and since v0.66.1 264 more (`GAX151`-`GAX414`: anime, games, cartoons, films, footballers, basketball players, F1 drivers, tech founders, chefs, scientists, philosophers, biblical and mythic figures; slightly weaker than the master on average, every class covered), since v0.66.2 45 Woopie-world dwarves, elves and mossfolk (`GAX415`-`GAX459`), and since v1.3.1 100 characters from the Woopie Library books (`GAX460`-`GAX559`: Fifi, Vando the Frox, Captain Flippers, Princess Armpit Hair, Ilar Fen, Eyrethin, Borin Slateborn, Aelthar, the Brothers of St Orla and more; the same average as the other extras but a much wider spread, from Minister Sock to Eyrethin), and since v1.4.0 72 from games and music (`GAX560`-`GAX631`), next to the master roster, which is never written. Same columns as the master; you can edit them in a spreadsheet like the master.

- Attributes follow the master roster's own pattern (each attribute's average and spread, and which attributes go together), about 2 points lower on average with fewer extremes (12-94). Overall strength averages 65.7 against the master's 69.2 (range 57-77, inside the master's 50-87).
- Species and names are made up: 71 human, 11 elf, 9 mossfolk, 4 dwarf, 2 turtle, 2 ghost, 1 fly (63 M, 29 F, 8 X). Each has a short description naming their two best attributes and their weak spot.
- **The 50 from the three series** (18 Game of Thrones, 16 Dune, 16 Battlestar Galactica) start from the same pattern; their defining traits are set by hand (Tyrion's mind, the Mountain's strength, Starbuck's flying, the Baron's cruelty) and the rest is lowered so they average like the master roster (strength 69.0 against 69.2; Brienne, Paul Atreides, Starbuck and Number Six near the top at about 81, the Baron and Daenerys about 57). Home worlds as nationality (The North, Caladan, Arrakis, Caprica, ...), Fremen and Cylon religions, humanoid Cylons as species `cylon`. Shown as Lee Adama and Sharon because the master already has an Apollo and an Athena.
- **Backstories (v0.51.2):** each description ends in `Backstory: ...`, a few sentences on where the character came from and how they ended up in zero-g. Edit them freely.
- They appear in Teams & presets and in careers (as free agents and on benches). **Random sides and the sweeps still draw only from the master roster**, so random matches and replays are unchanged.

## Career mode (v0.50.0, step C1)

**Career** on the main menu. The league is the **Morfigo Floater League** (`career.LEAGUE_NAME`). One career is one save (`careers/career_*.json`, next to `team_presets.json`): a league of clubs over seasons, and you manage one club. Money and contracts arrived in C2 (v0.52.0, below); transfers arrived in C3 (v0.56.0), player growth arrived in C4 (v0.57.0), injuries in C5 (v0.58.0), relationships in C6 (v0.59.0).

- **New career:** choose 8, 10, 12, 14 or 16 clubs, a single league (meet once) or double (home and away), the mode and the format. Your saved teams join as clubs with their starters and classes; new clubs (Orbit Wolves, Nova Rangers, Comet United, ...) fill the rest, each with its own kit. Players are dealt at random and the new clubs are evened out to about the roster average; your saved teams keep the players you picked.
- **Squads:** 5 starters and 3 on the bench (v1.2.0: 5 on the bench). Everyone not in a squad is a free agent (v1.4.0: 64 at first, the rest arrive season by season). (With the master roster alone, 16 clubs would get only 2 on the bench.)
- **Pick your club**, then each matchday: **Watch match** plays yours in the arena (the result is saved when it ends), or **Play instantly**. The other clubs' matches play in background processes at the same time (up to 8 at once), so you can watch yours meanwhile. **Next matchday** opens once every match is in.
- **Table:** win 3, draw 1, loss 0; then survivor difference (point difference in three-round matches), damage difference, name. At the end of a season the champion is shown and **Start season N** begins the next with the same clubs and new fixtures.
- **Squad:** click a player, then another, to swap them between starters and bench; click a class to change it.
- **Your clubs:** 16 clubs are saved as team presets (your six teams plus ten made in v0.50.0, no player in two teams), so you can edit any of them in Teams & presets. A league takes saved teams first and only makes new clubs if it needs more.
- **Saved careers** lists your careers (newest first) to continue. The bottom-row button that used to say "Career statistics" is now **Statistics** (same page).

### Money and contracts (v0.52.0, step C2)

- **Contracts** run 1 to 4 seasons. The fee is paid at the start of every season of the contract; longer deals cost less per season (90%, 80%, 70% of the 1-season fee). You cannot release a player: contracts end only when a season closes.
- **Price:** the mean of strength, perception, composure, charisma, determination, deception, intelligence and balance sets the season fee (about 18k to 478k in a 30-matchday season). The market shows it as "Value".
- **Market** (hub button): free agents with their best and second-best class (v0.52.1), strength, charisma, value and fee per season; sort by price, strength, charisma or name. Click one for the backstory, the 8 price attributes and the contract lengths, then Sign.
- **Squads** hold 6 to 8 players (8 to 10 from v1.2.0). Sign in the pre-season (pay the full season fee) or mid-season (pay only the rest of the season).
- **Season end:** "Close season" pays prize money (400k for the champion down to 40k for last) and ends the contracts that run out. In the **pre-season** you pick free agents first; computer clubs sign only when you press **Start season**. You cannot start with fewer than 6 players unless you cannot afford anyone; then the league adds the cheapest free agents and your club may go into debt. A club in debt cannot sign.
- **Income per match:** 30k league share, 7.5k tickets, 8k for a win or 3k for a draw, plus a **charisma bonus**: 250 for every point above 60 of the highest charisma among the players who played (starters, and substitutes who came on). Since v1.5.1 a league match pays 70% of these amounts.
- Clubs start with 500k; season 1 fees are covered. Career files from before v0.52 cannot be opened.

### Two leagues (v0.54.0, step C2c)

A new career is two leagues of 8 by default, **League A** and **League B** (choose One league in the new-career settings for a single league of 8-16). The 8 strongest clubs start in League A; you may manage a club in either. Both leagues play each matchday. When the season closes, the top 2 of League B go up and the bottom 2 of League A go down. Prize money and match income are the same in both leagues, and a season earns the same money whatever its length (each match in a 14-matchday league pays 30/14 as much as in a 30-matchday one). On the hub, the League A / League B buttons switch the table.

### Relationships (v0.59.0, step C6)

Players who play matches together for the same club grow familiar: a pair is fully familiar after about 20 matches together and drifts apart after a season without playing together. Each pair has one bond attribute: coordination, tactical awareness or composure. In career matches a player gets up to +5 to the bond attribute of their most familiar starter. The squad page shows each player's chemistry and boost; profiles list their closest partners. Familiarity exists only in a career save; other matches are unchanged.

### Injuries (v0.58.0, step C5)

A club can have only one injured player at a time, and averages about 2 injuries a season (1-3 in most seasons). (v1.2.0: up to two at a time, about 4-5 a season.) After a match, a player who was killed may be injured: low resilience makes it likelier. Recovery sets the length, 1-4 matchdays. An injured starter misses matches; the bench player with the best fit for that class plays instead, without changing your lineup. Missed matchdays do not count against growth. Injuries heal over the pre-season and can be turned off when you make a new career.

### Player growth (v0.57.0, step C4)

Players grow from playing. When a season closes, everyone who played at least a quarter of the matchdays gains 2-6 attribute points for a full season (more with high learning, proportionally less for part of a season), in the attributes of the class they played most. An attribute grows at most +10 in a career and never past 99. Players who barely played lose 1 point of that growth, 2 if they did not play at all; never below their roster values. Growth raises prices and strength and is used in matches; it is kept in the career save only. The pre-season lists how your players changed; profiles show grown attributes in green.

### Transfers (v0.56.0, step C3)

The market has three tabs. **Free agents** as before. **Transfer list:** other clubs' players for sale, with their price; buy at that price. You can also buy a player who is not listed from their profile (**Make an offer**), at the standard fee (the fees still owed on their contract), or 1.5x for one of that club's best two. **Your players:** list a player at 80-150% of the standard fee; every club that wants them bids at the next matchday (at once in the pre-season), and you pick an offer or none. Clubs bid only for players who make their starting five stronger, never above what the player is worth to them, and keep a money reserve. **Release** pays the rest of a contract at once. Every buy, sale and release asks for confirmation first. Computer clubs list players when short of money or out of form; form compares a player only with others of the same class (damage, healing and shield blocking all count). A player moves at most once a season, and no club drops below 6 players.

### Training camps and scouts (v0.55.0, step C2d)

Spare money has two uses. **Training camp** (button on your squad page): pick a player and an attribute; they get +5 to it (max 99) for half the season's matchdays and keep playing with the boost. One camp per player at a time; the price is 30% of the player's season fee (at least 20k). The list shows what each attribute feeds; five attributes do nothing in matches and cannot be picked, and a charisma camp raises the charisma income bonus. **Scouts:** other clubs' fits, ratings, attributes, values, fees and strength show "?" until you buy a scout report on that club (40k, on the club's page or a hidden profile); it lasts the rest of the season. Free agents and your own players are always shown, and match stats are public.

### Player profiles (v0.53.0, step C2b)

Click a player's name on your squad page, the **Profile** button for a free agent in the market, or a club in the league table and then one of its players. The profile shows their club and contract, every class fit, their match ratings and price attributes, their backstory and contract history (next to a blank frame kept for a profile picture), and a statistics row per season plus the career total: matches, win %, kills, deaths, K:D, damage and healing per minute, hit %, survival %, shield damage blocked per minute, heal saves and minutes played. Stats are recorded from every career match from v0.53 on.

Code: `career.py` (league, fixtures, table, saving), `career_runner.py` + `career_worker.py` (background matches), `career_ui.py` (screens).

## Sound (v0.49.0)

Every sound is generated in code when the game starts (sine, square and noise waves with short fades; standard library only, about 0.2 s), so there are no sound files. Sounds follow what the screen shows:

- **Weapons (heavier since v0.60.0):** rifle and sidearm crack-and-thump, sniper crack with a long echo, slingshot band twang, launcher thunk, crackling blast, arc zap, blade whoosh on a lunge and a ringing shing on a landed strike.
- **Hits and effects:** hit tick, shield ping, shield break, pry clang (knock), wall slam thud, jolt crackle, elimination (a tone sinking and fading away, v0.60.0), rock crunch when cover breaks.
- **Movement (quiet):** launch whoosh, catch, slip scrape, body bump.
- **Match and menu:** button click, rising chime when a round starts, falling chime when it ends, a tone when the Core changes hands.

Each sound is panned left or right by where it happens and scaled by how strong the event is; the same sound starts at most every 45 ms and at most 16 play at once, so a big fight stays clear. Since v0.60.0 the deep bass is cut from the weapon, blast and elimination sounds (easier on the ears). **Sound** on the main menu (right of SELECT ARENA) steps the volume Off, 20, 40, 60, 80, 100% (default 60%, saved with the team presets); **O** mutes and unmutes during play (M is already next arena). With no audio device the game runs silent. Headless runs, sweeps and tests never make sound, and sound only reads the match, so results and replays are unchanged. Code: `audio.py`.

## Window size on laptops (v0.48.0)

The game tells Windows it handles display scaling itself, so at 125% or 150% scaling Windows no longer enlarges the window past the screen edges (text is sharper too). It opens the largest window with the game's proportions that fits the screen (95% of its width, 85% of its height), never larger than 1440 x 860, and draws everything to fit. **F11** switches full screen on and off; the window can still be resized or maximised. Code: `window_fit.py`. Nothing in a match changes.

## Class fits and star health (v0.47.0)

The user's attribute review after 6f: class fits now share almost nothing, so a character good at one class is not simply good at all of them. A fit sets the class's strength (heal rate and medkit, shield, strike, blast, arc or slug damage) and who plays what in a *Mixed by fit* draft; Assault fit is advice only.

| Class | Fit |
|---|---|
| Assault | dexterity .35, discipline .25, stamina .20, determination .20 |
| Healer | empathy .40, intelligence .25, learning .20, creativity .15 |
| Tank | resilience .40, loyalty .20, recovery .20, stamina .20 |
| Sniper | perception .35, focus .25, patience .25, memory .15 |
| Grenadier | technical aptitude .35, tactical awareness .30, coordination .20, focus .15 |
| Melee | strength .30, agility .30, courage .20, aggression .20 |
| Shock | composure .30, speed .25, deception .25, aggression .20 |
| Slinger | balance .30, creativity .25, risk assessment .25, adaptability .20 |

- Shared on purpose: stamina (Assault, Tank), focus (Sniper, Grenadier), aggression (Melee, Shock), creativity (Healer, Slinger). The closest pair of fits now correlates 0.58 (Melee, Shock); before, 0.81 (Assault, Shock).
- A Tank's mass still comes from strength, outside its fit. The general ratings (aim, grip, launch, mobility, handling, judgment, durability) are unchanged.
- **Star health:** +1 health for every one of the 28 attributes the game uses that is above 90 (`characters.STAR`). Most players get 0-2; the most gifted one +13 (health is 150-250 from durability).

## Class sweep (v0.44.0)

**Sweep:** double-click `run_class_sweep.bat` (or run `.venv\Scripts\python.exe class_sweep.py`). It plays matches with no window on several processes and writes a text report and a JSON file to `sweep_results/`; it never records telemetry and never touches saved teams, tournaments or the character history.

- Ten entrants, each with at least one Tank and one Healer: standard (Assault x3, Healer, Tank), two Healers, two Tanks, one Sniper, one Grenadier, two Grenadiers, one Melee, one Shock, one Slinger (each in place of an Assault), and *mixed*: a random draft with Mixed by fit classes.
- Round-robin: every entrant meets every other one (45 pairings) on the same seeds and arenas, in Elimination and in Core, single rounds. Both teams play Balanced with the suggested roles and the call Auto.
- Each seed is played twice: the second time the two builds trade players and sides.
- 12 seeds by default: 2160 matches, about 70 minutes on this PC. `--quick` runs 4 seeds; `--entrants`, `--modes` and `--seeds N` pick less.
- The report has standings (score over every opponent, per mode, with its noise band), head-to-head tables (each row's score against each column; both modes, then each mode), the classes the mixed drafts used, and every fighter by class. The first results are in DEVELOPMENT_LOG.md (0.44.0).

## Match reports (v0.36.0)

After a round, press **V** (or **Report** on the summary or the round break) for the match report:

- **Match:** the result, one line per round (who won, how, how long, points, substitutions), each team's totals, every player's line over all rounds, and the best performer per side.
- **Round 1-3:** how the round was decided, substitutions made before it, key moments (eliminations with the numbers left, first blood, doubles, the Core changing hands), team calls and order changes, and each fighter's line.
- Left/right arrows switch tabs; **Esc** or **V** closes it.
- In a tournament, click a played result in the fixture list to open its report (matches played from v0.36 on).
- Team history now counts a three-round match as one match, won or lost on survivor points.

## Core mode (v0.35.0)

Click **Mode** in the main menu's Current match panel to choose **Elimination** (the game as before) or **Core**; the choice is remembered and starts a new match. Tournaments choose their mode at setup.

- The **Core** is the circle in the middle of the arena. It opens 30 s into the round (a dashed ring counts down until then).
- While it is open, a team gains control time whenever only it has fighters inside. With both teams inside it is contested and nobody gains. The zone takes the holder's colour; the top bar shows each side's control and a bar toward 25 s.
- **25 s of control** takes the round. Eliminating the other side still wins. At the 120 s limit the team with more control wins; level control is a draw.
- Fighters are drawn to the Core more as the round goes on, and more when their team is behind on it. Advance and Free fighters go first; Hold, Escort and Support keep more of their role. An Auto team call pushes when the team is behind on the Core.
- Core works with single rounds and three-round matches (survivor points as usual).

## Three-round matches (v0.34.0)

Click **Format** in the main menu's Current match panel to choose **Single round** (the game as before) or **Three rounds**; the choice is remembered and starts a new match.

- All three rounds are played. Each starts at full health on a fresh copy of the map, with the same teams on the same sides.
- **Survivor points:** the round winner scores one point for each fighter it has left (1-5); the loser scores 0; a drawn round is 0-0. More points wins the match; equal points is a draw. The points show beside each side name in the top bar, the round under the clock.
- **Between rounds** a panel shows how the round ended, the points so far and both squads with each player's last round. Click a starter, then a substitute of the same team (or the other way round), to swap them for the next round: the substitute takes the starter's slot and role and keeps their own class. Press **Enter** (or the button) to start the next round; tactics carry over and can be changed with the pills or **G**. A random side has no bench.
- After round 3 the summary covers the whole match. **R** replays it from the lineups as picked.
- **Tournaments** can be played in three-round matches (choose at setup). The table then ranks ties on point difference (PD). Simulated matches keep their starters.

## Bench (v0.33.0)

In **Teams & presets**, picks after the fifth starter join the **BENCH** (up to three substitutes, rows S1-S3 under the lineup). Each substitute has a class chip; **To lineup** moves them into a free starting slot (they start as Free; set the role after), and x removes them. Substitutes are outlined in the roster list. Save the team to keep the bench.

Substitutes are swapped in only between rounds of a three-round match (v0.34.0). A substitute cannot face their own team, a random side never drafts one, and tournament entrants may not share substitutes. Changing only the bench keeps the lineup revision.

## Team roles (v0.28.0, Flank and Escort v0.29.0)

In **Build a team**, click the role chip on each player to give them a job. You can give any role to any class, and repeats are allowed. **Auto roles** suggests a set from the classes. Warnings point out unusual mixes but never block them. Roles only change what fighters prefer; physics, ammunition and emergencies still decide what happens.

- **Free:** decides alone, exactly as before roles existed. This is the default, and random drafts are always Free.
- **Hold:** keeps a home zone a third of the way from its own wall and returns there after reloading. Select a Holder, or press **D**, to see its zone.
- **Advance:** moves up toward the enemy wall and fights at closer range.
- **Flank:** works the top or bottom lane in the middle of the arena and presses the enemy from the side. Flankers on one team spread over both lanes. It leans a little toward side-on angles, but measured crossfire is about the same as a Free fighter's: what it adds is lane presence.
- **Escort:** stays with a partner and covers them first; a Tank on Escort shields its partner first. The chip shows who it guards ("Escort 4" guards lineup slot 4); right-click the chip to pick another teammate. If the partner goes down, the Escort plays Free for the rest of the round.
- **Support:** stays behind the front line. Covering, healing and shielding come first.

**Roles pull harder since v1.13.0.** Hold, Advance and Flank fight from their spot and go back to it afterwards. They leave only when badly hurt (under 40% health), to reload in cover nearby, or to help a teammate within 350 units. In a quiet spell they stay on the job for 20 seconds before they go looking for enemies (Free fighters: 10). An Advance still stops on the way up to fight an enemy within 420 units. Escort and Support are unchanged. Teams where everyone is Free play as before.

**The class shapes the role (v1.13.0):**

| Class | Hold | Advance | Flank |
| --- | --- | --- | --- |
| Tank | shields the zone when shot at | leads the way up, shield raised | charges from the side |
| Sniper | takes the spot with the longest view | stops at the first good firing spot | looks for a sideways angle |
| Grenadier | lobs from the zone | stops at mid range | lobs into the side |
| Melee | lunges only at enemies who come in | goes up to meet enemies and lunges | waits in the lane |
| Healer | heals from the zone | stays just behind the front teammate | heals a fellow Flanker first |
| Shock, Slinger | fight from the zone | get close | a Slinger knocks enemies toward walls |

**Flank side:** right-click a Flank role (Build a team, or your squad page in career) to pick **Auto**, **Top** or **Bottom**. Auto takes the side with fewer enemies at the start, and two Flankers on Auto split up. If both are set to the same side, both go there. Computer clubs use Auto.

On the roster cards, a triangle means Advance, a block Hold, a chevron Flank (pointing to its lane), two linked dots Escort and a ring Support. The selected fighter's reason line starts with its role. Select a fighter, or press **D** for everyone, to see Hold zones, flank lanes and escort links.

## Focus fire (v1.13.0)

**Team rule:** the **Focus** button in Build a team and **Focus fire** on your career squad page step through Off / Weakest enemy / Healers first / Most dangerous. It is Off unless you change it, and computer clubs never use it.

**In a match:** click an enemy and press **X** to make that enemy your team's focus. X on it again clears it; X on another enemy switches. It ends when that enemy goes down, and it beats the team rule. The focus gets corner marks in the arena and a coloured edge on its card. Your team is your club in a career match, otherwise the side you are playing, otherwise the left side.

The pull is medium: fighters shoot the focus when they see it and it is not much further away than the nearest enemy, and lean toward spots with a clear view of it. Otherwise they shoot as usual.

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

## Personality (v0.32.0)

Every AI fighter now plays a little more like its character. Only traits that make sense here are used; the roster CSV is shared with other projects, so unused columns are fine.

- **Aggression** and **risk judgment** work as before. The reason line now starts with **Bold:** or **Cautious:** when a fighter's aggression tipped its choice.
- **Patience** is subtle: a patient fighter keeps its plan and waits on an anchor up to 15% longer, an impatient one up to 15% shorter. The reason line says **Patient:** or **Impatient:** when that made the difference.
- **Panic** is the only time a fighter ignores its role and the team call. Steadiness is discipline and composure, half each. A fighter below 50 steadiness that is cornered (under 20% health with an enemy within 600) may panic, rolled once per cornered spell: up to 40% at the very lowest. An aggressive one (50+) charges the nearest enemy, the others bolt into the open instead of to cover. It lasts up to 5 seconds, and the reason line reads **Desperate at 12%: ...**. It is rare: about one panic every five matches.
- **Loyalty** is not used, and discipline never affects obedience.
- Random drafts play with personality too, so the replay fingerprint changed. `World(personality=False)` replays v0.31 matches exactly.

**Trait sweep:** double-click `run_trait_sweep.bat` (or run `.venv\Scripts\python.exe trait_sweep.py`). It plays random-draft matches with no window, each seed twice (personality on and off), and writes a report and a JSON file to `sweep_results/`. 200 seeds take about 8 minutes; `--quick` runs 40. It never touches saved teams, tournaments or the character history. The report shows styles by trait band, a panic table, the on-minus-off style shift and a broken-character check (fighters stuck 15 s+ on one anchor, or alive 30 s+ without firing). The first results are in DEVELOPMENT_LOG.md (0.32.0).

Career statistics and the telemetry reader add a **BY PERSONALITY** table; see TELEMETRY.md.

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
- **Trim:** Dark, White, Black or a palette colour. It shows on the helmet and across the back of the shoulders. A trim too close to the team colour is struck through. (v1.3.0: 24 colours, 12 patterns and an away colour; see above.)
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
- **Performance readout:** small grey numbers under the arena: frames per second, process CPU (100% = one core), milliseconds for simulation and drawing, simulation steps per frame, and the window size with its scale. **F3** hides or shows it. **F11** switches full screen on and off (v0.48.0). Since v0.21.0 everything is drawn at the window's own resolution, so a maximised window stays sharp.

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
- **Random sides:** the **Random-side classes** button switches between *All Assault* (default, comparable with older history) and *Mixed by fit* (best healer fit plays Healer, best remaining tank fit plays Tank; from v0.43 the other three play their best attack class: Assault, Sniper, Grenadier, Melee, Shock or Slinger, at most one of each but Assault, the strongest single fit chosen first). It applies at the next reset.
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
