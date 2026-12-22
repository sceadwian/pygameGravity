# Development log

Current version: **1.15.0**. Application version lives in `version.py` and appears in the window title and sidebar.

Record each user-visible development increment here, newest first, with its version, date, changes, and validation. Keep `version.py` synchronized. Earlier version numbers below were assigned retrospectively from this project's development history; they do not represent Git tags or published releases.

## 1.15.0 — 2026-12-22

**Snipers aim at Shocks first, Grenadiers at Melees.** A Sniper picks a Shock in view before nearer enemies, unless another enemy is within 320. A Grenadier picks a Melee it can lob at safely, and throws its concussion grenade at a Melee before the biggest crowd (unless that Melee is already dazed). A team's focus still comes first. Computer clubs do the same; the player's own fighter is not affected.

With a Shock and another enemy both in view, Snipers shot at the Shock 69% of the time (57% before). Grenadiers shot at the Melee 88% of the time (60% before), over 24 matches each. Two Snipers beat two Shocks in 61% of 72 matches (58% before) and two Grenadiers beat two Melees in 61% (56% before); both changes are within chance. All 557 tests passed. Matches without these pairings replay as before. The engine mark changed, so older records need "Engine: All".

## 1.14.1 — 2026-12-22

**Faster matches and sturdier background play (code review).**

- Sight checks against damaged rock and body collisions do less work: match simulation takes about 40% less processor time. Replay checks give the same results as before. The engine mark changed, so older records need "Engine: All".
- A match you watch saves its character history every 5 seconds and at the end, not twice a second.
- A career builds each background match once instead of on every frame.
- A background match that fails twice, or runs longer than 10 minutes, is no longer retried forever. The season page shows the reason and a button to try again.
- Removed unused imports and four unused functions.

The full test suite passed.

## 1.14.0 — 2026-12-22

**Saved team setups in a career.** The squad page has three slots to save and load your setup: starters and bench, classes, roles, flank sides and the focus-fire rule. Hover over Load to see what a slot holds. Saving over a used slot asks for a second click. A saved starter who has left is replaced by the best fit for the class. Older careers open with three empty slots.

Messages from the season page no longer cover the squad page's buttons. All 11 career test files passed. The fighting rules did not change.

## 1.13.2 — 2026-12-22

**Longer Slinger set-ups.** The 20% extra damage from a Slinger's teammates now lasts 7 seconds after a slug knocks an enemy loose or shoves it, even once the enemy holds on again. Each new slug starts the time over. Four lime ticks around the enemy show it.

**Selected fighter's stats.** The class numbers (Set up, Slams, Blocked, Healed and so on) moved to their own line. Longer ones ran off the sidebar.

Quick tests passed. The effect on win rates was not measured (the user's call); in 28 trial matches the bonus added 43 damage a match with one Slinger and 55 with two, up from 24 and 33.

## 1.13.1 — 2026-12-22

**Slinger set-ups.** An enemy knocked loose or shoved by a slug takes 20% more damage from the Slinger's teammates until it grabs a surface again. The extra counts as the Slinger's damage; the kill goes to whoever lands the last hit. The lime streak stays on the enemy while the bonus lasts, and the inspector shows the Slinger's total as "Set up".

The Slinger tests pass. In 28 trial matches the bonus added about 24 damage a match with one Slinger and 33 with two. Its effect on win rates was not measured (the user's call); two Slingers won 38% in v1.13.0.

## 1.13.0 — 2026-12-22

**Stronger roles.** Hold, Advance and Flank fight from their spot and go back to it. They leave it only when badly hurt, to reload in cover nearby, or to help a teammate close by. An Advance stops on the way up to fight a close enemy. Each class plays these roles in its own way. Escort, Support and teams with everyone on Free play as before.

**Flank side and focus fire.** A Flank can be set to Auto, Top or Bottom (right-click the role in the builder or career squad). A team can prefer the weakest enemy, Healers or the most dangerous enemy (off by default). In a match, select an enemy and press X to make your team focus on them; press X again to clear it. Computer clubs do not use focus fire.

**Classes.** Melee takes full blast damage, and waits 3 seconds between lunges on Hold, Advance or Flank (2 seconds otherwise). A Sniper's mine heals teammates. A Tank heals by the damage its power charge does. The Assault bubble lasts 3.5 seconds. Grenadiers blast bigger holes and do about 10% more damage.

All 542 tests passed. Time spent on the job rose from 30 / 32 / 32% to 47 / 55 / 47% for Hold / Advance / Flank (280 matches, measured before the slower Melee lunge). Against the standard team, over 300 to 340 matches each: one Melee 58%, two Melee 56%, two Snipers 57%, two Shocks 55%, all about +-5. Matches with everyone on Free replay the same as before the role changes. The fighting rules changed, so older records are hidden unless "Engine: All" is picked.

## 1.12.0 — 2026-12-19

**Portraits throughout team selection and career history.** Player faces now accompany team builder candidates, starters and substitutes, matchup previews, scouting reports, round breaks and fighter stats. Season winners, retired legends, individual records, leaderboards, player history and team statistics use the same portrait cache. Added small portraits to spotlights, draft picks, renewals, training and partner lists. Long names fit the available column.

Rendered ten screens at 960 × 600 and 1440 × 860 using temporary data. All 118 targeted tests passed. Rechecked 20 stats, awards and news tests after refining the labels and team overview.

## 1.11.0 — 2026-12-19

**Season awards and career news.** Individual winners get a gold-framed portrait with a trophy badge. Team titles retain the full trophy. Season news shows clickable portraits for award winners, contract renewals, retirees and free agents entering or leaving the market.

Rendered both screens at 960 × 600 and 1440 × 860 in a simulated career. Verified that visible news portraits opened the corresponding profiles. All 41 targeted career tests passed.

## 1.10.0 — 2026-12-19

**Match portraits.** The live sidebar shows cached 22 px faces beside fighter abbreviations. Health and resource bars are shorter to keep the arena and sidebar widths unchanged. Match and round report rows use the recorded character IDs and fit long names to the remaining space.

Checked a live match and both report tabs at 1440 × 860. Median headless draw time for ten fighter cards was 0.51 ms before and 0.53 ms after, with no cache misses in 9,600 warm portrait draws.

## 1.9.0 — 2026-12-19

**Roster and market portraits.** Added portraits beside starters and substitutes on the managed squad and other clubs' rosters. The Free agents, Transfer list and Your players tabs show thumbnails and a larger portrait for the selected player. Names shorten to fit the available space. Clicking a squad portrait opens the profile.

Rendered both squad views and all three tabs at two resolutions in a temporary career. Verified portrait clicks and ran 33 passing profile, transfer, free agent and bench tests.

## 1.8.0 — 2026-12-19

**Career profile portraits.** Story and contracts now shows a portrait for each of the 690 roster IDs, including 48 alternate designs. Images are loaded on demand from `portraits/images/<character_id>.png` with bounded caches and a silhouette for unavailable art. Replace an image and restart to see new art. The manifest records the imported styles. No editor or career save conversion is required.

Validation covered all 690 tiles, a missing ID, profile rendering at two window sizes in a temporary career, and 13 passing career profile and character tests.

## 1.7.0 — 2026-12-19 (approved 2026-12-19)

**Computer clubs renew one player a season, and the market is cut back to 64** (the user: "computer teams renew one player every season. so if 2 players need renewal. computer teams will let one go and keep the better one").

- **Cause of the growing market:** 16 new players arrive every season, but nobody leaves until retirements start around season 11. Ended contracts were not the cause: most of those players sign again before the season starts. The waiting list also ran dry around season 15.
- **`retirement.py`:** `club_renewals()` (called by `close_season` after prizes and growth, before contracts end): each computer club renews its strongest expiring player for one season on the user's terms (`renew_terms`). A club must be able to pay the renewal fee and all next season's fees (`RENEW_KEEP = 0` left over), else it tries the next best. Final-season players are skipped. `renew` and the clubs share `_extend`; only your own payments go in the ledger.
- **`career.py`:** `FA_CAP = 64` and `trim_market()` (called by `start_season` after the transfer round, signings and league fill-ins): the longest without a club leave first (`data['idle']` counts season starts; signing resets it), then the weakest. They go back to `data['waiting']`. `start_season` also returns `left`; `data['leavers']` keeps the last cut. History entries gain `renewed` ([player, club]) and `leavers`. No save-format change: older saves start counting at their next season start.
- **`season_news.py`, `career_ui.py`:** `renewed` and `left` in the news; two buttons on the news page switch the panels (renewals show by themselves when nobody retired). The hub says how many stay and how many left, the new-career page explains both rules, profiles mark renewals and players off the market. Also fixed: hub messages were drawn under the bottom buttons, and a long pre-season list ran out of its panel.
- **Tests:** `test_free_agents.py` (new): one renewal per computer club and it is the best, terms and records, a club short of money takes the next best or nobody, final season, who leaves first, four seasons without losing anyone, an older save, the screens. `test_career_tiers.py`, `test_career_money.py`: the close now also costs a renewal fee and keeps one player per club.
- **Measured** (stand-in results, 4 drafted seeds x 20 seasons; averages of seasons 11-15, before -> now): free agents in the pre-season 394 -> 197; once the season starts 265 -> 64; free agents at least as good as a typical starter 52 -> 30; clubs in debt 1.5 -> 1.2 of 32 (worst season 4, as before). Of 31 computer clubs about 30 renew each season, 98% of them their best. A club's two best players have been there 3.8 seasons in a row (2.0 with the cap alone). At least 109 still wait after season 20 (none before). Asking clubs to keep 150k or 300k gave slightly less debt but fewer clubs kept their best.
- **Checks:** full suite 520 tests OK (four parts at once, the longest 837 s). Replay hashes unchanged (powers off f795d106, on e4776438) and the engine mark is still caa321977da4, so pool records stay current. Character history, team_presets.json, tournament.json and both saved careers unchanged (checksums). Careers made on v1.6.0 (one league of 12, four leagues) and loaded into this version went through two season changes: the market went from 169 and 238 to 64. The two careers in `careers/` cannot show this: the game has refused them since the v1.4.0 roster change (64 of their characters are gone). Screens checked: news panels, hub before and after the season start, new-career page, profiles.

## 1.6.0 — 2026-12-18 (approved 2026-12-18)

**Career matches save their records again, every record knows its engine, and a simulation pool** (the user: "my 680 records only mean anything if it uses the current settings for the engine").

- **Bug fixed** (`career_stats.py`): a career club has no lineup `revision`, so saving a watched career match failed every time and was only printed to the console. `team_context` now accepts teams without one. Career matches watched since career mode arrived (v0.50) are not in the character history; their JSONL recordings still are in `telemetry_runs/` but were played on older engines.
- **Failures show in the game** (`telemetry.py`, `main.py`): a red line at the bottom left, "Match records are not being saved: ...", in matches and menus, until a save works. A failed save no longer stops saving for good: the next round tries again.
- **Engine mark** (`engine_mark.py`, new): a 12-character hash of the 18 files that decide a fight, without comments, docstrings, blank lines and line endings. Every record stores it as `engine`. Matches with moved sliders, rifles off, or without powers or personality get `+custom` and do not count as the current engine. The replay hashes cannot do this job: they missed the v1.1.0 power changes, because that replay uses none of those powers.
- **Simulation pool** (`simulation_pool.py`, new): `telemetry_runs/simulation_pool.sqlite3`, same fields as the history plus `engine` and `source`. Filled by career background matches (the workers return the records with the result and the game saves them; nothing extra goes into the saved career), tournament matches simulated without drawing (they used to go to the history) and the batch runner. `--no-telemetry` turns it off with the rest.
- **Batch runner** (`simulation_batch.py`, `run_simulation_batch.bat`, new): plays random fives from the whole roster for an hour (or `--minutes` / `--matches`), four at a time at low priority. The roster is dealt out before anyone plays again. It saves each match as it ends.
- **Statistics screens, team builder, reader** (`stats_screen.py`, `telemetry_trends.py`, `teams.py`, `team_builder.py`, `telemetry_reader.py`): current-engine records only, by default. Two new filters: **Matches** (All / Watched / Simulated) and **Engine** (Current / All). An empty table says how many records from other engines are hidden. The files are read once per visit and the text report is written only when opened. At most the newest 20,000 pool records are read. The reader has the same two choices (`--source`, `--all-engines`).
- The 680 older records (v0.10.0 to v0.27.0) are untouched.
- **Tests:** `test_simulation_pool.py` (new): a watched career match saves; a failed save is reported and retried; the mark changes with any fighting code or number but not with comments or line endings; every module the fighting code imports is covered; sources, filters and the empty message; workers return records without changing the match; the batch deals evenly and fills only the pool. `test_match_hud.py`: leaves pygame running for the tests after it (it broke `test_retirement.py` when the two ran back to back; old fault, hidden by the usual order).
- **Checks:** full suite 513 tests OK (four parts at once, the longest 758 s). Replay hashes unchanged (powers off f795d106, on e4776438): the fighting is the same as v1.1.0 to v1.5.1. Character history, team_presets.json, tournament.json and both saved careers unchanged (checksums). End to end in a temp folder: a 32-club career's 15 background matches put 150 records in a temp pool, with the same kills as the career results, and nothing extra in the saved career. On a copy of the history, career matches save 10 records per round in both modes and formats. A full pool of 20,000 records opens in about 1.4 s; the text report takes about 4 s more. The batch runner plays about 540 rounds an hour on this laptop (100 matches in 11.2 min, nothing else running; walled arenas are the slow ones). Screens checked: the filters, the empty message, the save warning.

## 1.5.1 — 2026-12-18 (approved 2026-12-18)

**League match revenue down 30%** (the user, after the v1.5.0 check-up showed money piling up).

- **`career.py`:** `MATCH_REVENUE = .7` multiplies `income_scale`, so the league share, tickets, win/draw bonus and charisma bonus all pay 70%. Prizes, cup money, fees, starting cash and the computer clubs' rules are unchanged. Income already paid in a saved career stays; its next matches pay the new rate.
- **Tests:** `test_career_money.py` checks the new rate.
- **Checks:** full suite 494 tests OK (1205 s). Replay hashes unchanged (powers off f795d106, on e4776438). Six 14-season runs with stand-in results, old rate against new: match income per club per season 1.45M -> 1.02M; median club cash after season 14, 7.0-7.5M -> 1.35M (drafted start, seeds 7 and 21) and 6.6M -> 1.39M (empty-squads start, seed 7). Cash now stays level instead of climbing. With the new rate 2 to 4 of the 32 clubs were in debt in the worst season (none before), and no computer club was left without players.

## 1.5.0 — 2026-12-18 (approved 2026-12-18)

**Season news page and longer backstories for the games-and-music characters** (the user's picks of 2026-12-18).

- **`season_news.py`** (new, no drawing): `news(career, season)` gathers a closed season from the history: every league's table with `move` up/down for the clubs that change league, prizes, the cup's places and best player, the other awards, the retired players (yours first, then longest careers) and the new free agents (strongest first), plus a line about your club (`your_line`: place, league, prize, going up/down, cup place). `seasons()` lists the closed seasons; `ordinal()` writes 1st/2nd/3rd.
- **`career.py`:** `close_season` now keeps `retired` and `newcomers` in each season's history entry. For older saves the page rebuilds the retired list from `retired` and knows the newcomers of the latest season only; earlier ones show as not recorded.
- **`career_ui.py`:** new page `news`: four (or one to three) league panels, then the cup, awards, retired and new free agents. Player names open profiles, and Back from a profile returns to the page. `end_ceremony` opens it for the season just closed (Skip and Escape too); **To the pre-season** / Back / Escape go to the hub. On the Hall of Fame, a **Season news** button opens the latest season, with `<` / `>` for the earlier ones; Back goes to the Hall of Fame. A one-league career of 9-16 clubs gets two columns, so every club shows.
- **Roster** (`lbs_references/gravity_extra_characters.csv`): the 72 characters `GAX560`-`GAX631` have longer backstories (each 2-3 sentences: how they joined the league, plus a quirk). Only the description column changed (checked: every other column of every row is identical). Each still fits the profile panel (8 lines of 58) and the market panel (5 lines of 96).
- **Tests:** `test_season_news.py` (new: four leagues with moves, prizes, cup, newcomers order and your line; retirements yours first; older saves without the new keys; one league; ordinals; the page after the ceremony, profile and back; from the Hall of Fame with the season arrows; a one-league page draws). `test_extra_roster.py`: a backstory test. `test_awards.py`, `test_career_money.py`: the ceremony now ends on the news page.
- **Checks:** full suite 494 tests OK (1860 s, slower because the check-up ran alongside). Replay hashes unchanged (powers off f795d106, on e4776438). tournament.json, character history and both saved careers unchanged (checksums); team_presets.json differs from before v1.4 only in the four v1.4 fixes. Screens checked from a temp folder: news after season 1 (four leagues, with retirements), one league of 16 in two columns, the Hall of Fame Season news button, a new character's profile.

## 1.4.0 — 2026-12-18 (approved 2026-12-18)

**Four leagues of 8, free agents arriving over time, lower prizes, and a roster swap** (the user's requests of 2026-12-18).

- **Leagues** (`career.py`): `TIER_NAMES` A-D, `TIER_COUNTS` 1-4; a career of 2-4 leagues has 8 clubs in each. The strongest clubs start in A (`k // TIER_SIZE`); an empty-squads start draws them at random. `close_season` moves the top `MOVERS` (2) of each lower league up and the bottom 2 of the league above down, for every pair; the history keeps `moves` (per pair) next to the flat `promoted` / `relegated` lists. New careers default to four leagues (32 clubs).
- **Clubs:** your saved teams, then `CLUB_KITS` (the 16 new clubs), then `RESERVE_KITS` (the v0.50 names, recoloured; used only when fewer than 16 saved teams can join, such as in tests).
- **Prizes:** `league_prize(place, clubs, tier)` = `prize()` x `TIER_PRIZE` (.8, .7, .6, .5); a single league pays the League A rate. The season-end line on the hub shows the league prize.
- **Cup** (`cup.py`): `bracket_size` 32 for more than 16 clubs (five rounds; 24 clubs get byes). The bracket page draws slimmer ties for a round of 32.
- **Free agents arrive** (`FA_START` 64, `FA_TRICKLE` 16): a new career puts 64 unused characters on the market (an empty-squads start: every squad's worth plus 64) and keeps the rest in `waiting`, which the market, scouting and the draft never see. `arrivals()` at the season's close moves 16 plus one per retirement from `waiting` to the free agents (seeded by career seed and season); `newcomers` records them and the pre-season line says "(16 new)".
- **Screens** (`career_ui.py`, `awards.py`, `spotlight.py`): 1-4 league buttons on the new-career page with a prize line; the pick page has four columns of compact cards for 24-32 clubs; League A-D buttons over the hub table; matchday list: your match, your league, then "+ N more matches"; pre-season: the moves into and out of your league; Hall of Fame seasons: four champions in a 2 x 2 grid; spotlight scope "all leagues".
- **Saved teams** (`team_presets.json`, written once at the user's request; a copy kept before): Athena stays with Meme Nigz (Bee Sanctuary's bench player Dario Stavrin moves up), Urist stays with Saint Orla (off Konforme's bench), Doug Funnie stays with SRV (off Armory Town's bench), Ingout stays with Armory Town (Moss Bucket's CHR0108 moves up as a Tank, keeping the Escort role). Lineup revisions of Bee Sanctuary and Moss Bucket went up by one. All 16 saved teams now join careers.
- **Team builder** (`team_builder.py`): players on another saved team are greyed out; clicking one says which team they are on, and saving a lineup with one is refused.
- **Roster** (`lbs_references/gravity_extra_characters.csv`): 64 made-up humans removed (ids kept free, never reused); 7 made-up humans kept because saved teams use them (Lev Salmann, Soren Wexwen, Oskar Gaross, Fabian Salik, Janek Dalsen, Dario Stavrin, Dara Maraka). 72 added as `GAX560`-`GAX631`: World of Warcraft 13, Stardew Valley 13, Super Mario 11, The Legend of Zelda 11, nu metal 12, 1980s-2000s music 12; characters already in the roster were skipped (Thrall, Jaina, Sylvanas, Arthas, Illidan, Abigail, Sebastian, Haley, Shane, Linus, Mario, Bowser, Link, Donkey Kong). Races are ones the roster already had. Strength mean 67.4, spread 10.5, 40.5 (Tingle) to 87.9 (Ganondorf); classes 8-11 each; star health at most +8. 690 characters in all (123 master + 567 extras).
- **Tests:** `test_career_tiers.py` new four-league test (32 clubs, order by strength, 4 x 4 fixtures a day, moves for all three pairs, prizes 80-50%, cup of 32, 16 newcomers) and an arrivals test (retirements add, the list runs dry, empty start market); `test_extra_roster.py` new v1.4.0 roster test and id checks that allow gaps; free-agent counts in `test_career.py`, `test_career_empty.py`, `test_extra_roster.py`; prize checks in `test_career_money.py`, `test_career_tiers.py`; four-league default in the screen tests; `club_cards()` and `tier_view_buttons()` are methods now.
- **Checks:** full suite 485 tests OK (939 s); the screen tests re-run OK after a last pre-season wording change. Replay hashes unchanged (powers off f795d106, on e4776438). tournament.json, character history and both saved careers unchanged (checksums); team_presets.json differs only in Konforme, Armory Town, Bee Sanctuary and Moss Bucket. Screens checked from a temp folder: new career, 32-club pick page, hub with League A-D, round-of-32 bracket, pre-season 2, team builder with taken players greyed.

## 1.3.1 — 2026-12-18 (approved 2026-12-18)

**100 characters from the Woopie Library books** (the user's request of 2026-12-18; the books in `zMapMaker_TestGroundFor_v0_10b_sprites/books` were only read). Appended to `lbs_references/gravity_extra_characters.csv` as `GAX460`-`GAX559` (559 extras; the master roster untouched).

- **Who:** 57 characters named in the books, and 43 book figures the stories leave unnamed, named here (marked "named here" in their descriptions). Mr. Putty Putty, Alice, Athena and Gerald are already in the master and were left out; a second Jojo became Jojo the Builder. Species follow the books (human, elf, dwarf, mossfolk, frox, buzzy, sea lion, shark, spirit, wraith, construct, monster, wooden, sketchling, sock ...).
- **Descriptions:** "From the Woopie Library, <book>: ..." plus an arena backstory from the character's story.
- **Quality (the user's brief: similar to the earlier extras, much wider spread):** strength mean 67.4 (earlier extras 67.4), spread 10.4 (earlier extras 5.5), from 42.3 (Minister Sock) to 89.9 (Eyrethin); both ends now pass the master's 49.7-86.6 on purpose. Attributes come from traits drawn from each story (huge, frail, kid, seer, clever, kind, cruel, coward ...) plus a push towards the character's class, then a level found per character to hit its strength. Star health is capped at +8, like the master's best (+7). Prices follow: Minister Sock 17,000 a season, Malgrath 518,000.
- **Classes:** every lean landed as the best class: Tank 15, Sniper 15, Slinger 14, Healer 13, Grenadier 12, Assault 12, Shock 10, Melee 9.
- **Tests:** `test_extra_roster.py`: 559 extras; the old range check now covers GAX001-GAX459 only; new `test_v131_book_characters_same_average_wider_spread` (100 rows, book descriptions, key names, same mean within 1, spread over 1.7x, both ends past 46 / 86, every class 8+, Grohl strong, Minister Sock weak, star health capped).
- **Three tests followed the new prices:** the empty-draft test helper now spends at most an even share of the club's money per pick (the strongest new characters cost far more); the growth test checks that the price value rises (the fee is rounded to 1,000 and may stay put for one point of intelligence); the priciest character is Malgrath now and Number Six among the earlier roster.
- **Checks:** full suite 482 tests: 478 OK and those 4 (roster-dependent) failed; fixed as above, the four files re-run OK. Replay hashes unchanged (random sides and sweeps draw from the master only). team_presets.json, tournament.json, character history and both saved careers unchanged (checksums).

## 1.3.0 — 2026-12-17 (approved 2026-12-18)

Colours and kits before a bigger league (the user's request of 2026-12-17: four tiers of 8 later, so 32 clubs need more colours and themes). The user picked the 32 club names, approved the 24-colour swatch sheet ("Use all 24") and the kit sheet ("Build v1.3.0").

- **Palette 10 → 24** (`theme.py`): the ten neon colours keep their names and values (saved teams store names); added Orange, Mint, Peach, Bubblegum, Violet, Pearl, Navy, Forest, Maroon, Plum, Bronze, Olive, Steel, Sand. Trims follow (27). Some neighbours are cousins (Violet / Magenta, Pearl / Ice, Peach / Sand); the away colour covers clashes.
- **Helmet patterns 6 → 12** (`fighter_art.py`, `theme.PATTERNS`): cross, ring, quarters (and the other shoulder), twin, cap, spot.
- **Away colour** (`theme.default_away`, `away_of`, `match_colors`; `teams.TeamStore.save(away=)`): a saved team may store `away` (a palette colour clear of its own; '' clears it, a colour change that makes it clash drops it). When the right side's colour clashes, it wears its away colour; only if that clashes too, the old Coral/Cyan fallback. Automatic away: the trim when it is a colour clear of the team colour, else the farthest colour. Trims that would vanish on the away colour fall back to Dark, as before.
- **Kit picker** (`team_builder.py`): taller popup with 24 colour swatches, a row of away swatches (struck through when too close; click the chosen one again for automatic), 27 trims, 12 pattern chips, and an away preview under the home preview.
- **Career clubs** (`career.py`): `CLUB_KITS` is now the user's sixteen names with approved kits (Big Bay FC ... Kent Kno Hau), replacing the v0.50 clubs; `CAREER_NAMES` shows six saved teams under the user's new names in new careers (team_presets.json is never written). Clubs and match presets carry `away`. Saved careers are unchanged.
- **Small fits:** the match HUD's tactics tag prints long colour names smaller (BUBBLEGUM); 21-character club names (Black Glass Athletics) show in full on four career pages.
- **Tests:** palette keeps the first ten and every colour has a clear automatic away; away colour saved / kept / cleared / refused / dropped; away kit keeps trim and pattern; clash results updated for away colours (`test_tournament`, `test_team_kits`); new career club names, renames and away travel (`test_career`).
- **Checks:** full suite 481 tests OK; replay hashes unchanged (powers off f795d106..., on e4776438...: colours never touch the simulation); screens of the kit picker and a 16-club career from copies of the saved teams; team_presets.json, tournament.json, character history and both saved careers unchanged (checksums).

## 1.2.0 — 2026-12-17 (approved 2026-12-17)

Balancing, part 2 (the user's request of 2026-12-16, approved 2026-12-17): **bigger career squads, more injuries, and a stats spotlight** under the league table.

- **Squads of 8-10** (were 6-8; `career.py`): SQUAD_MIN/MAX 8/10, BENCH 5 (a drafted career deals 5 + 5), EMPTY_TARGET 9, KEEP_AFTER_LISTING 9, DEPTH_SQUAD 9. `bench_size` now steps down one at a time to fit the roster (the master roster alone still gives 16 clubs a bench of 2). Empty-start money is unchanged (1,100,000): with the full roster every computer club still drafts 9 and keeps its 150k reserve.
- **Round break** (`round_break.py`): up to five substitute rows (the box is 620 high); a tournament bench of three still shows three rows. Tournament presets keep a bench of three (`teams.BENCH_SIZE` unchanged).
- **Injuries:** up to INJURY_CAP = 2 injured per club at once (was 1), INJURIES_PER_SEASON 5.0 (was 3.4). A club with two injured cannot take on another injured player; the new-career button reads "On: up to 2 injured at a time".
- **Spotlight** (new `spotlight.py`, drawn by `career_ui.draw_spotlight`): under a table of up to 8 clubs, one theme per matchday in a repeating cycle: Top rookies (points a minute and their place among everyone; both leagues; from season 2), Hardest hitters (damage a minute, vs own class), Top healers (healing, saves), Deadliest (K:D, ties by kills minus deaths), Shield wall (damage blocked), Last ones standing (share of rounds survived). Rates need half the matches of the busiest player. The pre-season and a season's first matchday show last season's final numbers. Your players are highlighted; a row opens the profile.
- **Screens:** the squad page holds 10 rows (56 apart), the camp list 10, the close-season box 10 renew rows. A contract's "ends this season" / "final season" tag now goes on a second line; it used to run into the strength column (an older overlap, seen in this step's screenshots).
- **Career simulation** (16 clubs, two leagues, 3 seasons x 3 seeds, in memory): drafted start 4.5 injuries a club a season (0-8), out 2.2 matchdays; club-matchdays with 0 / 1 / 2 injured 42 / 42 / 16%; every injured starter covered from the bench; computer squads 9-10; nobody in debt (lowest cash 1.03M); at least 427 free agents left. Empty start: 4.5 a season, 45 / 41 / 15%, squads 9-10, nobody in debt. (Before: 2.4 a season, 60 / 40 / 0%.)
- **Tests:** new `test_spotlight.py` (5 tests) and a five-substitute round break test in `test_rounds.py`. Updated for the new sizes: `test_career.py`, `test_career_injuries.py` (up to two at once; about four a season, two out on 5-30% of club-matchdays), `test_career_empty.py` (now on the full roster: 16 clubs x 9 is more than the master's 123), `test_career_transfers.py`, `test_career_money.py`, `test_extra_roster.py`. 477 tests OK.
- Replay hashes unchanged (powers off `f795d106…`, on `e4776438…`). `tournament.json`, the character history and the saved careers checked unchanged. `team_presets.json` was written at 21:58 during the check (not by these scripts or tests, which only use temporary folders); its 16 teams are intact.

## 1.1.0 — 2026-12-17 (approved 2026-12-17)

Balancing, part 1: **boosts for the four class powers that rarely made a difference** (`powers.py`, `melee.py`). A test where only one side has a class's power (768 matches on v1.0.0) put the Healer, Tank, Sniper and Grenadier powers at 50-52%, which is no effect at all.

- **Healer, Bubble:** lasts 4 s (was 2).
- **Tank, Shield charge:** charges at enemies up to 475 away (was the Melee lunge range, so most charges were wasted in flight); the strike does 40 at the reference speed (was 30) and loosens grip for 1 s (was 0.6); while charging, the shield also rams any enemy within 40 in front and pushes them off their rock, so near misses still land.
- **Sniper, Proximity mine:** goes off for an enemy within 90 (was 60).
- **Grenadier, Concussion grenade:** radius 160 (was 110). A Melee caught in it is dazed for 5 s and cannot lunge; other classes are dazed as before.
- **Power test on 1.1.0** (only one side has the power; 768 matches, 96 per class, about +-10 points of noise; v1.0.0 in brackets): Assault 70% (71), Melee 58% (53), Slinger 57% (62), Grenadier 55% (50), Tank 54% (52), Healer 53% (50), Sniper 52% (50.5), Shock 51% (54). Effects per use: Tank 0.41 (0.33), Grenadier 0.72 (0.58), Sniper 0.32 (0.30); the bubble now blocks 36 damage (27).
- **Quick sweep** (seeds 2000-2003, 720 matches, about +-8 points; v0.70.2 in brackets): two_healers 64% (61), mixed 55% (53), standard 55% (48), one_sniper 49% (57), two_tanks 48% (49), one_grenadier 48% (43), one_melee 48% (54), one_shock 48% (48), one_slinger 46% (50), two_grenadiers 41% (36). Spread 41-64%. Melee kills per fighter 0.49-0.59 (0.76), survival 26-29% (33-34%): the concussion now holds the Melee back, as asked. Grenadier kills 0.68-0.70 (0.60-0.62).
- **Tests:** four new power tests (wide concussion stops a Melee lunging, mine reach, shield ram on a near miss, charge reach). `test_roles.py`: the Escort/Flank check now averages 16 seeds (0-7 and 10-17) instead of 8; on seeds 0-7 alone the Escort margin fell to +3.1 against the +5 needed, while over 24 seeds it is +10.9 (Flank lane +12.7), so the old window was too small. Full run: 471 tests, the one Escort failure fixed and rerun alone (OK).
- Replay hashes unchanged (powers off `f795d106…`, powers on `e4776438…`; that replay uses none of the changed powers). Data files (`team_presets.json`, `tournament.json`, the character history, saved careers) checked unchanged.

## 1.0.0 — 2026-12-15 (approved 2026-12-15)

**Version 1.0.** The road to v1.0 is complete: awards and Hall of Fame (0.67), the I Am'nt Cup (0.68), retirement and scouting (0.69), class powers (0.70), and the balance sweep (0.70.2). Nothing in play changes from 0.70.2; this is the release mark.

- **Matches:** zero-g 5v5 on ten arenas of destructible rock; eight classes (Assault, Healer, Tank, Sniper, Grenadier, Melee, Shock, Slinger), each with a class power on a 30 s charge; Elimination and Core modes; three rounds with survivor points; a bench of three.
- **Teams:** the team builder with roles (Hold, Advance, Support, Flank, Escort), mentality, team calls and personalities; Mixed by fit; your own fighter (W for its power).
- **Tournament** mode and the **career**: the Morfigo Floater League in two tiers, money and contracts, camps and scouts, transfers, growth, injuries, relationships, awards and the Hall of Fame, the I Am'nt Cup, retirement and renewal, market search and scouting reports.
- **Screens and feel:** match reports, stats and league stats pages, impacts and animation (Effects Full/Light/Off), sound (O mutes), laptop window fit and F11.
- **Tools:** class, management, role and trait sweeps; telemetry and its reader.

- **Validation:** 467 tests OK; replay hashes unchanged from 0.70.2 (powers off `f795d106…`, which is still v0.69's; powers on `e4776438…`); a smoke run of the game in a sandbox copy rendered match frames.
- **Folder clean-up (2026-12-15, no code change):** the old screenshot folders (`ui_screens_v0_21` to `ui_screens_v0_42`), the sweep reports of 4-8 December, the preview pictures and the pre-v0.50 team preset backup moved to `_archive_pre_v1/`. Screenshot and report paths in the entries below are now inside that folder. New sweep reports still go to `sweep_results/`.

## 0.70.2 — 2026-12-15 (approved 2026-12-15)

Road to v1.0, step 6: **balance sweep** with the class powers, and one small Grenadier boost the user chose from it.

- **Full class sweep** (v0.70.1, seeds 2000-2011, 2160 matches, against the v0.69 sweep with no powers on the same seeds; about +-4 points of noise): two_healers 65% (65% with no powers), one_shock 54% (55), mixed 54% (57), one_sniper 53% (50), one_melee 53% (49), standard 50% (48), one_slinger 49% (48), two_tanks 47% (47), one_grenadier 43% (45), two_grenadiers 31% (37). The powers barely moved the field; only the two-Grenadier team fell.
- **Management sweep** (v0.70.1, 2064 matches against the standard team), by build over all styles and both modes: two_healers 63%, two_melees 58%, one_slinger 54%, two_snipers / one_melee / two_tanks 53%, one_shock 52%, standard 51%, one_sniper 50%, two_shocks 49%, two_slingers 47%, two_grenadiers 35%, one_grenadier 35%, all_assault 34%. By style: aggressive 54%, balanced 51%, defensive 42%.
- **Grenadier, Concussion grenade:** now also a light blast, 20 damage to each enemy it dazes (a normal grenade does up to 54); a raised Tank shield takes the damage. Still no friendly fire and no push.
- **Fix:** `management_sweep.py` never recorded power use, so its Powers and Effects columns read 0; it does now (reporting only).
- **Quick sweep after the change** (seeds 2000-2003, 720 matches): two_healers 61%, one_sniper 57%, one_melee 54%, mixed 53%, one_slinger 50%, two_tanks 49%, standard 48%, one_shock 48%, one_grenadier 43%, two_grenadiers 36% (28% in v0.70.1 on the same seeds). Grenadier damage per fighter back to 275 (273 with no powers, 263 in v0.70.1). Spread 36-61%.
- **Tests:** the concussion test now checks the light blast. 467 tests OK. Replay hash with powers off unchanged (`f795d106…`); with powers still `e4776438…` (that replay has no concussion grenade).

## 0.70.1 — 2026-12-14 (approved 2026-12-14)

Two small power boosts the user asked for when approving v0.70.0 (`powers.py`).

- **Melee, Blood blade:** lasts 7 s (was 6).
- **Assault, Thruster:** the burst also reloads the rifle, so the Assault lands with a full magazine (the bubble stays 2.5 s; longer bubbles had not helped).
- **Quick sweep** (seeds 2000-2003, 720 matches, against the v0.69 sweep on the same seeds; about +-8 points of noise):

  | Entrant | No powers | 0.70.0 | 0.70.1 |
  |---|---|---|---|
  | two_healers | 67% | 66% | 61% |
  | one_sniper | 49% | 51% | 57% |
  | mixed | 59% | 60% | 56% |
  | one_melee | 57% | 49% | 54% |
  | two_tanks | 43% | 51% | 52% |
  | one_slinger | 45% | 51% | 51% |
  | standard | 50% | 39% | 49% |
  | one_shock | 50% | 57% | 49% |
  | one_grenadier | 45% | 41% | 43% |
  | two_grenadiers | 35% | 35% | 28% |

  Standard is back to 49% (+10) and Melee to 54% (+5). Spread 28-61% (0.70.0: 35-66%). Two Grenadiers at 28% matches what an earlier v0.70.0 round also gave (28%), within noise.
- **Tests:** the thruster test also checks the reload. 467 tests OK. Replay hash with powers off unchanged (`f795d106…`); with powers `e4776438…`.

## 0.70.0 — 2026-12-14 (approved 2026-12-14 with the 0.70.1 boosts)

Road to v1.0, step 5: **class powers**, one extra power per class, designed by the user (`powers.py`, new).

- **Charge, not a cooldown:** each fighter's charge starts empty every round and fills in 30 s; every 25 damage dealt (healing done, for a Healer) takes another second off. Using the power empties it. Rounds last about 78 s, so a fighter that lives gets it about twice, three times in a long round; measured 1.0-2.0 uses per fighter per round, deaths included.
- **The AI** holds a full charge until the moment its power is for. **The player's fighter** uses it with **W**.
- **Powers** (final numbers after tuning):
  - Slinger, **Knockout slug:** 35 damage, thrown at 350 (slams likely); a Tank's shield knocked down and locked 3 s, a Healer's beam cut 3 s and 60 medkit HP spilled, no grip for 1.2 s; braced Tanks thrown too. A raised shield takes the slug and is knocked down.
  - Melee, **Blood blade:** used as a lunge starts once hurt; for 6 s every landed strike heals the Melee by its damage.
  - Healer, **Bubble:** under fire below 60% health, 2 s invulnerable (no damage, jolts, slug effects, pushes or daze); it keeps healing.
  - Assault, **Thruster:** in flight, hit within the last second or lunged at, a burst toward the safest surface in sight plus a 2.5 s bubble.
  - Tank, **Shield charge:** an enemy within 380, a launch at 1.4x with the shield up; the first enemy hit takes 30 x closing speed (as a Melee strike) and loses its grip 0.6 s.
  - Sniper, **Proximity mine:** laid on its rock (one at a time; a move of 200+ lifts and re-lays it); an enemy within 60 sets it off: 30 damage, a push, and 3 s with no arcs for a Shock and no beam for a Healer.
  - Grenadier, **Concussion grenade:** no damage, no friendly fire; enemies within 110 dazed 2.5 s (aim error +10 degrees, turning halved).
  - Shock, **Drain arc:** the next arc that hits within 3 s does 28 damage and heals the Shock by what it took.
- **Screen:** a charge ring round every fighter (pulsing when full), a burst when a power fires, bubbles, the blood blade's glow, a charge's streaks, daze dots, mines with their reach, labels BUBBLE / DAZED / SHORTED, a POWER bar in the inspector (time left, uses). A short chime when a power fires; a mine sounds like a small blast.
- **Sweeps:** `class_sweep.py --no-powers` plays without powers; the class table has Powers and Effects columns. `World(powers=False)` plays exactly as v0.69 (replay hash `f795d106…` unchanged).
- **Balance testing** (quick class sweeps, seeds 2000-2003, 720 matches each, compared with the v0.69 full sweep on the same seeds; about +-8 points of noise, runs differ by about +-3 with nothing changed):

  | Entrant | No powers | First | Second | Third | Final |
  |---|---|---|---|---|---|
  | two_healers | 67% | 65% | 66% | 66% | 66% |
  | mixed | 59% | 61% | 61% | 63% | 60% |
  | one_shock | 50% | 58% | 55% | 58% | 57% |
  | two_tanks | 43% | 50% | 52% | 52% | 51% |
  | one_slinger | 45% | 50% | 51% | 51% | 51% |
  | one_sniper | 49% | 49% | 53% | 51% | 51% |
  | one_melee | 57% | 47% | 48% | 51% | 49% |
  | standard | 50% | 43% | 40% | 41% | 39% |
  | one_grenadier | 45% | 44% | 43% | 41% | 41% |
  | two_grenadiers | 35% | 33% | 30% | 28% | 35% |

  - First: drain 35, blood blade 5 s from 85% health, thruster bubble 1.5 s, daze 2 s in 100.
  - Second: drain 28; blood blade 6 s from 95%; thruster bubble 2 s.
  - Third: blood blade from any hurt; thruster bubble 2.5 s and used up to 1 s after a hit; daze 2.5 s in 110.
  - Final: the thruster no longer fires at incoming grenades (Grenadier damage fell in every run). Spread 35-66% (no powers 35-67%); the three-Assault standard team is the one clear loser (-11): the Thruster is the weakest power.
- **Tests:** `test_powers.py` (new, 17). `test_stalls.py`: the seed-170 stalemate is replayed without powers (with them it never goes quiet long enough to need hunting) and must not stall with them either.
- **Validation:** 467 tests, 466 OK; the one failure was the stall test above (fixed, rerun OK). Replay hash with powers off unchanged (`f795d106…`); with powers (the default) `5748084a…`.

## 0.69.0 — 2026-12-13 (approved 2026-12-13)

Road to v1.0, steps 3 and 4: retirement, contract renewal, market search, scouting report.

- Retirement (`retirement.py`, new; Career inherits `LifeMixin`):
  - Every player starts at 0 seasons. A season counts when they play at least one match in it (league or cup); age plays no part.
  - Career length is 9-12 seasons from the average of lifespan, resilience, recovery and stamina: 46 or less gives 9, 73 or more gives 12, linear between. Most of the 582 characters get 10 or 11.
  - At Close season, players who have reached their length retire: they leave their club (no payout) and never come back.
  - Profiles show "Season N of M", "Final season (M of M)" or "Retired after season S". The squad page and the market tag players in their final season. The pre-season panel lists who retired.
- Retired legends: award winners who retire appear on a new "Retired legends" tab of the Hall of Fame, with their awards, career length, kills and damage (`awards.legends`).
- Contract renewal (your club, during the season):
  - A contract that ends this season can be renewed for 1 more season at the higher rate (the current fee or the 1-season market fee, whichever is larger).
  - The renewal fee is paid now: 25% of the new fee, at least 10k.
  - Close season first opens a box listing every contract that ends, each with a Renew button and its cost (or "retires"). The profile has a Renew button too.
  - The squad page highlights contracts that end this season. Players in their final season cannot be renewed.
- Market search and filters (free agents): a search box over names and descriptions ("Football", "One Piece", "Woopie"...), a class filter (best fit) and a race filter (human / elf / dwarf / mossfolk / other, from the roster's species column).
- Scouting report (`scouting.py`, new): a "Scout report" button on the hub's Your match panel opens a report on your next opponent (league or cup):
  - your club on the left, theirs on the right;
  - league place, record, last 5 results (W/D/L with scores);
  - most dangerous player, class makeup and the starting five (injured / final season tags);
  - in the middle, head-to-head and comparison bars for this season's league matches: kills a match, damage and healing a minute, K:D, hit %, blocks a match.
  - From v0.69, each season's results are kept at Close season (`data['results']`), so form and head-to-head carry across seasons.
- Older saves load unchanged: no retirements, renewals or results yet, so everyone counts from their stats.
- Tests: `test_retirement.py` (new, 11 tests).
- Validation: 450 tests; the full run had 447 OK and 3 older screen tests that now click "Close season" in the new ending-contracts box (fixed, 32 rerun OK). Replay hash unchanged (`f795d106…`). Sandbox walk: a veteran in their final season retired at the close and showed in Retired legends; a renewal kept a player off the market.

## 0.68.0 — 2026-12-13 (approved 2026-12-13)

Road to v1.0, step 2 of 5: **the I Am'nt Cup** (the user's name), a knockout cup alongside the league (`cup.py`, new; `Career` now inherits `CupMixin`).

- **The draw:** every club of the career, both leagues together, drawn at random into a bracket of 8 (8 clubs) or 16 (10-16 clubs); short of 16, some clubs get a bye (never two in one tie). Drawn when the season's fixtures are made, so the bracket is visible from matchday 1.
- **Cup days:** each cup round has a matchday of its own between league matchdays, spread over the season, the last before the final league matchday (league fixtures move past the cup days; e.g. 8 clubs double: 14 league + 3 cup matchdays). Clubs out of the cup have no match on a cup day. A cup round's ties are made when its day starts.
- **Ties:** one match in the career's format and mode. A draw goes to one sudden-death round (a single round, added to the same day, same arena; watched or played in the background as any match); drawn again, the side with more damage in it goes through.
- **Places 1-4** (the user): the last cup day holds the final and the match for third place.
- **Money:** each cup match pays 7,500 tickets to both and 8,000 to the winner (no league share); every tie won pays 20,000 (not byes or the third-place match); places pay 250,000 / 150,000 / 100,000 / 60,000 when the final and the third-place match are both played.
- **Stats:** cup player lines are kept apart (`cup_stats`); league tables, league stats and growth do not count cup matches (chemistry and injuries do).
- **Screens:** hub button "I Am'nt Cup" opens the bracket (rounds in columns, scores per side, "sd" for sudden death, your club highlighted, places 1-4 when done, the prizes) and "Cup stats" (players and leaders, cup matches only). On a cup day the hub's matchday panel is titled with the round, cup fixtures are tagged Cup / SD / 3rd, and a club out of the cup sees where it went out. The match header names the cup round.
- **Awards:** the ceremony has an "I Am'nt Cup winners" card (with places 2-4) after the league champions, and a **Cup MVP** award (best points a minute in the cup, half the most cup matches needed). Hall of Fame: a "Cup:" line under each season's champions and a "Most cups" record.
- Older saves: a season already under way plays without a cup; the next season has one.
- **Tests:** `test_cup.py` (10: the draw and byes, cup days, tables ignore the cup, places and prize money, sudden death and the damage tiebreak, your fixture is the sudden-death round, ten clubs and both leagues, cup stats + Cup MVP + ceremony + records, a season without a cup, the cup page / hub / save). `test_awards.py`: the ceremony has one more card.

Validation: 439 tests OK (seven older career tests now count league days only: `league_days`, the new helper; familiarity counts cup ties too); replay hash unchanged (`f795d106…`). A real sudden-death round played in the background worker as one round (sandbox).

## 0.67.0 — 2026-12-13 (approved 2026-12-13)

Road to v1.0, step 1 of 5 (agreed with the user: 1 awards + Hall of Fame, 2 the I Am'nt Cup, 3 retirement after 9-12 seasons, 4 scouting report, 5 one new ability per class, then v1.0).

- **Season awards** (`awards.py`, new): when a season closes, Player of the Season (best points a minute), Top Killer, Best Healer (healing), Best Shield (damage blocked) and Best Newcomer (best points a minute among players in their first season of this career). Rates need half the most matches anyone played (as the Leaders board). Ties: more matches, then the lower id. Nobody wins an award with 0 (e.g. no healing). Honours only: no attribute, price or balance change. Kept in career data `awards[season]` (names kept with them).
- **Ceremony**: after "close the season", one card per award (the league champions first; with two leagues A and B), a trophy, the winner, club, class, matches and the number. Next / Skip; Escape skips. An unseen ceremony (`data['ceremony']`) shows when the career is next opened.
- **Hall of Fame** (hub button, next to Stats): every season newest first (champions and the five winners; a name opens the profile; wheel scrolls) and all-time records (most kills, damage, healing, blocked, heal saves, matches, rounds won, awards, league titles; ties say "+N shared").
- **Rounds won** (the user's idea): every match line now counts the rounds the player's side won (`rwon`) of the rounds with a known result (`rcount`). New stats column **RndW%** (players and your squad; the table now has 16 columns). Older saves: the counts start from v0.67 matches (the column shows -- with none).
- Profile: the Statistics panel title lists the player's awards (e.g. "Top Killer (S2)").
- **Tests:** `test_awards.py` (7: rounds won in player_stats, the column and older lines, winner floor/ties/zero, a season closing with awards + ceremony + records + newcomer rule + save/load, two leagues two champions, ceremony then Hall of Fame then profile, an unseen ceremony shows on opening).

Validation: 429 tests; one market-screen test now skips the new ceremony after closing a season, then OK; replay hash unchanged (`f795d106…`).

## 0.66.2 — 2026-12-13 (approved 2026-12-13)

- **45 Woopie-world characters** (the user): 15 dwarves (Kar Dak), 15 elves (Elven) and 15 mossfolk (Mossbukt), GAX415-GAX459, now 459 extras. Names follow the MapMaker economy sim's race name pools (`zpyMMEconomySim_v0_26/data/character_names.json`, only read): dwarves Norse-sounding with forge and stone surnames (Garnok Ironbrow, Hilda Stonehelm), elves flowing "ae" names with nature surnames (Thaelen Dawnveil, Elowen Moonwhisper), mossfolk -som/-pin/-lgos and -sogl/-nip/-mos first names with bog surnames (Tupsom Reedbed, Pimsogl Toadcap). Each has a Woopie-world description and backstory. Strength 67.7 (the master 69.2); every class is someone's best (Slinger 8, Sniper 7, Melee 6, Healer 6, Tank 5, Grenadier 5, Assault 4, Shock 4). Dwarves lean Tank/Grenadier/Melee, elves Sniper/Healer/Shock/Slinger, mossfolk Healer/Slinger/Shock/Sniper.
- **Tests:** `test_extra_roster.py` (459 extras; 15 of each race, Woopie descriptions with backstories, all 8 classes covered).

Validation: 422 tests OK; the transfer-offers test no longer depends on one seed or one contract-length draw (it broke twice as the roster grew).

## 0.66.1 — 2026-12-13 (approved 2026-12-13)

- **264 more extra characters** (the user's list) in `lbs_references/gravity_extra_characters.csv`, GAX151-GAX414 (now 414 extras; the master roster untouched): One Piece 5, Chainsaw Man 5, Attack on Titan 10, Firefly 5, Star Wars 5, Lord of the Rings 10, The Witcher 5, The Simpsons 10, South Park 10, Dota 2 10, World of Warcraft 5, Stardew Valley 5, footballers of the last 20 years 20, basketball players 10, Silicon Valley founders 5, Family Guy 5, Rick and Morty 15, favourite films 15 (Pulp Fiction, The Big Lebowski, Charlie Kaufman films, Cheech and Chong), Charlie Kaufman, Gordon Ramsay, Jamie Oliver, Guy Fieri, Street Fighter 5, Mortal Kombat 5, Formula 1 5, Terraria 5, Don't Starve 5, Brandon Sanderson 10, physicists 10, chemists 10, mathematicians 10, philosophers 15, the Bible 10, other religions and myths 15. Names already in the master (Luffy, Homer, Peter and Stewie Griffin, Marie Curie, Nikola Tesla, Elon Musk) were not repeated. Founders and prophets of living religions are left out; the religious and mythic figures are epic heroes and mythological figures, written respectfully.
- Every new character has a description that names its series (e.g. "From One Piece: ...") and a short arena backstory; the 150 earlier extras already had backstories.
- **Attributes follow the character** (traits such as brawler, tank, marksman, brain, healer, trickster, athlete, driver; modifiers weak, frail, fat, kid, lazy, dumb; a few hand set: tech founders strength under 40 and intelligence 80+, Guy Fieri slow with charisma 85+, Gordon Ramsay aggression 80+, Jamie Oliver a gentle scatterbrain). **Strength** averages 67.8 against the master's 69.2 (slightly below, as asked); nobody is weaker than the master's weakest or stronger than its strongest. **Classes are spread**: best class Grenadier 44, Melee 37, Healer 37, Sniper 36, Assault 32, Tank 27, Slinger 27, Shock 24.
- **Tests:** `test_extra_roster.py` (414 extras; every extra has a backstory; series named; the tech founders, Fieri, Ramsay and Oliver traits; every class has 20-50 of the new characters).

Validation: 421 tests; one transfer test needed a new seed (seed 6 drew no bids with the bigger roster; seed 1 does), test_career_transfers then OK; replay hash unchanged (`f795d106…`).

## 0.66.0 — 2026-12-13 (approved 2026-12-13)

- **Career Stats page** (the user: a Football Manager style screen). Hub > Stats. Tabs: Your squad, Players (everyone in the league; filter by club and class), Clubs (one row per club: P W D L, kills, deaths, K:D, damage, damage per match, taken, healing, healing per match, blocking, heal saves, hit %), Leaders (top 5 in kills, damage, damage a minute, K:D, healing, shield blocking, heal saves, survival %; rates need half the most matches anyone played). Player columns: M, Win%, K, D, K:D, Dmg, Dmg/m, Tkn/m, Heal/m, Blk/m, Hit%, Surv%, Saves, Min, Pts/m (the form score: damage + healing + blocking + 50 a kill + 100 a heal save, per minute). Click a column to sort (again to flip), the wheel or Previous/Next pages, click a player for the profile. Season arrows at the top right: any season, or All seasons. Your players and club are highlighted.
- **Club totals per season** are now kept as the matches are recorded (`data['club_stats']`), so a player who changes clubs still counts for the club he played for. Seasons before 0.66 fall back to adding up players by the club they last played for.
- **Tournament Stats page**: a Stats button on the tournament screen (Players, Teams, Leaders, same columns). Results now keep each player's line (`result['stats']`); matches played before 0.66 have team totals only (the page says how many).
- **Delete a saved career**: a Delete button on each saved career, with a confirm box. The file moves into `careers/deleted` (move it back to undo); only `career_*.json` files are moved.
- Code: `league_stats.py` (columns, sorting, leaders, totals), `league_stats_ui.py` (the shared view), `Career.stat_seasons/season_lines/club_records/club_totals/add_club_stats`, `career.delete_save`, `Tournament.player_totals/team_totals/missing_stats`.
- **Tests:** `test_league_stats.py` (sorting, leaders floor, club totals kept vs. fallback, records and all seasons, view tabs/filters/clicks, tournament lines and totals, delete moves only career saves, the saves page asks first).

Validation: 420 tests OK (after a fix: new careers start with an empty club_stats so a save loads back unchanged); replay hash unchanged (`f795d106…`).

## 0.65.3 — 2026-12-13 (approved 2026-12-13)

- **Empty-squads start uses the same clubs** (the user): the same clubs as a drafted start (your saved teams first, with their names, colours, trims and helmet patterns, then the league's own clubs), just without players. Their players are free agents like everyone else; a saved team's roles and partners are not carried over (no players yet). The saved team files are only read, never changed. League A/B is still drawn at random in an empty start.
- **Tests:** `test_career_empty.py` (same club ids, names and kits as a drafted start of the same seed, all empty, everyone a free agent).

Validation: 412 tests OK; replay hash unchanged (`f795d106…`).

## 0.65.2 — 2026-12-12 (approved 2026-12-13)

- **You take part in the empty-squads draft** (the user). Picking your club opens the draft: every club, yours included, takes one free agent a round, in a new random order every round. Computer clubs pick at once; the draft stops on your turn. On the Draft page (the market's free agents) pick a player and a contract length and press Draft, or Pass (skip this round) or Done (take no more). Computer clubs stop at 7; you may take up to 8, while the money lasts. The draft ends after a round in which nobody signs; then computer clubs set their lineups (five strongest, one Healer, one Tank), the market opens, and you start the season from the hub. Outside your turn you cannot sign; the season cannot start during the draft. Prices are the usual season fees, paid at signing. The right panel shows how it works and the latest 20 picks; the hub shows your place in the round. Saved mid-draft, a career reopens on your turn.
- `Career.begin_draft`, `draft_turn`, `draft_pick`, `draft_pass`, `draft_advance`, `can_draft`; the save keeps `draft` (round, order, position, picks, every round's order). This replaces 0.65.1's automatic draft and its `draft_rounds`; a league whose draft never began (made with 0.65.0/0.65.1) still drafts its computer clubs when the season starts.
- **Seen in a sandbox click-through:** the roster has only 14 natural Healers (22 Tanks) for 16 clubs, and computer clubs take a Healer, then a Tank, first, so cheap Healers are gone after round 1. Take your Healer early, or set the Healer class on a player who fits it (33 players have a Healer fit of 70+); the squad page warns while you have none.
- **Tests:** `test_career_empty.py` (draft opens on picking your club and waits on your turn; one pick a turn, others pick between; random new order each round with you in it; Pass and Done; market open after the draft; balanced computer squads within money; a league whose draft never began).

Validation: 412 tests OK; replay hash unchanged (`f795d106…`).

## 0.65.1 — 2026-12-12 (approved 2026-12-13)

- **Empty-squads draft order** (the user): the computer clubs' picking order is drawn at random again for every round (it was one random order, reversed each round). Each round's order is kept in the save (`draft_rounds`). You still sign first, before the draft.
- **Tests:** `test_career_empty.py` checks that every round has all the computer clubs in its own order and that the first pick differs between leagues.

Validation: 409 tests OK; replay hash unchanged (career only).

## 0.65.0 — 2026-12-12 (approved 2026-12-13)

Three requests from the user: a close button on in-match popups, an empty-squads career, and how computer teams use roles and stances.

- **Stats panel (S) close:** a "Close (Esc)" button at its top right, and Esc now closes the panel first (it used to jump to the main menu). The match report (V) and the end-of-match summary already had close buttons.
- **Career roles:** clubs the league made had no roles, so they played every fighter Free with the team call Off (the pre-v0.28 AI), and saved-team clubs lost their roles at the first lineup change. Now every club plays the builder's Auto roles for the classes it fields (after injury cover), and the team call is Auto with them. Your squad page has a role button per starter (click to cycle) and "Auto roles (from the classes)" to go back; a lineup change (signing, release, transfer) returns a club to Auto roles. `Career.roles_of`, `Career.set_role`.
- **Empty-squads start** (new-career option "Squads: Empty: build from scratch"; `start='empty'`): new clubs only (saved teams do not join), every character a free agent, every club EMPTY_CASH = 1,100,000 and no league cover for season 1 fees (tighter than the 1.5M first proposed, as the user asked). Prices are the usual season fees from the 8 price attributes, with the usual 1-4 season discounts, paid at signing. Leagues A and B are drawn at random. The league opens in pre-season 1: you sign first (6-8 players; the season will not start below 6 while you can afford one), then computer clubs draft in a random snake order toward EMPTY_TARGET = 7, a Healer and a Tank first (players whose best class it is), then the strongest player whose fee fits their money per open place (CPU_RESERVE kept); their five strongest start with one Healer, one Tank and best attack classes (`cpu_draft`, `arrange_cpu_squad`). The squad page and the pre-season panel warn when your squad has no Tank or no Healer.
- **Sandbox walk-through** (seed 11): computer clubs drafted 7 each, all with a Tank and a Healer, starting-five strength 70.7-76.3, cash left 151k-308k; a value-picked six of mine cost 686k and rated 75.9.
- **Tests:** `test_career_empty.py` (empty clubs and money, saved teams left out, prices = season fees paid at signing, six needed, balanced computer drafts within money, drafted start unchanged, Auto roles for every club, your role edits, lineup change back to Auto, balance warning).
- Matches outside a career unchanged: replay hash `f795d106…`.

Validation: 408 tests OK; replay hash unchanged (`f795d106…`).

## 0.64.0 — 2026-12-12

Idle fixes. The user saw players "sit there not doing much and not even looking at the action" for 10-20 s, a couple of times in 4 matches.

- **Measured first** (sandboxed probe, 80 matches, a fighter counted idle after 8 s with no launch, shot, strike or heal and under 25 units of movement): 112 spells (1.4 a match, mean 11 s, longest 24.5 s), almost all while the fight went on elsewhere. Causes: Healers holding still on purpose to restock an empty medkit (50, by design since v0.22.1); fighters holding the spot their role gives them (Hold zone Tanks 28, Support 12, Flank lanes 11, Escorts 8, Core holders) with no enemy in sight, so the v0.61 hunt (needs 10 s with no attack by anyone) never started. A fighter with nothing to shoot kept its last facing, usually straight out from the wall it landed on: 29% of idle time facing more than 90 degrees away from the nearest enemy, which also kept enemies out of its view cone.
- **Face the fight** (`rifle.fight_point`, `rifle.idle_facing`): an anchored computer fighter with no target turns toward its own fresh threat reports, else the enemy a teammate in contact sees (or that teammate, if hit by someone unseen), else the enemy side.
- **Move up within the role** (`tactics.watching`, `tactics.watch_bonus`, `QUIET_WATCH = 8`): holding a spot with no enemy in sight for 8 s while teammates fight where it cannot see, a fighter picks another spot, still scored by its role (zone, lane, escort distance, behind the front, Core), with a view of the fight and nearer to it. Reason line: "Fight out of view: moving up to see it". At most once every 8 s; Healers restocking, healing, shielding or covering are left alone. Orders still decide where it may go.
- **After** (same 80 matches): 72 idle spells (role holding 62 -> 25; longest 18.7 s; 15 s or more 8 -> 4), facing away 29% -> 6%. Healer restocks unchanged (47).
- **Quick class sweep** (seeds 2000-2003, 720 matches; v0.61 run on the same seeds in brackets; noise +-8 each): two Healers 67% (68), Mixed 59% (56), one Melee 57% (45), Standard 50% (49), Shock 50% (49), Sniper 49% (46), Slinger 45% (44), one Grenadier 45% (49), two Tanks 43% (55), two Grenadiers 35% (40). Melee up and two Tanks down by about 12 points, at the edge of what two quick sweeps can tell apart.
- **Tests:** `test_watching.py` (fight point order and staleness, idle facing, an anchored fighter turns to the fight, a quiet holder moves up only when the fight is out of view, not after recent contact or a recent move or while restocking, contact recorded, spots with a view score higher but a Hold player keeps its zone).
- Replay hash changes (AI change): `f795d106…` (was `8a1ac55f…`).

Approved by the user 2026-12-12 as it is (full class sweep not run; the Melee / two Tanks shift left as is).

Validation: 399 tests OK.

## 0.63.0 — 2026-12-12

Stage 6 presentation, step 2 of 2: animation (impacts approved 2026-12-12). Same performance guard as v0.62.

- **Body squash and stretch** (`fighter_art.PoseTracker.squash`, `draw(squash=...)`): an automatic launch is anticipated by a crouch toward the wall in its last 0.18 s (not while holding, not for a played fighter); a landing presses the body flat against the wall for 0.14 s and springs back; above 320 px/s the body stretches along its flight (up to 16%). The whole rendered body is scaled along that direction, helmet included.
- **Arena extras** (`animation.py`, new): a muzzle glow with short rays at the weapon's tip for each shot (bigger for Sniper, Grenadier and Slinger; the Shock keeps its arc glow); the Slinger's band snapping forward and closing; Melee lunges leave three fading afterimages along the path, and a landed strike sweeps a filled crescent under the slash arc. They follow the Effects setting (Off leaves only the bodies; Light draws fewer rays and afterimages).
- Existing animation kept: push-off and catch poses, recoil, flinch, reload, empty medkit, the small muzzle flash on the gun.
- Drawing only: matches, replays and sweeps unchanged.
- **Tests:** `test_animation.py` (crouch only before an automatic launch, landing squash springs back, stretch only when fast, a squashed body draws and differs, muzzle glow by class and setting, Slinger band at the gun's tip, Melee afterimages and crescent, the match unchanged).
- **Measured** (same sandboxed bench as v0.62, 30 s matches): drawing mean 6.15 -> 6.43 ms on Crossroads (median 6.08 -> 6.26) and 6.53 -> 6.61 ms on Debris Field; a squashed body costs 0.179 ms against 0.169 ms plain. Impacts and animation together add about 0.3 ms a frame on average, inside the 1.5 ms budget.

Approved by the user 2026-12-12.

Validation: 392 tests OK; replay hash unchanged (`8a1ac55f…`).

## 0.62.0 — 2026-12-11

Stage 6 presentation, step 1 of 2: impacts. The user asked for impacts and animation without hurting performance; screen shake off by default (user).

- **A look per event** (`impacts.py`, new; before, every event drew the same ring and spark puff): hits spray sparks out of the far side of the body, away from the shot, with a small bright pop; rock hits throw a dust puff and stone chips out of the crater; blasts show a fast shockwave ring, a glow, burning debris and smoke; shield hits ripple where the shot landed and a breaking shield shatters into shards; eliminations burst, leave slow-cooling embers and a dim ring. Launch, catch, slip, collision, jolt and knock keep the earlier ring-and-puff look; rock flakes keep their shards.
- **Settings** on the main menu, saved with the team presets (older files read as the defaults): **Effects** Full / Light (about half the pieces) / Off, and **Screen shake** on blasts, Off by default.
- **Performance guard:** hard caps of 360 pieces and 48 rings on Full (160 and 24 on Light), the oldest dropped first. Drawing only, with its own random numbers: matches, replays, sweeps and background career matches are unchanged.
- **`main.py`:** the old particle and ring lists replaced by `impacts.Effects`; `teams.py`: `effects_level`, `screen_shake`, `set_effects`; `menu.py`: Effects and Screen shake buttons above Sound.
- **Tests:** `test_impacts.py` (every event kind has a look, the hit spray leaves the far side, chips fly out of the crater, levels and caps, pieces fade out, shake off by default and short, drawing never changes the match, settings saved/validated/rolled back, menu buttons, level cycle).
- **Measured** (sandboxed headless runs of the real game loop, this PC, 30 s matches): drawing 6.08 -> 6.15 ms a frame on Crossroads and 6.41 -> 6.50 ms on Debris Field (median), simulation unchanged. Worst case with every cap full (hits, rock hits and blasts every frame): effects add 0.90 ms on Full (p95 0.97), 0.42 ms on Light, nothing on Off; the budget was 1.5 ms.

Approved by the user 2026-12-12.

Validation: 383 tests OK; replay hash unchanged (`8a1ac55f…`).

## 0.61.0 — 2026-12-10

Stall fixes, reported by the user: some matches end in a stalemate where everyone sits in place, and fighters inside a bullet hole sometimes get stuck.

- **Measured first** (80 sandboxed single-round matches, Mixed by fit, auto roles, both modes, all arenas): 6 matches had 20-64 s with no attack from either side, 5 of them lasting until the 120 s limit; the players left were all waiting roles (Hold in its zone "watching for threats", Support "behind the front line", Flank in its lane, Escort guarding). 12 fighters were stuck 6 s or more (7 next to damaged rock, the rest at the arena wall): the recovery thruster pulse pushed a slow drifter into the surface, the weak bounce set a grab cooldown, and the next pulse pushed it back in, about every 0.2 s.
- **Hunting:** `World.attacks` / `World.last_attack` count shots, lunges and blade strikes. After `QUIET_HUNT` (10 s) without one, from `HUNT_OPENING` (20 s) into the round on, a player with no enemy in sight who is engaging or repositioning stops holding and picks destinations like a Free player (roaming the arena); reason "No contact for 10 s: hunting" (`tactics.hunting`). An Escort with a living partner does not hunt: it follows its partner, who does.
- **Grabbing:** contacts slower than `SURE_GRIP` (90 px/s) always grab the surface (cooldown or not); the recovery pulse is mirrored away from a surface bounced off in the last second (`Fighter.bounce_normal`, `bounce_time`).
- Match play changes, so replays from earlier versions no longer match: new replay hash below.
- **Tests:** `test_stalls.py` (a slow bump grabs the wall, the pulse turns away from a bounced surface, hunting timing and the opening, attacks counted, the former 63.5 s stalemate seed 170 now has no quiet spell over 30 s and hunts).
- **Checked:** the same 80 matches after the fix: no stuck fighters (12 before); quiet spells of 15 s or more 2 (16.4 s and 15.5 s; before 6, up to 63.5 s); rounds reaching the 120 s limit 8 (13 before). Quick class sweep (4 seeds, 720 matches, run before the Escort exception): every build within 4 points of the v0.48 sweep (two Healers 68%, Mixed 56%, two Tanks 55%, Shock 49%, Standard 49%, Grenadier 49%, Sniper 46%, Melee 45%, Slinger 44%, two Grenadiers 40%; noise +-8).
- **`test_roles.py`:** the Escort-near-partner margin is now +5 points (was +10). Over 24 seeds it measured +9.5 on v0.60 and +10.8 on v0.61, but any 8-seed window ranges from 0 to +20 on either version; v0.61 seeds 0-7 give +6.4.

Approved by the user 2026-12-11.

Validation: 373 tests OK; new replay hash `8a1ac55f5f2134a1aa701a918c8fc921eecae1603ed6c734874517c767edb23a` (was `fa3136fa…`).

## 0.60.0 — 2026-12-09

Sound pass: the user found the v0.49 guns toy-like ("low caliber") and the elimination sound unpleasant, and picked each replacement from rendered samples over three rounds.

- **Heavier guns:** rifle and sidearm (heavy), sniper (crack with a long echo) and launcher (thunk and a rush of air) now layer a sharp crack, a body thump and a short room echo, with soft saturation for punch. The old rifle was a 0.03 s high tick.
- **Soft lows:** deep bass hurt the user's ears, so the replaced sounds cut everything below about 90 Hz (150 Hz for the blast and sling) and keep the bass modest.
- **Blast:** a sharp bang and crackling debris instead of a deep rumble (lows lowered again at the user's request).
- **Sling:** a slingshot band twang (snap and a wobbly rubber tone) instead of a thud.
- **Elimination:** a smooth tone sinking and fading away (1.5 s) instead of the buzzy falling sawtooth.
- Launcher and elimination a little quieter than the samples (user). Other sounds unchanged.
- **`audio.py`:** `_Wave` gains `drive`, `lowpass`, `highpass`, `echo`, `twang` and `trim` (drops the silent end so long buffers do not hold mixer channels); six recipes replaced. Still standard library only; building every sound still takes about 0.2 s.
- **Tests:** `test_audio.py` allows sounds up to 1.6 s (fades) and checks the six picked sounds keep under 30% of their energy below 120 Hz.
- **Checked:** three matches through a 16-channel model of the mixer on the match clock: at most 8 channels busy at once (7 before), no sound dropped.

Approved by the user 2026-12-09.

Validation: 368 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.59.0 — 2026-12-08

Career mode, step C6: relationships (familiarity), the user's design of 2026-12-08: familiar players get a small boost to one attribute.

- **Familiarity:** every pair of players who play a match for the same club gains 0.05 (full, 1.0, after about 20 matches together, a little over a season); a pair that did not play together in a season loses 0.25 when it closes. Kept per pair in the career save only; a new career starts with none.
- **The boost:** every pair has one bond attribute, coordination, tactical awareness or composure (fixed for the pair, drawn from their ids). In a career match each player gets +round(5 x familiarity) to the bond attribute of their most familiar starter, through the team's `boosts` like camps and growth (stacks with them, capped at 99). Only one attribute per player.
- **First tried and dropped (not in this version):** coordination rules inside the match code (Healers, Tanks and covering fire preferring familiar teammates, shared spotting, hit call-outs, focus fire). Sweeps of a fully familiar five against strangers measured 49% and 46% (no gain within the noise), so on the user's call the match code has no familiarity rules at all; `simulation.py`, `tactics.py` and `rifle.py` are as in v0.58.0.
- **Screens:** the squad page shows each player's chemistry (mean familiarity with the starters) with their boost (for example "chem 48 +4 comp") and the starting five's chemistry; profiles list the three most familiar partners with each pair's bond attribute.
- **`chemistry.py`** (new): `pair`, `bond_attribute`, `best_partner`, `bond_boost`, `BOND_ATTRIBUTES`, `BOND_MAX`. **`career.py`:** `FAM_STEP`, `FAM_FADE`; `familiarity`, `familiar`, `bond_boost`, `chemistry`, `best_partners`, `play_together` (from `record`), `fade_familiarity` (from `close_season`); `preset` adds the bond boosts; saves gain `familiarity` and `together` (older saves load with none).
- **Tests:** `test_career_familiarity.py` (growth from matches together, fading apart, one fixed attribute per pair, the boost from the best starter and stacking with growth, the match code free of familiarity rules, a season, saves and the screens).
- **Checked:** a fully familiar five (every player +5 to one bond attribute) against a five of strangers, 100 seeds x both fives x both modes (400 matches, Mixed by fit, auto roles): the familiar side won 50.6% +- 4.8, so the boost at +5 is too small to measure in results. A sandboxed run of the real game loop: two starters at full familiarity both played their watched match with +5 composure (aim 54.3 -> 55.3, grip 69.05 -> 70.05, steadiness 82.0 -> 84.5), all 8 results in, presets file unchanged.

Validation: 367 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.58.0 — 2026-12-08

Career mode, step C5: injuries, with the user's rules of 2026-12-08 (one injured player per club at a time; 1-3 injuries per club a season; resilience sets how likely, recovery how long; 1-4 matchdays).

- **One at a time:** a club with an injured player cannot get another injury until that player is back; an injured player also cannot join a club that already has one (your buys, computer bids and offers).
- **How often:** after each match, a club that had players killed may get one injury. The chance is `INJURIES_PER_SEASON` / matchdays (so the same per season in any league length or format) times the killed players' mean `1.5 - resilience/99`; who is hurt is drawn among the killed with the same weights (resilience 90 is about half as likely as 30).
- **How long:** 1-4 matchdays, about `4 - 3 x recovery/99` with +-0.75 at random: high recovery 1-2, low recovery 3-4. Injuries heal over the pre-season.
- **Stand-ins:** an injured starter misses the match; the healthy bench player with the best fit for that slot's class plays it, for that match only (the saved lineup is not changed). With nobody healthy on the bench the injured player plays.
- **Other steps:** matchdays missed through injury do not count against growth (C4); computer clubs value an injured player x0.9; injuries can be turned off in the new-career settings (on by default; older saves have them on).
- **Screens:** new-career setting INJURIES; your match panel says who is injured, when they are back and who plays instead; the squad page shows "injured: back on matchday N" in red; profiles too.
- **`career.py`:** `INJURIES_PER_SEASON` (3.4), `INJURY_DAYS`, `INJURED_VALUE`; `injuries`, `injury`, `club_injured`, `stand_in`, `_cover_injuries` (from `preset`), `injury_clash`, `injury_resistance`, `injure_after` (from `record`), `missed`; saves gain `injuries`, `injury_log` and the `injuries` setting.
- **Tests:** `test_career_injuries.py` (one at a time, resilience and recovery, stand-ins for the match only, the setting off, growth/transfers/season end, about two a season and never two at once, old saves and the screens).
- **Checked:** 5 headless careers of 6 seasons with two leagues: 1.88 injuries per club-season, 91% of club-seasons had 1-3 (0: 6%, 4-5: 3%), lengths 1: 15%, 2: 52%, 3: 32%, 4: 2%, never two injured at once. A sandboxed run of the real game loop: with a starter injured, the watched match had the stand-in and not the injured player, the saved lineup was unchanged, all 8 results in, presets file unchanged.

Validation: 361 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.57.0 — 2026-12-08

Career mode, step C4: player growth (my proposal, approved by the user 2026-12-08 with one change: players who do not play lose growth they made).

- **Growth:** when a season closes, every player who played at least a quarter of the season's matchdays gains (2 + 4 x learning / 99) x the share of matchdays they played points (2-6 for a full season), rounded, spread over the attributes of the class they played most in that class fit's proportions (a Healer grows empathy, intelligence, learning, creativity). Each attribute grows at most +10 over the roster value in a career and never above 99; points that do not fit go to the next attribute.
- **Decline (the user's change):** a player who played under a quarter of the matchdays loses 1 point of earlier growth, 2 if they did not play at all (free agents included), from their largest gains; never below the roster value.
- **Where it counts:** growth lives in the career save only (`data['growth']`; the roster CSV is never written). `Career.people` now holds the grown characters (`Career.base` the roster as read), so prices, strength, class fits, computer clubs' decisions and the market all use them; matches get growth through the team's `boosts`, with any camp on top (capped at 99). Contracts already signed keep their fee.
- **Screens:** the pre-season lists your players' growth from the season just played ("Growth from season 1: Deh +2, Hortense +5, Leo +6"); profiles show grown price attributes in green and a "Grown in this career" line; the squad page uses the grown players.
- **`career.py`:** `GROWTH_BASE`, `GROWTH_LEARNING`, `GROWTH_CAP`, `DECLINE_SHARE`, `DECLINE_LOW`, `DECLINE_IDLE`; `refresh_people`, `growth`, `develop` (from `close_season`), `_grow`, `_shrink`, `match_boost`; saves gain `growth` and `last_growth` (older saves load with none).
- **Tests:** `test_career_growth.py` (a full season, half a season and learning, caps and spill, decline for idle players and free agents, matches and camps on top of growth, closing a season and saving, the screens); the transfer sanity test now measures strength as grown.
- **Checked:** 5 headless careers of 6 seasons with two leagues: about 4.2 points a season for a regular player; after 6 seasons the median grown player has +12 points and +1.3 strength (largest +4.7), 47 attributes reached the +10 cap, and players lost growth 1,196 times for not playing. A sandboxed run of the real game loop: a watched match used the grown aim (+4 perception: 54.30 -> 55.30), all 8 results in, presets file unchanged.

Validation: 354 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.56.0 — 2026-12-08

Career mode, step C3: transfers between clubs (rules agreed with the user 2026-12-08: computer clubs bid only for listed players, with real decisions; offers arrive together; computer clubs never sell an unlisted player below 100% of the standard fee; form is judged within each class, not by damage; every buy, sale and release asks for confirmation; no senseless purchases).

- **Prices:** the standard fee of a player under contract is the fees still owed on it (at least one season's fee). You buy a listed player at the club's price, an unlisted one at the standard fee (1.5x for that club's best two players). Nobody may leave a club with fewer than 6 players; a player moves at most once a season.
- **The transfer list:** list your players at 80, 100, 120 or 150% of the standard fee. Computer clubs bid in rounds: at every Next matchday, at once when you list in the pre-season, and when the season starts. Every interested club bids in the same round, and offers lapse at the next round. A club bids only if the player makes its starting five stronger (or it has fewer than 7 players), it keeps its 150k reserve after the fee and the wage, and never above what the player is worth to it: standard fee x (0.8 + 0.04 per strength point over its weakest starter, + 0.1 when in the bottom 3 or top 2), at most 1.4x. A bid at or above your price offers your price; 80-100% of it offers the club's worth (rounded down).
- **Computer clubs** list players in the pre-season or the first half of the season (at most 2, never leaving fewer than 7): short of money, the dearest contract at 90%; after 4+ matches in the bottom 3 or under 30% wins, the starter in the worst form at 100%. They sell a listed player for the best bid of 90%+ of their price, start the player they buy in place of their weakest starter, and (a full club of 8) buy only a clear upgrade (3+ strength points) and make room by releasing their weakest bench player, paying the contract out. Unsold players come off the list at season end. (Found while building: every club is full most of the time, so without this rule no deal could ever happen.)
- **Form:** contribution per minute = (damage + healing + shield damage blocked + 50 per kill + 100 per heal save) / minutes, ranked as a percentile among players whose most-played class this season is the same (3+ matches). Shown on profiles ("better than 93% of the 16 Tanks").
- **Release:** pay every fee still due on the contract at once; the player becomes a free agent.
- **Screens:** the market has three tabs: Free agents, Transfer list (other clubs' players for sale, why they are listed, price and standard fee), Your players (list at a %, take off the list, offers with the buying club and price, Release). A profile of another club's player has **Make an offer**. Buying, accepting an offer and releasing open a confirmation box (price, contract length for a purchase, cash before and after); while it is open nothing else reacts; Cancel or Escape backs out. Next matchday reports the transfer round.
- **`career.py`:** `standard_fee`, `owed`, `asking_price`, `top_two`, `can_buy`/`buy`, `release_cost`/`can_release`/`release`, `can_list`/`list_player`/`unlist`, `worth`, `bid`, `bids_for`, `affordable`, `room_maker`, `collect_offers`, `can_accept`/`accept_offer`, `transfer_round` (from `next_matchday` and `start_season`), `cpu_listings` (also when a season closes), `form`, `contribution`, `main_class`; `sign` and transfers share `_join`. Saves gain `listed`, `offers`, `transfers`, `moved` (older saves load with none).
- **Tests:** `test_career_transfers.py` (prices, buying and releasing, offers together, pre-season listing, computer listings for money and form, form within a class, a 6-season run of 3 careers checking every computer deal, old saves, the pages and confirmations by clicks).
- **Checked:** 5 headless careers of 6 seasons with two leagues: 229 deals between computer clubs (about 8 a season across 16 clubs), every one strengthened the buyer's starting five (median +4.9 strength over the replaced starter), prices 0.90-1.05 of the standard fee, no rule broken, squads always 6-8; median computer-club cash after 6 seasons 3.6M (4.95M without transfers), lowest 0.78M. A sandboxed run of the real game loop: 3 matchdays with transfer rounds, presets file unchanged.

Validation: 347 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.55.0 — 2026-12-08

Career mode, step C2d: uses for spare money (the user's ideas 2026-12-08; my details, confirmed by the user: training camps and scouts; prices proposed and approved: camp 30% of the season fee, at least 20k; scout 40k a club).

- **Training camp:** from your squad page (**Training camp** button). Pick a player and an attribute: the player gets +5 to it (max 99) for half the season's matchdays (7 of 14), and keeps playing. The camp starts with your next unplayed match and is cut short at the season's end (the page says so); camps booked in the pre-season start on matchday 1. One camp per player at a time. Price: 30% of the player's season fee, at least 20k. The page lists all 34 attributes with what each one feeds; the five that do nothing in matches (metabolism, lifespan, willpower, faith, conversation) cannot be picked; a charisma camp counts for the charisma income bonus. Prices do not change. The squad page and the profile show the camp; the profile shows fits and ratings with the boost on days it applies (the trained attribute in amber).
- **How a camp reaches the match:** `Career.preset(club, matchday)` adds `boosts` ({player: {attribute: +5}}) for players in camp that day; `teams.draft_teams` builds those players with `characters.boosted()` (attributes raised, ratings worked out again). Watched and background matches both get it; nothing outside a career has boosts, so other matches are unchanged.
- **Scouts:** other clubs' class fits, ratings, attributes, values, fees and strength now show "?" (club page and profiles). **Scout this club (40k)** on a club's page, or the button in a hidden profile, buys a report that lasts the rest of the season (bought in the pre-season: the coming season). Free agents and your own players always show; match stats stay public.
- **`career.py`:** `CAMP_BOOST`, `CAMP_SHARE`, `CAMP_MIN`, `SCOUT_FEE`, `CAMP_ATTRIBUTES`; `camp`, `boost`, `effective`, `camp_days`, `camp_price`, `camp_window`, `can_camp`, `book_camp`, `is_scouted`, `visible`, `can_scout`, `scout`; saves gain `camps` and `scouted` (older saves load with none); closing a season clears both; both payments go in your ledger (`camp`, `scout`).
- **Tests:** `test_career_camps.py` (boosted characters, a World using the boost, booking rules and windows, pre-season camps, the charisma bonus, hidden until scouted, old saves, the pages by clicks).
- **Checked:** a sandboxed run of the real game loop: a perception camp booked on matchday 1 raised the watched player's aim from 54.30 to 55.55 in the match, all 8 results came in, presets file unchanged.

Validation: 338 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.54.0 — 2026-12-08

Career mode, step C2c: two leagues (the user's rules 2026-12-08: a new career defaults to League A and League B of 8; the top 2 of B go up and the bottom 2 of A go down; prize money and income the same in both leagues; my details, confirmed: the strongest 8 start in A, pick a club in either, both leagues play the same matchday, one league still available). The user also asked that money per season match the shorter season.

- **Season money no longer depends on season length:** fees and prizes are set for a 30-matchday season (`REFERENCE_DAYS`), and every match pays 30 / matchdays times the per-match amounts (share, tickets, win/draw bonus, charisma bonus; `Career.income_scale`). A 14-matchday league earns per season what the 30-matchday league did (a test checks within 1%); one match now pays about 92k instead of 42k. `season_fee(character, seasons)` and `prize(place, clubs)` lost their matchdays argument.
- **`career.py`:** `create(..., tiers=2)` makes 16 clubs and puts the 8 with the strongest starting lineups in League A (`club['tier']`); each league plays its own round robin on the same matchdays (fixtures carry `tier`; 14 matchdays home and away); `table(tier)`; `close_season` pays prizes by place within each league (the same in both), promotes the top `MOVERS` of B and relegates the bottom `MOVERS` of A, and keeps both final tables plus who moved in the history; computer clubs sign worst finisher first (League B's bottom first). One league works as before.
- **Screens:** new-career setting LEAGUES (Two leagues of 8, the default, or One league; club counts apply to one league); the pick page shows League A on the left and League B on the right; the hub shows your league's table with League A / League B buttons to look at the other, both leagues' matches on the matchday panel (tagged A/B), promotion or relegation at the end of the season, and who went up and down in the pre-season (the table there shows the league you finished in); the match HUD names the league ("MORFIGO FLOATER LEAGUE - LEAGUE B / SEASON 1 / MATCHDAY 3").
- **Tests:** `test_career_tiers.py` (two leagues of 8, strongest in A, both play every matchday, promotion and relegation, equal prizes, equal season money for 14 and 30 matchdays, setup and hub by clicks); test_career's screen test now picks One league first; test_career_money's income checks use the scale.
- **Checked:** a 6-season headless run with two leagues: two up and two down every season, squads 6-8, and the same money as the 30-matchday league (median cash about 1.9M after season 1, about 4.95M after season 6). A sandboxed run of the real game loop with two leagues: all 8 matchday results in, stats for 80 players, presets file unchanged.

Validation: 330 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.53.0 — 2026-12-08

Career mode, step C2b: player profiles (the user asked 2026-12-08 for a screen opened by clicking a player's name, with aptitudes and stats for this season and earlier ones: games played, win %, K:D, kills, damage per minute, healing per minute, hit %, and other useful stats; the user said build it).

- **Stats recorded:** every career match result now holds `stats`, one line per player who played (`career.player_stats`): rounds, rounds survived, deaths, kills, damage, damage taken, healing, shield damage blocked, shots, hits, heal saves, seconds on the field (until going down, or the whole round) and rounds per class. Three-round matches add up the rounds each player played. `match_series.fighter_line` gained `taken`, `saves` and `died_at` (round reports only read their own fields). `Career.record` adds each line to the player's totals for the season (`data['stats'][season][id]`, with club, matches, won, drawn, lost).
- **Contract log:** every contract (league start, signings, league fill-ins) is kept in `data['contract_log']`, so a profile lists them after they end.
- **Profile page (`career_ui.py`):** name, club and contract (or free agent and fee); aptitudes: every class fit ranked with bars, the 7 match ratings, the 8 price attributes, the 1-season fee and a few other attributes; a statistics table with a row per season (newest first) and a Career total: M, Win%, K, D, K:D, damage per minute, healing per minute, hit %, survival %, shield blocked per minute, heal saves, minutes; rounds played by class; the backstory and the contract history.
- **Profile picture space (the user asked to keep it blank for now; they will add small pictures later):** a 112 x 140 frame (`CareerScreen.portrait_rect`) at the left of the Story panel, labelled "picture".
- **Ways in:** click a name on your squad page (the rest of the row still picks players to swap); **Profile** button for the chosen free agent in the market; click a club in the league table to open its squad page, then click a player. Back (or Esc) returns to where you came from.
- C2 career files without stats or a contract log still open.
- **Tests:** `test_career_profile.py` (stats over rounds, real single and three-round results, season and career totals, contract log, table cells, old C2 save, every page reached by clicks).
- **Checked:** a sandboxed run of the real game loop: the watched match saved stats for all 10 players and the season totals held all 40 starters of matchday 1; presets file unchanged.

Validation: 326 tests OK; replay hash unchanged (`fa3136fa…`). The first full run had 9 errors in test_report and test_rounds: their stand-in fighters lack the three new fields, so `fighter_line` now reads them with a default of 0.

## 0.52.1 — 2026-12-08

The user approved C2 and asked for a second-best class on the free-agent list (some players are versatile), and for a player profile screen in the plan.

- **Market:** a "2nd best" column next to "Best class" (class and fit, in the class colour); the chosen player's line shows both. `career_ui.top_classes` ranks every class by fit (the first is always `best_fit`).
- **Plan (PROJECT_SPEC, Career mode):** new step **C2b player profile**, next: click a player's name to see aptitudes (all class fits, match ratings, price attributes, value, fee, backstory), contract and club history, and stats per season and for the career (matches, win %, kills, deaths, K:D, damage and damage per minute, healing per minute, hit %, survival %, shield blocked per minute, heal saves, minutes, classes played). Career matches will need to store per-player stats from then on.
- **Tests:** second-best class order.

Validation: 320 tests OK; replay hash unchanged (`fa3136fa…`).


## 0.52.0 — 2026-12-08

Career mode, step C2: money and contracts. Rules from the user (2026-12-08): a flat fee paid every season, also on multi-season contracts, with a discount for longer deals; the club is bound to the player for the whole contract; contracts run 1-4 seasons; squads hold 6 to 8 players; signing before the season and mid-season; contracts end only at the end of a season, and a club under 6 must sign before the next one; the price from the mean of 8 attributes the user picked (strength, perception, composure, charisma, determination, deception, intelligence, balance); a per-match revenue bonus from the highest charisma among the players a club used; the player gets first pick of free agents before computer clubs. My proposals the user approved: the numbers below, mid-season signings paying only the rest of the season, random 1-4 season starting contracts, computer clubs signing, league fill-ins for a club that cannot pay, 500k starting cash.

- **Prices (`career.py`):** fee per season = 2,000 x matchdays x 1.06 per point of the 8-attribute mean above 50, rounded to 1,000 (30 matchdays: 18k to 478k, median 128k); 1/2/3/4 seasons pay 100/90/80/70% of it each season. A mid-season signing pays the share of the season still to come.
- **Money in:** per match 30k league share + 7.5k tickets + 8k for a win or 3k for a draw + 250 per charisma point above 60 of the best charisma among the players who played (`result_of` now lists them, `played`); prize money from 400k (champion) to 40k (last), scaled by season length. Clubs start with 500k; season 1 fees are paid by the league.
- **Contracts:** everyone in a new league gets a random 1-4 season contract. `close_season()` pays prizes, ends the contracts that run out (players become free agents; the bench moves up so starters stay first; roles and escort partners are dropped when the starters change) and opens the **pre-season**. You sign first; `start_season()` then lets computer clubs sign (worst finisher first, one per club per round, the strongest player whose fee fits their money per open place, keeping 150k after this season's fees), gives any club still under 6 the cheapest free agents on 1-season deals (even into debt), charges every unpaid fee and makes the fixtures. Start is refused while your squad is under 6 and you can still afford someone. A club in debt cannot sign; there is no release.
- **Screens (`career_ui.py`):** cash on the hub; Market button; "Close season N" and a pre-season panel (your ended contracts, squad size, fees due, Start season); the **market** (free agents sortable by price, strength, charisma or name, 14 a page; the chosen player's backstory, the 8 price attributes, contract length 1-4 with the yearly fee, pay-now cost, Sign); your match shows what it earned; the squad page shows each contract's end and fee.
- **`characters.py`:** each Character keeps all 34 roster attributes (`attributes`) and its `description`. Ratings unchanged.
- Career saves are now schema 2; older career files are refused (the user had none).
- **Tests:** `test_career_money.py` (prices, starting contracts, match income and charisma bonus, `played` from a real match, closing a season, first pick and computer signings, start refused / league fill-in, mid-season proration and limits, save/load, the market screen by clicks); test_career's season test goes through the pre-season.
- **Checked:** a 6-season headless run with made-up results (16 clubs): squads stay 6-8, computer clubs sign 28-56 players a season, no fill-ins needed. Clubs bank about 0.5M a season with these numbers (median cash about 1.9M after season 1, about 4.9M after season 6), so money gets loose over many seasons; the user will add uses for spare money later (not tuned). A sandboxed run of the real game loop: the watched match's result carries its player lists; presets file unchanged.

Validation: 319 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.51.2 — 2026-12-08

The user asked for a short backstory for each new character, and for the league to be called "Morfigo Floater League".

- **Backstories:** every one of the 150 extra characters' `description` now ends in `Backstory: ...` (one to three sentences, 226-388 characters in all). The 50 series characters' backstories are written by hand, in my own words, with how each one ended up in a zero-g league. The 100 made-up players' backstories are built from where they grew up (by species and nationality), a past job that fits their best attribute, how they were recruited, and a habit that matches their weakest attribute, with he/she/they as their sex gives. The old tag " Free agent made for Gravity Arena careers (v0.51)." was dropped. Attributes and everything else are unchanged. The game does not show descriptions yet; the C2 market can. Backup of the file before: in the scratchpad (`gravity_extra_characters_before_backstories.csv`).
- **League name:** `career.LEAGUE_NAME = 'Morfigo Floater League'`, shown as the season hub's table title, on the Career saves page, and in the match HUD during a career match (`MORFIGO FLOATER LEAGUE / SEASON n / MATCHDAY m`).

Validation: 310 tests OK; replay hash unchanged (`fa3136fa…`). (A run started before the league-name edit had 9 errors: main.py imported a name the already-loaded career module did not have yet; a clean run after the edits passes.)

## 0.51.1 — 2026-12-08

The user asked for 50 more extra characters from Game of Thrones, Dune and Battlestar Galactica, with a similar distribution.

- **`gravity_extra_characters.csv` now has 150 rows:** `GAX101`-`GAX150` added (18 Game of Thrones, 16 Dune, 16 Battlestar Galactica). Each starts from the master's attribute model (as the first 100); its defining traits are set by hand (6-15 attributes each), and the attributes not set by hand are lowered 6 points so the 50 average like the master (strength 69.0 vs 69.2; range 56.9-81.1). Without that, they averaged 72.3. Descriptions are my own one-liners. Nationality = home (The North, Westerlands, Caladan, Arrakis, Giedi Prime, Caprica, ...); religions from the schema list (Animist for the old northern gods, Christian for the Seven and the Orange Catholic faith, Fremen, Cylon; Colonials left blank, since the schema has no polytheist entry); humanoid Cylons are species `cylon`; evil2good follows empathy, loyalty, deception and aggression. "Apollo" and "Athena" already exist in the master, so those two are shown as Lee Adama and Sharon.
- Careers see 273 characters (145 free agents with 16 clubs). Random sides and sweeps still use the master only; replay hash unchanged.
- **Tests:** test_extra_roster counts 150 in order, checks signature traits (Tyrion, the Mountain, Starbuck) and that the 50 average within 1.5 of the master.

## 0.51.0 — 2026-12-08

The user approved C1 and asked for 100 more players to trade with, with the same attribute distribution on average, varied, a little weaker than their roster but not much, and nothing wildly strong or weak.

- **`lbs_references/gravity_extra_characters.csv` (new, 100 rows, `GAX001`-`GAX100`):** the master's columns. Attributes drawn from the master's own pattern (means, spreads and correlations, through a Cholesky factor of the correlation matrix), mean lowered 2 points, spread x0.85, kept within 12-94; a character whose overall strength (`career.strength`) fell outside the master's 10th percentile minus 2 to its 90th percentile was drawn again. Strength: extras 65.7 on average (57.0-76.9), master 69.2 (49.7-86.6). Made-up names, species, nationality, religion (atheists low faith), body size by species, a one-line description. Generator kept in the scratchpad (seed 20261208); the file is the user's to edit.
- **The master roster is not written** (it is shared with other projects): the extras are a second file. `characters.load_roster()` reads the master, then the extras (`Character.extra`); `load_roster(extra_path=False)` and `master_only()` give the master alone.
- **Random sides (`teams.draft_teams`) and the class, management and role sweeps draw from the master only,** so random matches, sweeps and the replay hash are unchanged.
- Careers now see 223 characters: 16 clubs get the full 5 + 3 again, with 95 free agents.
- **Tests:** `test_extra_roster.py` (loads after the master, same columns and ranges, a little weaker on average and inside the master's range, random sides never take extras, other roster files load alone, duplicate IDs refused, career benches); test_teams' draft check now compares with the master roster; test_career works out the 16-club bench from the roster size.

Validation: 309 tests. The first full run had one failure: test_roles' pooled Escort check (roles 55% near the partner vs Free 51%, needs +10 points), because its helper drew random teams from the whole roster and so got different players. test_roles, test_role_telemetry and test_team_call now draw from the master roster as before, and pass. Replay hash unchanged (`fa3136fa…`).

## 0.50.0 — 2026-12-08

Career mode, step C1 (the user approved the design 2026-12-08 and asked for up to 16 clubs, the player picking which club to control, and new clubs made to fill the league; squads 5 starters + 3 bench).

- **`career.py` (new):** `Career.create` (the user's saved teams first, skipping one that shares players with an earlier one; then new clubs from `CLUB_KITS`, 16 names and kits I made; random deal, new clubs evened out by swapping starters, benches dealt weakest club first; the rest are free agents), `round_robin` (circle method; every club plays on each side within one of even), fixtures with seeds and arenas (Expanse left out, as in tournaments), `record`, `table`, `next_matchday`, `next_season` (history keeps each final table), `swap`, `set_class`, `save`/`load` (atomic JSON), `saves`, `result_of`.
- **Squad size:** 123 characters cannot fill 16 clubs x 8, so `bench_size` gives 3 on the bench while clubs x 8 fits the roster, else 2 (16 clubs: 5 + 2, 11 free agents).
- **Background matches:** `career_runner.Runner` starts `career_worker.py` processes (a separate script, so a worker never opens the game window), up to 8 at once, one retry, results read from JSON; stopped when a career closes or the game quits. A headless match takes 3-40 s of CPU (polygon arenas are slow), so a matchday finishes while you watch your own match.
- **Screens (`career_ui.py`):** saved careers + new career settings; pick your club; season hub (table, matchday results, your match: Watch / Play instantly / Squad, Next matchday, champion and next season); squad (swap, class).
- **`main.py`:** `career_watch` restarts with the fixture's seed, arena and clubs (career format and mode); the result is stored when the match is over; `menu.career.tick()` every frame; the summary's buttons lead back to Career. **`menu.py`:** Career button (the row now holds 8 buttons; "Career statistics" renamed Statistics).
- **Tests:** `test_career.py` (round robin, dealing without shared players, even new clubs, kits, results/table/seasons, three-round points, squad edits, save/load, worker = in-process result, runner retry, screens and menu in a temporary folder).
- **Checked:** a sandboxed run of the real game loop (headless): Career, 8 clubs, pick, watch the match to the end: all four matchday results saved, job folder removed, presets file unchanged.
- **New clubs as presets (the user asked, 2026-12-08, to make the extra clubs from the roster with no repeated players; they may edit them later):** 10 presets added to team_presets.json (Orbit Wolves ... Meteor Mavericks, kits from `CLUB_KITS`), each 5 starters (Mixed by fit classes) + 3 bench (best class), dealt at random from the 93 players outside the user's six teams and evened out (starter strength 69.2-69.5). 16 presets, 110 players, none twice, 13 left as free agents; the user's six teams and the match selection unchanged. Backup of the file before: `team_presets_backup_before_v0_50_clubs.json`. A 16-club career now uses all 16 presets (benches cut to 2 there); 12 clubs uses the first 12 saved.

Validation: 303 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.49.0 — 2026-12-08

Stage 6g, presentation, sound first (the user chose sound first and approved the design, 2026-12-08).

- **`audio.py` (new):** 26 sounds built at start-up from sine, square, saw and filtered noise with short envelopes (standard library `array`, `math`, `random`; about 0.2 s), played through `pygame.mixer` at 22050 Hz stereo. Weapons (rifle/sidearm, sniper, sling, launcher, blast, arc, blade whoosh and strike), hits and effects (hit, shield, shield break, knock, slam, jolt, death, flake, terrain, spark), quiet movement (launch, catch, slip, collision), and match/menu sounds (click, round start, round end, Core changes hands).
- **Mixing:** pan by x position, volume by event strength, movement sounds quieter, one start per sound every 45 ms, 16 channels (extra starts dropped), master volume and mute on top. If the mixer cannot open, the game runs silent.
- **Hooks (`main.py`):** world events after each step (`consume_events`), and once per frame the fighters' counters (shots by weapon, lunges, strike hits, slams), the round's end and the Core holder. Sound only reads; nothing in the simulation changed.
- **Controls:** **O** mutes / unmutes during play (the approved design said M, but M is already next arena). Main menu **Sound** button (right of SELECT ARENA) cycles Off/20/40/60/80/100%. The volume is saved in team_presets.json as `sound_volume` only when it is not the default 60 (`TeamStore.set_sound_volume`, rolled back if the write fails).
- Headless (`--smoke`) runs, sweeps and tests never open the mixer.
- **Tests:** `test_audio.py` (every sound builds and fits 16-bit; every world event kind has a sound; pan, mute, volume, rate limit and full channels with a fake mixer; silent without a device; volume steps; sound never changes a match; the saved volume; the menu button).
- Checked on this PC: the real mixer opens at 22050 Hz stereo with 16 channels and all 26 sounds. Not listened to in a match by me; a 14 s sample of every sound was rendered for the user.

Validation: 292 tests OK; replay hash unchanged (`fa3136fa…`).

## 0.48.0 — 2026-12-08

The user reported that on their laptop the game opened like full screen with text and buttons near the edges cut off. Cause (most likely): Windows display scaling (125% / 150%) enlarged the fixed 1440 x 860 window past the screen.

- **`window_fit.py`:** `make_dpi_aware()` (ctypes, standard library) tells Windows the game scales itself, before the window opens; `fitted_size()` picks the largest window with the 1440:860 shape inside 95% of the screen's width and 85% of its height, capped at 1440 x 860; `open_window()` and `toggle_fullscreen()`.
- **`main.py`:** opens the window through `window_fit` (headless smoke runs keep 1440 x 860); **F11** switches full screen (screen resolution) on and off, in menus and matches.
- Checked on this PC (1920 x 1080): DPI awareness on, window 1440 x 860, F11 to 1920 x 1080 full screen and back. Not checked on the user's laptop.
- **Tests:** `test_window_fit.py` (sizes keep the shape and fit common laptop screens; the window opens).

Validation: 284 tests OK (test_slinger now allows the Healer's creativity, the user's v0.47 choice). Nothing in play changes; the replay hash stays `fa3136fa…`.

## 0.47.0 — 2026-12-08

Stage 6f closed (the user, 2026-12-08), then the per-class attribute review the user asked for. The user picked each class's attributes from my draft (every attribute in one class only) with their own changes: Shock adds aggression, Healer drops charisma, Tank drops willpower and adds stamina, Grenadier adds focus, and (after the first build) Healer adds creativity; Assault, Sniper, Melee and Slinger as drafted. Weights are mine.

- **Class fits (`characters.WEIGHTS`):** see the table in README.md (Class fits and star health). Shared only on purpose: stamina (Assault, Tank), focus (Sniper, Grenadier), aggression (Melee, Shock), creativity (Healer, Slinger; correlation 0.45). New roster columns read: determination, intelligence, learning, memory, recovery, deception (the roster file is only read). Closest pair of fits: 0.58 (Melee, Shock), was 0.81 (Assault, Shock). Best class per character: Tank 22, Melee 20, Grenadier 19, Sniper 17, Healer 14, Assault 12, Shock 10, Slinger 9. Class averages moved by 2 points at most, so class strength should barely change.
- **Star health (the user's call):** +1 health for every attribute the game uses (28) above 90 (`characters.STAR`, `health_bonus`). 33 characters +0, 51 +1, 23 +2, 16 +3 to +13.
- The replay hash changes to `fa3136fa…` because of the health bonus only: with the bonus off it is still `b908ab56…`.

Validation: 282 tests OK; new replay hash `fa3136fa859db05aaa4b83cc3e50fa565ee9116c158058d885f4040affced79c`. 

Class sweep on these fits (`sweep_results/class_sweep_20261208_055319.txt`, seeds 2000-2011): two Healers 66% (was 56%), mixed 54%, two Tanks 53%, one Grenadier 50%, standard 50%, one Shock 50%, one Slinger 48%, one Melee 48%, one Sniper 43% (was 52%), two Grenadiers 38%. A sandbox check of two Healers against the standard team (48 matches) gave 65% on v0.46 settings, 76% with only the new fits, 82% with only the health bonus, 80% with both: even the tiny health bonus alone reshuffles the outcomes about as much, so a single 12-seed sweep cannot tell a real shift from reshuffling.

## 0.46.0 — 2026-12-07

Stage 6f, step 4: the Slinger (39% after v0.45, the lowest). The user chose the wall slam and not to tune two Grenadiers (they would not encourage that build).

- **Wall slam (`sling.slam`, called from `World.surface_hit`):** a slug that pries or shoves a fighter leaves a slam pending (`slam_by`). If the fighter hits rock or the arena wall at `SLAM_MIN` 120 or more inward speed while still staggered, it takes `SLAM_DAMAGE` 15-30 (full at `SLAM_FULL` 400), credited to the Slinger as a slug hit. Once per slug. A slam that eliminates ends the contact there (no catch or bounce on a dead body). The slam is the one left out in v0.42.0.
- **Telemetry:** `slams` and `slam_damage` (Slinger), shown as `Slams N` in the inspector; career observations, the management sweep and the class sweep record `slams`.
- **Measured:** one Slinger against the nine other class-sweep entrants (seeds 2000-2011, both modes, players and sides traded, 432 matches; the v0.45 Melee):

| Slinger | All | Elimination | Core | vs 2 Tanks | vs standard | Kills | Damage | Survives |
|---|---|---|---|---|---|---|---|---|
| v0.45 | 39% | 38% | 39% | 25% | 48% | 0.50 | 206 | 34% |
| sandbox B | 50% | 48% | 52% | 46% | 64% | 0.71 | 247 | 45% |
| v0.46 (built) | 51% | 48% | 53% | 44% | 61% | 0.72 | 247 | 45% |

  About 2.5 slams per Slinger per match. The built version differs from the sandbox only where a slam kills (the sandbox let the dead body still catch or bounce).
- **Tests:** `test_slinger.py` checks the slam's damage, once per slug, too slow, stagger over, and a slam kill.

Validation: 282 tests OK; the replay hash is unchanged (`b908ab56…`; All Assault).

Re-check after approval: a full class sweep on v0.46.0 (`sweep_results/class_sweep_20261207_235107.txt`, 2160 matches). Overall, noise about +-5: two Healers 56%, two Tanks 54%, one Shock 54%, one Sniper 52%, mixed 52%, one Slinger 51%, one Melee 49%, standard 48%, one Grenadier 44%, two Grenadiers 41% (not tuned, user's call). Two Healers came down from 59% without being touched; the Sniper needs nothing.

## 0.45.0 — 2026-12-07

Stage 6f, step 4: the Melee, first outlier to tune (the user moved it ahead of two Healers after the class sweep: 38%, last).

- **Diagnosis (sandbox, 120 matches):** the Melee is not cut down on the way in: it first lunges about 4 s in, and only 8 of 101 deaths came within 2 s of a lunge. It lives about 42 s but lands only about 3.7 strikes of about 50 damage a match, while a fighter has 200 health, so it rarely finishes anyone before healers undo the damage. Assaults kill it between lunges (62 of 101).
- **Change (variant A, user's pick):** `LUNGE_COOLDOWN` 4.0 → 2.0 s, and a strike that lands readies the next lunge within `CHAIN_READY` = 1.0 s (`melee.strike`). Damage and armour unchanged.
- **Sandbox A/B** (one Melee against the nine other class-sweep entrants, seeds 2000-2011, both modes, players and sides traded, 432 matches each):

| Melee | All | Elimination | Core | Kills | Damage | Lunges | Strikes | Survives |
|---|---|---|---|---|---|---|---|---|
| v0.44 | 38% | 39% | 37% | 0.34 | 181 | 5.5 | 3.6 | 16% |
| A (kept) | 51% | 50% | 51% | 0.64 | 254 | 8.2 | 5.1 | 26% |
| B: A + strikes 50-66 | 60% | 59% | 60% | 0.98 | 336 | 8.0 | 5.0 | 33% |

  B overshot (above two Healers' 59%). With A the Melee still struggles against two Healers (40%).
- 16 sampled matches with the real code are identical to the sandbox A results.
- **Tests:** `test_melee.py` checks the new timings and that a landed strike readies the next lunge, a bump does not.

Validation: 281 tests OK; the replay hash is unchanged (`b908ab56…`; All Assault).

## 0.44.0 — 2026-12-07

Stage 6f, step 3 (approved 2026-12-07): a class-vs-class sweep. It changes nothing in play.

- **`class_sweep.py`** (+ `run_class_sweep.bat`): ten entrants, each with at least one Tank and one Healer (user rule): standard, two Healers, two Tanks, one Sniper, one Grenadier, two Grenadiers, one Melee, one Shock, one Slinger (each in place of an Assault), and *mixed* (a random draft, Mixed by fit classes). Two Grenadiers joined to make the tenth entrant: the plan counted ten but listed nine, and two Grenadiers is on the tuning list. Round-robin, 45 pairings, same seeds and arenas for every pairing, both modes, single rounds, both teams Balanced with suggested roles and the call Auto. The second match of each seed trades players and sides between the two builds. Report: standings, head-to-head tables (both modes and each mode), the mixed drafts' classes, every fighter by class. Never touches saved data or telemetry. Options: `--quick`, `--seeds`, `--first`, `--entrants`, `--modes`, `--no-swap`, `--workers`, `--out`.
- **Tests:** `test_class_sweep.py` (every entrant has a Tank and a Healer; trading builds trades players and sides; results mirror; the report is written to a temporary folder).

First run (`sweep_results/class_sweep_20261207_154328.txt`; 12 seeds, 2160 matches, 70 minutes). Score over every opponent, noise about +-5:

| Entrant | Both | Elimination | Core | vs standard |
|---|---|---|---|---|
| two Healers | 59% | 58% | 60% | 65% |
| one Shock | 56% | 58% | 54% | 53% |
| two Tanks | 55% | 53% | 58% | 50% |
| one Sniper | 54% | 52% | 56% | 43% |
| standard | 53% | 56% | 51% | -- |
| mixed | 51% | 51% | 52% | 51% |
| one Grenadier | 47% | 49% | 46% | 49% |
| two Grenadiers | 45% | 44% | 45% | 38% |
| one Slinger | 41% | 40% | 42% | 48% |
| one Melee | 38% | 39% | 37% | 24% |

- Two Healers lead, but by less than against the standard team alone (59% against 65%); two Tanks beat them (56% to 44%).
- Melee is last against everyone but the Grenadier builds (one Melee fighter: 0.38 kills, survives 18%).
- Slinger is second-last; it is weakest against two Tanks (25%), where braced Tanks hold.
- Mixed by fit drafts (432 teams): Assault 216, Sniper 306, Grenadier 252, Slinger 234, Melee 180, Shock 108.

Validation: 280 tests OK; the replay hash is unchanged (`b908ab56…`).

## 0.43.0 — 2026-12-07

Stage 6f, step 1 of the plan the user agreed on 2026-12-07: "Mixed by fit" and auto roles for all eight classes. The user's rule for 6f testing: every team has at least one Tank and one Healer. No fit rework now; after 6f the user goes through which attributes matter for each class.

- **Mixed by fit (`fighter_classes.py`):** random sides in *Mixed by fit* mode still give the best healer fit the Healer and the best remaining tank fit the Tank. The other three now play their best attack class (`ATTACK_CLASSES`: Assault, Sniper, Grenadier, Melee, Shock, Slinger), at most one of each class but Assault. The strongest single fit (character and class) is settled first; ties go to the earlier character and class. Over 300 random fives: Sniper 179, Melee 175, Grenadier 163, Slinger 159, Assault 152, Shock 72. Like before, it never touches the random streams, and *All Assault* stays the default.
- **Auto roles (`roles.py`), measured before keeping:**
  - Tried first: a Grenadier on Support (Hold if nobody holds or two already support), a second on the other one; a Slinger on Flank (`sweep_results/management_sweep_20261207_110047.txt`). One Grenadier fell from 58% / 56% to 50% / 47%, one Slinger from 46% / 44% to 39% / 32%; two Slingers barely moved (28% / 32% to 31% / 36%); two Grenadiers rose from 35% / 33% to 47% / 35%.
  - Kept: a first Grenadier and every Slinger are placed like Assaults, as before. Only a second Grenadier gets its own role, `SECOND_GRENADIER` = Support (more than two: Support). Measured for two Grenadiers: Support 44% / 39% (`sweep_results/management_sweep_20261207_111120.txt`), Hold 38% / 31% (sandbox only), all Support / Hold 47% / 35%, old roles 35% / 33%.
  - So every build but two Grenadiers plays exactly as in v0.42.1.
- **Builder message:** the *Random-side classes* button explains the new mix.
- **Tests:** `test_classes.py` checks the new mix over 200 drafts (one Healer, one Tank, no repeated special class, the best fits honoured, every class appears) and that a mixed random side has one Healer and one Tank; `test_grenadier.py` and `test_slinger.py` check the kept roles.

Validation: 277 tests OK; the replay hash is unchanged (`b908ab56…`; it uses All Assault random sides).

## 0.42.1 — 2026-12-07

Slinger tuning, approved by the user on 2026-12-07 after a sandbox comparison (variant B): every slug hit staggers, faster slugs, and a Healer jolt. The user's one change: a hit does not restart the medkit's refill timer.

- **Stagger on every hit (`sling.py`):** a slug that hits a drifting fighter still shoves it, and now it also cannot catch a surface for `STAGGER` (0.6 s), so it sails past the rock it was heading for. Before, only a pried fighter was staggered, and about 80% of slug hits landed on fighters already drifting. Counted as `grab_blocks`.
- **Faster slugs (`fighter_classes.py`):** `SLUG_SPEED` 800 -> 1000 (a rifle round is 1050). More slugs arrive while the target is still anchored.
- **Healer jolt (`sling.py`, `abilities.py`):** a slug that hits a Healer sets `beam_jam` to `BEAM_CUT` (1.5 s), during which `can_heal` is false (the beam and the AI's healing choices both see it), and spills `MEDKIT_SPILL` (30) HP from its medkit, never more than is left. `heal_idle` is untouched, so the refill timer is not restarted. Counted as `beam_cuts` (Slinger) and `medkit_spilled` (Healer).
- **Targets:** a beaming Healer is now a first target anywhere, not only on an anchor; a Sniper still only on an anchor.
- **Timers (`simulation.py`):** `sling.tick` runs while `stagger` or `beam_jam` is above zero.
- **Screen (`main.py`):** a staggered fighter reads `NO GRIP` (was `PRIED`), a cut Healer `BEAM CUT`, both in lime; the inspector shows `Pried N  Cuts N` for a Slinger.
- **Telemetry:** observations add `grab_blocks`, `beam_cuts` and `medkit_spilled` (`career_stats.py`, `TELEMETRY.md`). The management sweep's class table adds Blocks and Cuts columns.
- **Tests (`test_slinger.py`):** the drifting-hit test checks the stagger and the block count; new `test_slug_cuts_a_healers_beam_and_spills_its_medkit` (beam cut, spill, refill timer untouched, beam back after 1.5 s, spill capped by what is left); the target-order test checks a drifting beaming Healer comes first.
- **Screenshots:** `ui_screens_v0_42/v421_beamcut.png` (+ `_zoom`), `v421_slug.png` (+ `_zoom`).

Sandbox comparison before the build (scratch script patching modules in memory; same seeds as the sweep; vs the standard team, Elimination / Core): one Slinger 31% / 24% now, 40% / 38% with stagger + speed (A), 44% / 46% with the Healer jolt too (B); two Slingers 19% / 18%, 28% / 25%, 28% / 38%. Against a two-Healer team (24 matches a cell, noise about +-18; a standard team scores 50% there): one Slinger 38% / 25%, 35% / 38%, 44% / 42%; two Slingers 10% / 4%, 23% / 17%, 25% / 25%. The jolt cut the other team's healing by about 12%: an edge against Healers, not yet a hard counter.

Measured (`sweep_results/management_sweep_20261207_100519.txt`, 2064 matches, 68.8 min; Team A's score, Elimination / Core):

| Build | v0.42.0 | v0.42.1 |
|---|---|---|
| One Slinger | 31% / 24% | 46% / 44% |
| Two Slingers | 19% / 18% | 28% / 32% |
| Standard (for comparison) | 59% / 56% | 59% / 56% |

One Slinger by style (Defensive / Balanced / Aggressive): Elimination 44 / 46 / 48%, Core 33 / 46 / 54%. Per Slinger and match: 0.51 kills, 204 damage, 21.2 slugs, 50% hit, 1.3 pried, 8.5 grab blocks, 2.1 beam cuts, survives 24% (v0.42.0: 0.43 kills, 191 damage, 46% hit, 1.46 pried, 19%). Every build without a Slinger scored exactly as in v0.42.0.

Validation: 276 tests OK; the replay hash is unchanged (`b908ab56…`), since lineups without a Slinger play exactly as before.

## 0.42.0 — 2026-12-07

Stage 6e: the Slinger, built to the design the user approved on 2026-12-07 with the review changes (pry out of the surface, a 0.6 s stagger, no wall slam for now, sharper targets, 15-22 damage), plus the user's rule that its fit shares no attributes with other classes.

- **Class (`fighter_classes.py`):** `Slinger` with the `Sling`: eight slugs, one every 1.2 s, reach 650, a reload of about 4 s (`reload_scale` .55), slug speed 800. Slug damage is 15-22 from Slinger fit. Constants: `SLING_DAMAGE`, `SLUG_SPEED`, `SLING_RANGE`, `PRY_SPEED` 200, `PRY_SIDE` .8, `SLUG_SHOVE` 70, `STAGGER` .6, `SLING_CLOSE` 200, `SLINGER_RANGE` 500. Letter `L`, lime.
- **Slinger (`sling.py`, new):**
  - Slugs are ordinary rounds (`rifle.Bullet` with `slug=True`). Rock stops them, and a raised enemy shield takes them as it takes any round.
  - On a hit, the damage lands first. Then an anchored or sliding light fighter is pried loose: pushed out of its surface plus 0.8 of the slug's sideways travel, at 200. It cannot catch a surface for 0.6 s (its `cooldown`; a new `stagger` timer drives the `PRIED` label).
  - Braced Tanks hold. A drifting fighter is shoved 70 along the slug's line.
  - Target order for the AI: a Sniper or beaming Healer on an anchor, then (Core) an enemy inside the Core, then anyone anchored in one spot for 2 s (`still_time`, new), then the nearest.
- **World (`simulation.py`):** Slinger telemetry fields, `stagger`, `still_time`; `damage_fighter(..., slug=True)` marks slug kills, and the victim's line reads `Flattened by X`.
- **AI and roles:** the Slinger joins the ranged classes in `tactics.py` (prefers about 500, moves back when an enemy is inside 200). Auto roles treat it like an Assault (no change needed in `roles.py`).
- **Look (`fighter_art.py`, `main.py`):** a slug pouch on the back; a thick, short gun with a class-coloured band and a flared muzzle. Slugs are fat grey balls with a short team-coloured trail. A pried fighter trails a lime streak and reads `PRIED`. A flying-slug badge, `Pried N` in the inspector, and a `knock` event colour.
- **Builder, records, report, sweep:**
  - The builder has a `Sln` column. The rating and fit columns moved left again, and the IDs are right-aligned and smaller so they stay inside the panel.
  - Career history records `slugs`, `slug_hits`, `knock_offs` and `times_knocked`.
  - The report reads `X flattens Y`.
  - The sweep has one- and two-Slinger builds and a Pried column: 2064 matches, about 66 minutes.
- **Fit (`characters.py`):** `slinger_fit` is balance .30, creativity .25, risk assessment .25 and adaptability .20, none of them used by any other class fit (user 2026-12-07). Across the 123 competitors it correlates .21-.40 with the other fits. The first proposal would have been .82 with Assault, and the existing fits correlate up to .81 with each other. The roster CSV is only read.
- **Measured** (`sweep_results/management_sweep_20261207_043028`, 12 seeds, both sides; Team A's score, average of the three styles, Elimination / Core). Every build without a Slinger scored exactly as in the 0.41.0 sweep.

| Build | Elimination | Core |
|---|---|---|
| Standard (control build) | 59% | 56% |
| One Slinger | 31% | 24% |
| Two Slingers | 19% | 18% |
| One Shock | 47% | 53% |
| One Melee | 34% | 40% |

  One Slinger scores 27% / 25% / 42% Defensive / Balanced / Aggressive in Elimination. Per Slinger per match in Elimination: 0.43 kills, 191 damage, 21.7 slugs, 46% hit, 1.46 enemies pried, survives 19%. An Assault manages 0.55 kills and 272 damage. A smoke check showed why the pry is rare: about 80% of slug hits land on fighters that are already drifting (most anchored stays last about half a second, about the slug's flight time). The Slinger is the weakest class so far; tuning is left for 6f unless the user chooses otherwise.
- **Validation:**
  - `test_slinger.py` (new, 11 tests): equipment and fit, a fit with no shared attributes, slug flight, hit and shove, the pry from the front, the pry direction, a braced Tank and a raised shield, the stagger stopping a catch, the slug-kill report, target order, roles, a full match recorded to a sandboxed history.
  - The full suite (275 tests) passed.
  - The replay hash is unchanged (`b908ab56…`).
  - Screenshots are in `ui_screens_v0_42/`: a pried fighter, a slug in flight, the builder.

## 0.41.0 — 2026-12-07

Stage 6d: the Shock, built to the design the user approved on 2026-12-06: an arc projector, a 0.8 s jolt, then 1.2 s before the same fighter can be jolted again, and no chain arc.

- **Class (`fighter_classes.py`):** `Shock` with the `Arc`: six arcs per cell, one every 0.9 s, reach 300, and a cell recharge of about 2 s (`reload_scale` .27). Arc damage is 14-20 from Shock fit. Constants: `SHOCK_DAMAGE`, `ARC_RANGE`, `ARC_WIDTH` 19, `JOLT_TIME` .8, `JOLT_GUARD` 1.2, `SHOCK_RANGE` 250. Letter `X`, violet.
- **Shock (`shock.py`, new):**
  - The arc is instant. It runs along the aim line to its reach or the first rock, and hits the first enemy whose centre is within 19 of the line. Teammates are passed by.
  - A raised enemy Tank shield in the way takes the arc: shield HP pays, and there is no jolt.
  - A hit enemy is jolted unless it is still guarded.
  - Target order for the AI: enemies it can jolt now, then an enemy firing at a teammate, then a Sniper, Grenadier or Healer, then the nearest.
  - Firing, timing, reload and aim error are the shared code in `rifle.py`. Only Shocks draw random numbers there, so other lineups play as before.
- **Jolt everywhere:** a jolted fighter does not fire (`rifle.py`; a reload goes on), launch, use its thrusters or recovery pulse (`simulation.py`), lunge (`melee.py`) or raise its shield further (`abilities.py`).
- **World (`simulation.py`):** jolt timers and Shock telemetry fields; `World.arcs` for drawing; `damage_fighter(..., arc=True)` marks arc kills in the kill log, and the victim's line reads `Shocked down by X`.
- **AI and roles:**
  - In `tactics.py`, the Shock lands about 250 from the enemy (less when Aggressive or on Advance). It holds the anchor and arcs while an enemy is in reach, and otherwise closes in. An empty cell does not send it off to reload.
  - In `roles.py`, the first Shock escorts an attacker (its default partner is an Advancer or Flanker) and a second advances. A Shock on Hold or Support gets a warning. The "Escort follows an Advancer" warning is not shown for a Shock.
- **Look (`fighter_art.py`, `main.py`):**
  - The body carries a power cell and a projector with coils and a forked emitter.
  - Arcs draw as a jagged bolt, and jolted fighters crackle and read `JOLT`.
  - A lightning badge, a `CELL` bar and `Jolts N` in the inspector.
  - A new `jolt` event colour. Without it the window crashed on the first jolt; found by the screenshot run.
- **Builder, records, report, sweep:**
  - The builder has a `Shk` fit column; the rating and fit columns moved left to fit.
  - Career history records `arcs`, `arc_hits`, `jolts`, `jolt_time`, `times_jolted` and `jolted_time`.
  - The report reads `X shocks down Y`.
  - The sweep has one- and two-Shock builds and a Jolts column: 1776 matches, about 56 minutes.
- **Fit (`characters.py`):** `shock_fit` is technical aptitude .30, composure .20, aggression .20, agility .15 and focus .15. The roster CSV is only read. Best fit across the 123 competitors: Sniper 26, Tank 25, Melee 20, Grenadier 19, Healer 14, Assault 11, Shock 8.
- **Measured** (`sweep_results/management_sweep_20261207_005628`, 12 seeds, both sides; Team A's score, average of the three styles, Elimination / Core):

| Build | Elimination | Core |
|---|---|---|
| Standard (control build) | 59% | 56% |
| One Shock | 47% | 53% |
| Two Shocks | 47% | 48% |
| One Grenadier | 58% | 56% |
| One Sniper | 42% | 50% |
| One Melee | 34% | 40% |

  One Shock scores 35% / 42% / 65% Defensive / Balanced / Aggressive in Elimination. Per fighter per match, in Elimination:
  - **Shock:** 0.74 kills, 276 damage, 17.5 arcs at a 90% hit rate, 9.2 jolts (about 7 enemy seconds taken away), survives 29%.
  - **Assault, for comparison:** 0.57 kills, 271 damage, survives 27%.

  The Shock sits in the middle of the classes, within noise of the standard build. No tuning; the class mix is for 6f.
- **Validation:** `test_shock.py` has 10 tests:
  1. equipment and fit
  2. arcs hit, jolt and fire no bullets
  3. reach, rock, teammates passed and misses
  4. jolt stops firing, then the guard
  5. a raised shield takes the arc, and a jolt stops raising
  6. jolt stops lunges and launches (in a real match world)
  7. arc kills in the report
  8. target order
  9. roles and partners
  10. a match with career records

  The full suite is 264 tests, OK, and the 144 builder-related tests were re-run after the last UI edits, OK. The replay hash is unchanged (`b908ab56...7502`). Screenshots are in `ui_screens_v0_41/`.

## 0.40.1 — 2026-12-06

Melee fix: the mid-air lunge dash plus armour, the fix the user chose from the 0.40.0 options.

- **Mid-air lunge (`melee.py`):** a drifting Melee may also lunge (a dash). Its drift is replaced by the lunge, in any direction. The checks are the same as from a rock: reach 380, a clear path, no teammate in the way, every 4 s, and none during Withdraw or Regroup or when bolting. Lunges from a rock are unchanged. The 0.40.0 sandbox version skipped the teammate check; the built version keeps it.
- **Armour (`simulation.py`, `fighter_classes.py` `MELEE_ARMOUR` .7):** a Melee takes 30% less damage from bullets and grenade blasts, including its own team's blasts. Blades still cut at full strength.
- **Measured** (`sweep_results/melee_v0_40_1_remeasure_20261206.txt`, 12 seeds, both sides; Team A's score, Elimination / Core; control 56% / 46%):

| Build | Defensive | Balanced | Aggressive | Average |
|---|---|---|---|---|
| One Melee | 23 / 29 | 35 / 46 | 44 / 46 | 34 / 40 (0.40.0: 24 / 21) |
| Two Melees | 21 / 21 | 31 / 25 | 50 / 42 | 34 / 29 (0.40.0: 10 / 8) |

  Per Melee per match: about 5 lunges (0.40.0: 1.5), 3.6 strikes, 181 damage and 0.30 kills; it survives 14% of matches (0.40.0: 1-2%). The Melee is still a little below an Assault, and best when Aggressive. Final tuning is left for 6f.
- **Validation:** `test_melee.py` has 12 tests, adding a mid-air dash that turns round and connects (none while regrouping) and armour against guns and blasts but not blades, with other classes unchanged. The full suite is 254 tests, OK. The replay hash is unchanged (`b908ab56...7502`).

## 0.40.0 — 2026-12-06

Stage 6c: the Melee, built to the approved design without a sidearm (the user's call: blade only).

- **Class (`fighter_classes.py`):** `Melee` with the `Blade` (no shots, no reloads; `weapon_range` 380 is the lunge reach). Strike damage 34-48 from melee fit at closing speed 300, scaled by closing speed / 300 inside x0.6-x1.4; strikes need 150 closing speed and come at most every 0.8 s. Lunge: reach 380, x1.4 launch speed, every 4 s. Preferred landing distance 250.
- **Melee (`melee.py`, new):** the lunge (AI only, from an anchor or a slide, at a known enemy with a clear path and no teammate in the way; aims at where the enemy will be; prefers enemies that are alone, reloading or unshielded) and the strike (on body contact between enemies, after the usual bounce, so the victim is knocked off its anchor; a raised Tank shield of the victim's team facing the Melee absorbs it and passes on what it cannot hold). Only Melees draw random numbers (the lunge's aim error), so other lineups play as before.
- **World (`simulation.py`):** Melee fields and timers; lunges are tried each step; `collide_players` calls the strike after the bounce; `damage_fighter(..., blade=True)` marks blade kills in the kill log and `Cut down by X`.
- **Weapons and AI:** the blade only turns to face (`rifle.py`); a blade is never `nearly_empty` or low on ammo; the Melee scores landing spots ~250 from the enemy seen by at most one, waits on the anchor for its next lunge when an enemy is in reach, and drops covering fire and fire-lane repositioning (`tactics.py`). Auto roles: Melees take Advance, then Flank, and Assaults skip the forward roles they took; warning for a Melee on Hold or Support (`roles.py`).
- **Look:** blade with guard and an empty sheath, a swing on strikes (`fighter_art.py`); slash arc, blade badge, `BLADE` in Live Squads, `LUNGE` bar, `Strikes N`, lunge timer under the body (`main.py`); **Mel** fit column; the builder's fit line uses class letters to fit six classes (`team_builder.py`); `X cuts down Y` (`match_report.py`).
- **Fit (`characters.py`):** `melee_fit` = strength .25, agility .25, courage .20, aggression .15, coordination .15 (CSV only read). Best fit across the 123 competitors: Sniper 28, Tank 26, Grenadier 21, Melee 20, Healer 15, Assault 13 (advice only).
- **Telemetry:** observations add `lunges`, `strikes`, `strike_hits`, `strikes_blocked`, `strike_damage`. `management_sweep.py` adds `one_melee` and `two_melees` and a `Strikes` column.
- **Measured** (`sweep_results/management_sweep_20261206_191937`, 12 seeds, both sides, Melee builds plus the control): one Melee (average of the styles) 24% in Elimination and 21% in Core; two Melees 10% and 8%; mirror control 56% / 46%. Per Melee per match: 0.08 kills, 83 damage, 1.7 strikes, survives 1-2%. Lunges connect about two times in three, but there are only about 1.5 per match: a lunge needs a surface and fighters spend about two thirds of the time in the air.
- **Options measured, none applied** (scratch sweeps, 12 seeds, both sides, Balanced; one Melee Elim / Core, two Melees Elim / Core; noise about +-10-20):

| Variant | One Melee | Two Melees | Per Melee: lunges / strikes / damage / survived |
| --- | --- | --- | --- |
| As built | 15% / 29% | 10% / 8% | 1.6 / 1.4 / 70 / 4% |
| Lunge from mid-air too (a dash) | 44% / 29% | 6% / 8% | 4.0 / 2.5 / 125 / 6% |
| Reach 500, cooldown 2.5 s | 21% / 25% | 8% / 4% | 2.3 / 1.9 / 93 / 4% |
| Armour: 30% less damage from guns and blasts | 40% / 33% | 8% / 8% | 3.0 / 2.4 / 118 / 14% |
| Strikes x1.5 (51-72) | 29% / 21% | 15% / 8% | 1.6 / 1.4 / 103 / 6% |
| Mid-air lunge + armour | 48% / 46% | 29% / 38% | 6.1 / 3.8 / 190 / 18% |

  Only mid-air lunges with armour brings a Melee near the other classes. The choice is the user's.
- **Validation:** `test_melee.py` (10 tests: equipment and fit, never fires, a lunge that hits hard and knocks loose, no lunge out of reach / behind rock / while withdrawing, strike scaling and the bump threshold, no strikes on teammates, shields, blade kills in the report, roles, a match with career records); replay hash unchanged (`b908ab56...7502`); screenshots in `ui_screens_v0_40/`.

## 0.39.0 — 2026-12-06

Stage 6b: the Grenadier. Friendly fire does a third of the damage an enemy takes (the user's call).

- **Class (`fighter_classes.py`):** `Grenadier` with the `Launcher`: 4 grenades, 1.4 s apart, reach 620, reload x1.15, launch speed 560 (plus the shooter's own velocity). Blast centre damage 46-62 from grenadier fit; radius 85; 35% at the edge; friendly share 1/3; push 240 at the centre (divided by mass); a push of 110 or more knocks a light fighter off its anchor; craters of radius 26; fuse 0.3-1.8 s.
- **Grenades (`grenades.py`, new):** flight, bounces off rock (normal from the rock mask) and walls, burst on the fuse or on touching an enemy body or a raised enemy shield. The blast needs a clear line (rock shields); a raised Tank shield of the victim's team between blast and victim absorbs it. Grenades draw no random numbers; the only randomness is the aim spread when one is fired.
- **World (`simulation.py`):** `world.grenades`; `friendly_damage()` for own-team blasts (no kill credit, no reveal; the kill log marks `friendly`); a round waits for grenades in flight as it does for bullets.
- **Weapons (`rifle.py`):** the launcher fires through the usual weapon code; the fuse is the distance to the target over the launch speed. `grenade_safe`: the AI does not fire at an enemy within 150 or with a teammate near it.
- **AI (`tactics.py`):** the Sniper's keep-your-distance behaviour is now shared (`RANGED`): the Grenadier prefers 450 units, backs off inside 150 and holds its anchor while lobbing (`Lobbing grenades from 430 units`). The Sniper's numbers are unchanged.
- **Report (`match_report.py`):** own-team eliminations read `X caught in Y's blast` (or `own blast`), are not first blood or streaks, and count against the right side.
- **Look:** a short, fat launcher with a wide muzzle and three grenades racked on the back (`fighter_art.py`); grenades in flight, orange blasts, a bomb badge and `Blast hits N` (`main.py`); a **Grn** fit column and a kit preview in rows of three (`team_builder.py`).
- **Fit (`characters.py`):** `grenadier_fit` = technical aptitude .30, tactical awareness .25, courage .20, coordination .15, aggression .10 (CSV only read). Best fit across the 123 competitors is now Tank 33, Sniper 29, Grenadier 26, Assault 20, Healer 15 (advice only).
- **Telemetry:** observations add `blasts`, `blast_hits`, `friendly_damage`. `management_sweep.py` adds the `one_grenadier` and `two_grenadiers` builds, an `Own dmg` column in the class table, and wider setup names.
- **Measured** (`sweep_results/management_sweep_20261206_102646`, 12 seeds, both sides, Team A against the standard build): one Grenadier (average of the three styles) 58% in Elimination and 56% in Core; two Grenadiers (Balanced) 38% and 29%; the mirror control 56% and 46% (noise about +-20 per setup). Per Grenadier per match: 1.11 / 0.88 kills, 291 / 278 damage, 52% of grenades hurt someone, survives 40-43%, 16 damage to its own team. Assaults in the same matches: 0.55 / 0.50 kills, 279 / 274 damage. No tuning now: balance is for 6f, with every class in.
- **Validation:** `test_grenadier.py` (11 tests: equipment and fit, a fired grenade reaching its target, friendly fire at a third, friendly eliminations in the report, rock cover and craters, Tank shields, knockback, wall bounces and the fuse, AI safety, roles, a match with career records); replay hash unchanged (`b908ab56...7502`); screenshots in `ui_screens_v0_39/`.

## 0.38.0 — 2026-12-06

Stage 6a: the Sniper, the first new class. Relationships moved to a future career mode (see PROJECT_SPEC.md); Stage 6 adds classes one at a time.

- **Class (`fighter_classes.py`):** `Sniper` with the `Long rifle`: magazine 5, single shots 2.2 s apart, reach 1150, round speed 1700, reload x0.8. Damage per hit 38-52 from sniper fit. Anchored spread is 0.3 of the normal spread; drifting adds 4 degrees (the rifle adds 1.6). A hit knocks a drifting target with 20 (rifle 9). Turning is x0.8. Rounds last until 1.3x the reach.
- **Fit (`characters.py`):** `sniper_fit` = perception .30, focus .25, patience .20, composure .15, dexterity .10. The roster CSV is only read. Across the 123 competitors the best fit is now Tank 45, Sniper 31, Assault 28, Healer 19 (advice only).
- **AI (`tactics.py`, `rifle.py`):** sight reaches the weapon's range (`sight_range`; everyone else keeps 900). Engage gains when a target is between 320 and the reach; an enemy inside 320 makes Reposition the better plan and drops the anchor. Preferred fighting distance 880 (rifle 530), with a penalty for spots seen by more than one threat. It holds its anchor while sniping, and does not fire while drifting unless an enemy is inside 320.
- **Roles (`roles.py`):** auto roles give a Sniper Hold if nobody holds, else Support; warning for a Sniper on Advance. Lineups without Snipers get the same suggestions as before.
- **Look:** long barrel with a scope and lens, a slim case on the back, a bigger muzzle flash (`fighter_art.py`); a ring badge, `S` chip, longer bright streak, `Long N` in the inspector (`main.py`); a **Snp** fit column and four classes in the kit preview (`team_builder.py`).
- **Telemetry:** observations add `long_hits`. `management_sweep.py` adds the `one_sniper` and `two_snipers` builds and a per-class table.
- **Measured** (management sweep, Team A against the standard build, single rounds, both sides). Damage was tuned in three passes:

| Sniper damage | One Sniper, Balanced (Elim / Core) | Two Snipers, Balanced | Sniper per match: kills / damage / survived | Assault per match |
| --- | --- | --- | --- | --- |
| 40-55 (12 seeds) | 46% / 50% | 69% / 71% | 1.09 / 336 / 54% (Elim) | 0.58 / 267 / 30% |
| 35-48 (12 seeds) | 40% / 38% | 35% / 21% | 0.82 / 304 / 38% | 0.63 / 270 / 30% |
| **38-52 (24 seeds, kept)** | 32% / 42% | 58% / 60% | 0.98 / 326 / 42% | 0.61 / 273 / 31% |

  The mirror control scored 55% / 50% on the 24 seeds (noise about +-14). Per player the kept Sniper sits a little above an Assault and level with a Tank (0.72 kills / 299 damage). Team results swing a lot with small damage changes and between one and two Snipers; the class-mix step (6f) will measure every class together and tune from there. Reports: `sweep_results/management_sweep_20261206_085228`, `_090121` and `_091320` (kept value).
- **Validation:** `test_sniper.py` (7 tests: equipment and fit, a 1000-unit shot the rifle cannot make, no drifting shots unless close, preferences, roles, builder column, a match with long hits in career history); art tests cover every class; replay hash unchanged (`b908ab56...7502`); screenshots in `ui_screens_v0_38/`.

## 0.37.0 — 2026-12-06

Stage 5e: the management sweep. Nothing in play changes.

- **`management_sweep.py`** (double-click `run_management_sweep.bat`): headless matches on several processes, written to `sweep_results/management_sweep_<time>.txt` and `.json`. Team A tries four builds (standard Assault x3 + Healer + Tank, two tanks, two healers, all Assault) x three styles (Defensive, Balanced, Aggressive) with the builder's suggested roles and the call Auto, plus `standard_free` (no roles, call Off). Team B is always standard, suggested roles, Balanced, call Auto, so `standard_balanced` is the mirror control. Same seeds for every setup, both modes, each seed played from both sides. No telemetry, no saved teams, tournaments or character history are touched.
- **First sweep** (`management_sweep_20261206_073718`, seeds 2000-2011, 9 arenas, 624 matches, 19.8 min; scores are Team A's, win 1 draw 1/2, noise about +-17-21 per setup):

| Build (avg of styles) | Elimination | Core |
| --- | --- | --- |
| two healers | 68% | 67% |
| standard | 59% | 56% |
| two tanks | 53% | 61% |
| all Assault | 26% | 25% |

| Style (avg of builds) | Elimination | Core |
| --- | --- | --- |
| Aggressive | 62% | 66% |
| Balanced | 51% | 53% |
| Defensive | 42% | 38% |

- **What it shows:** composition and style matter in both modes: two healers and the standard build beat all Assault by 30-40 points; Aggressive beats Defensive by about 20 (28 in Core). Roles help: the standard build without roles and call (`standard_free`) scores 40-42% against the control's 56%/46%. The mirror control lands within noise of 50%. No setup changes beyond its noise from Elimination to Core; the largest moves are two tanks Balanced +19 (52% to 71%) and all Assault Defensive -12 (21% to 8%).
- **Core:** most Core rounds still end by elimination. Taking the Core decides some: two healers Aggressive took it 6 times and scored 79%. Defensive teams concede control (standard Defensive 8.5 s against 13.5 s; 7 of its 12 losses were Core takes) and lose by Core takes more than any other style. In Elimination, Defensive teams draw more and play longer (two healers Defensive: 12 draws in 24, 101 s average).
- These are measurements on a fixed set of seeds, not proof of cause; they give no reason to change the Core timings agreed in 5c.
- **Validation:** `test_management_sweep.py` (4 tests; output to a temporary folder); replay hash unchanged (`b908ab56...7502`).

## 0.36.0 — 2026-12-06

Stage 5d: match reports, and three-round matches counted once in team records.

- **`match_report.py`:** `build(series)` turns a match's recorded rounds into plain JSON-safe data: the result (winner, survivor points for three-round matches), and for each round how it was decided, substitutions made before it (slot by slot), team-call changes and order changes, key moments (every elimination with the numbers left, first blood, doubles and longer streaks within 4 s, the Core opening and changing hands) and each fighter's line. The match part has team totals, each player's line over all rounds and the best performer per side.
- **Recording:** `World.kill_log` keeps every elimination (time, killer, victim, side); each recorded round now also keeps its kills, team calls, order changes and Core holder changes (changes shorter than 2 s are left out). None of this touches a random stream: the replay hash is unchanged.
- **Report panel (`match_report_ui.py`):** tabs Match / Round 1-3; arrows switch tabs, Esc or V closes. In the arena, **V** (or the **Report** button on the end-of-match summary or the round break) opens the report of the match so far. The summary is wider for its fifth button.
- **Tournaments:** every fixture played from v0.36 keeps its report in `tournament.json` (`result['report']`); click a result in the fixture list to open it. Fixtures played earlier say they have no report.
- **Team records:** the rounds of a three-round match now count as one match. Team history (W/D/L, form, by opponent, the Matches tab) groups rounds by series id and decides on survivor points; each round's observation stores `match_points` (the score after that round). Rounds from v0.34-0.35 have no points and fall back to rounds won. Per-round figures are labelled as rounds (deaths per round, top players' rounds, the trend chart). Player tables still count runs, one per round.
- **Validation:** `test_report.py` (11 tests, including a team report that counts a played three-round match once, a tournament fixture report and V in the app); replay hash unchanged (`b908ab56...7502`); screenshots in `ui_screens_v0_36/`.

## 0.35.0 — 2026-12-06

Stage 5c: Core mode and the mode picker. Elimination stays the main mode and plays exactly as before.

- **`core_mode.py`:** the Core is a circle in the middle of the arena (radius 14% of the width: 148 units, 297 on Expanse). It opens 30 s into the round. While it is open, a team gains control time whenever only it has living fighters inside; with both teams inside it is contested and nobody gains. 25 s of control takes the round (`CYAN TAKES THE CORE`); eliminating the other side still wins (`CYAN WINS`). At the 120 s limit the team with more control wins (`CYAN WINS ON CORE TIME`); level control is `DRAW / CORE LEVEL`. Survivor points work as before: the round winner scores its survivors.
- **AI:** once the Core is open, spots inside it gain value in anchor choice and idle fighters head for it and hold an anchor there (`Core: moving into the zone`, `Core: holding the zone`, `Core: fighting for the zone`). The pull starts at 0.4 when the Core opens and grows to 1 over the next minute; it rises when the team is behind on control or the other team holds the Core, and with a Push call (lower with Fall back). Roles still decide where the rest stand: Advance 1.2, Free 1.0, Flank 0.7, Hold and Escort 0.6, Support 0.5 of the pull. Withdrawing and reloading count the Core at 0.3, helping a teammate at 0.5. An Auto team call switches to Push when the team is behind on the Core (`behind on the Core`). Nothing here uses a random stream.
- **Match screen:** a dashed ring with `CORE OPENS IN 18 S` before it opens; then the zone tinted by the holder (amber when contested) with a label at its centre drawn above the rocks. The top bar adds `CORE 12.4` to each side's label and a control bar growing out from the clock toward 25 s. The summary adds a Core control row; the round break says how the Core decided the round and the control seconds.
- **Mode choice:** **Mode** button beside **Format** in the main menu's Current match panel (Elimination / Core); remembered in `team_presets.json` as `match_mode` (written only when not Elimination). Changing it starts a new match. Tournament setup adds Elimination / Core; the tournament file stores `mode`, older tournaments are Elimination.
- **Telemetry and history:** headers add `mode`; the end line adds `core` (control per team and each change of holder) for Core rounds; series info and observations add `mode`; observations add `core_time` (seconds the fighter spent inside the open Core) and `core_control` (its team's control).
- **Measured (headless, 9 arenas x 8 seeds, Expanse left out):** random drafts: Core rounds end by elimination 66 of 72 times and by taking the Core 5 times (Elimination: 70 eliminations, 2 draws); average round 57.6 s against 56.4 s in Elimination; someone is inside within about 2 s of opening. Two saved teams with roles: 60 eliminations, 12 Core takes; average round 69.5 s. Elimination still decides most Core rounds; the 30 s opening and 25 s to win are the agreed starting values and can be tuned.
- **Validation:** `test_core.py` (16 tests, including a Core match through the app and a Core tournament); replay hash unchanged (`b908ab56...7502`); screenshots in `ui_screens_v0_35/`.

## 0.34.0 — 2026-12-06

Stage 5b: three-round matches. A match is a single round (the game as before) or three rounds scored by survivor points, with substitutions only between rounds.

- **`match_series.py`:** `Series` (format, seed, map, lineups, recorded rounds), `round_points`, `round_seed` (round 1 keeps the match seed; later rounds add 10007 per round), `substitute`. All three rounds are always played; the round winner scores its survivors (1-5), the loser 0, a drawn round 0-0; more points wins, equal points is a draw. Every round starts at full health on a fresh map. Rounds share the draft seed (`World(draft_seed=...)`), so a random side keeps the same players. Sides do not swap between rounds, so colours and names never move.
- **Round break (`round_break.py`):** after rounds 1 and 2 a panel shows how the round ended, the points so far, a chip per round and both squads with each player's last-round line. Click a starter and then a substitute of the same team (either order) to swap them: classes travel with the players, the role stays with the slot, an Escort guarding the starter guards the substitute. Enter (or the button) starts the next round; orders carry over. Random sides have no bench.
- **Match screen:** points beside each side name (`SKY / 3 PTS`), `ROUND 2/3` under the clock, the match seed in the corner. After round 3 the summary covers the whole match: winner on points, `R1 3:0  R2 0:2  R3 2:0`, Points / kills / damage / accuracy / healing / blocks over all rounds, and top performers over all rounds. R rematch starts again from the lineups as picked.
- **Format choice:** **Format** button in the main menu's Current match panel (Single round / Three rounds); remembered in `team_presets.json` as `match_format` (written only when not single). Changing it starts a new match.
- **Tournaments:** setup adds Single rounds / Three rounds. Three-round results store `points` and `rounds`; the table's SD becomes PD (point difference). Simulated three-round matches keep their starters. Tournaments saved before v0.34 are single rounds.
- **Telemetry and history:** each round is its own run; header and observations carry `series` (id, format, round, rounds). Team and career statistics still count rounds as matches (to be handled with the match report, 5d).
- **Validation:** `test_rounds.py` (12 tests, including a three-round match through the app with a substitution and a simulated three-round tournament fixture); replay hash unchanged (`b908ab56...7502`); screenshots in `ui_screens_v0_34/`.

## 0.33.0 — 2026-12-06

Stage 5a: a bench. Every saved team has five starters and up to three substitutes. Substitutes are swapped in only between rounds (three-round matches come in 5b); this version saves, validates and shows the bench, and nothing changes in play.

- **`teams.py`:** preset fields `bench` (up to 3 competitor ids) and `bench_classes` (the class each substitute would play); `preset_bench`, `squad`, `bench_problem`, `BENCH_SIZE = 3`. A starter cannot sit on the bench; opposing teams may not share any squad member; a random side never drafts a substitute. Older presets load with an empty bench, an empty bench is not written, and a bench change keeps the lineup revision (the revision describes the five who start). Saving without a bench keeps the saved one, minus anyone who now starts. Still schema 1.
- **`tournament.py`:** the player-sharing check covers benches.
- **Team builder:** picks after the fifth join the bench (8 at most); BENCH rows S1-S3 under the lineup with a class chip, **To lineup** (when a starting slot is free; the player starts Free and keeps the class) and x. Substitutes are outlined in the roster. Save / Clear moved below the bench; the average ratings now fit two rows of four and the inspected player two lines.
- **Validation:** `test_bench.py` (11 tests); replay hash unchanged (`b908ab56...7502`, random drafts have no bench); screenshots in `ui_screens_v0_33/`.

## 0.32.0 — 2026-12-05

Personality in decisions, Stage 4 (4a and 4c; 4b audition workshop dropped). The user asked that every fighter follow its orders: discipline and loyalty must not affect obedience. Low discipline and composure may only make a nearly dead fighter take a desperate, bad decision.

- **`personality.py`:** patience stretches commitment time and anchor wait by `x(1 + 0.3*(patience - 0.5))` (0.85-1.15) and the switch margin to 5-11 (8 average). Steadiness = 50% discipline + 50% composure. Cornered = under 20% health with a known enemy within 600; one panic roll per cornered spell (ends above 30% health), chance `0.4*(0.5 - steadiness)/0.5`, 0 at 50+. Aggression 50+ charges the nearest enemy (Engage, no anchor, close-range spots, exposure ignored); the others bolt (Withdraw to the farthest spot, cover ignored). Up to 5 s. Panic ignores the role and the call; nothing else does.
- **Reason lines:** `Bold:` / `Cautious:` when an average-aggression fighter would have chosen differently; `Patient:` / `Impatient:` when average patience would have switched (or held); `Desperate at 15%: charging X` / `bolting into the open away from N threats`.
- **Roster:** new derived ratings `patience` and `steadiness` (`characters.py`); loyalty unused. Panic rolls use their own stream (`world.mind_rng`), drawn only by fighters who can panic.
- **Who:** every AI fighter, random drafts included (Option B). `World(personality=False)` reproduces v0.31 exactly: replay hash `09ce3672...c9c4` with personality off; new baseline with personality on `b908ab562b3d75b09a86e114efe6b0684f794307cc6282a585ea60224aab7502`.
- **Telemetry:** header `personality`; fighter states `desperate`, `trait_note`; tactical `switches`, `patient_holds`, `anchored_seconds`, `longest_anchor`, `cornered_spells`, `panics`, `panic_bolts`, `panic_charges`, `panic_seconds`; observations `personality`. BY PERSONALITY and PANIC tables in the compilation.
- **`trait_sweep.py`** (+ `run_trait_sweep.bat`): random drafts, each seed with personality on and off; style by trait band, panic table, on-minus-off style shift, broken-character check, most changed characters. Never touches saved data.
- Match screen help line mentions patience and panic.

**First trait sweep** (seeds 2000-2199, maps by seed, 400 matches in 8.3 min, 2000 fighter-matches each way):

| Measure | Result |
|---|---|
| Patience (plan changes per minute) | low 17.3, mid 17.0, high 15.9; patient holds 3.05/min for high, 0 for low |
| Patience shift, on minus off | high: -0.66 changes/min, +1.5% anchored time; low: +0.29 changes/min |
| Panic by steadiness | under 35: 27 panics in 90 cornered spells (30%); 35-49: 14 in 235 (6%); 50+: none |
| Panic kinds | 12 + 5 bolts, 15 + 9 charges; about one panic every five matches |
| Died after panic vs cornered and calm | under 35: 93% vs 92%; 35-49: 79% vs 88% (few cases) |
| Broken-character check | 0 stuck (15 s+ on one anchor), 0 silent (30 s+ alive, no shot) either way; longest anchor 10.6 s on, 9.4 s off |
| Aggression rows, on minus off | within about 1% (aggression worked the same before) |

Panic is visible as behaviour but does not change how often cornered fighters die: they die about nine times in ten either way.

Validation: 170 tests (14 new in `test_personality.py`); 169 passed in the full run. The pooled Flank-lane test in `test_roles.py` fell below its +10-point margin on its 4 seeds (22% vs 17%); over 24 seeds the gap is +17 points with personality (31% vs 14%) and +26 without (36% vs 10%), so the test now pools 8 seeds and passes (it takes about 3.5 minutes). Replay hash with personality off unchanged (`09ce3672...c9c4`); new baseline with personality on `b908ab56...7502`.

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
