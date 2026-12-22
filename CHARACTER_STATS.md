# Character stats and elimination — first tuning pass

The canonical sources are `lbs_references/universal_characters_master.csv` and `lbs_references/universal_character_schema.md`. The game reads the CSV with UTF-8 BOM support and preserves immutable character IDs. It never writes health, deaths, equipment, team assignments, or match results back to the master. The current file contains 123 unique characters.

## Match and weapon rules

- Ten characters are sampled without replacement using a reproducible seed and split into two teams of five. This is a random audition draft, not a team-balancing algorithm.
- Health is **150–250 HP** across the theoretical rating range. The supplied roster currently produces **165–240 HP**.
- Every rifle hit does **12 damage**, requiring **14–20 hits** for the current roster at full health. There are no headshot multipliers yet.
- Three-round bursts: **0.16 seconds** between shots, then **1.10 seconds** before the next burst. About **2.11 rounds/second** before reloads or targeting delays, versus about 3.75 previously. Fixed-step timer rounding adds a small delay.
- Magazine: **30 rounds**. Reload: **6–9 simulated seconds**, derived from handling (7.5 seconds at rating 50). Running empty prevents firing for the entire reload. This is a downtime penalty, not yet an ammunition-conservation AI.
- No passive healing. No respawns within a round. A defeated fighter stops firing, targeting, catching, and colliding; its visual remnant drifts and fades for three simulated seconds.
- Shots already in flight remain dangerous after their shooter dies. The end-of-round check waits for them to settle, allowing last-shot trades.
- One surviving team wins. Double elimination draws. At **120 simulated seconds**, an unfinished fight draws. Results remain on screen until R or N.
- F disables rifles for movement experiments; R then resets everyone to full health. R repeats the same lineup and seed with current settings; N advances the seed and drafts a new lineup. Neither operation modifies the CSV.

## Derived ratings

All scores below are weighted averages on the schema's **1–99 scale**, not probabilities. For conversion to game parameters, `n = (rating - 1) / 98`.

| Arena rating | Source formula | Current effect |
| --- | --- | --- |
| Durability | 55% resilience + 30% stamina + 15% strength | Max HP = round(150 + 100n) |
| Rifle aim | 30% dexterity + 25% perception + 25% focus + 20% composure | Aim control = 0.40 + 0.55n; higher control narrows angular spread |
| Surface grip | 30% strength + 25% coordination + 25% balance + 20% composure | Grip talent = 0.40 + 0.60n, multiplied by the shared grip slider |
| Launch precision | 40% coordination + 25% agility + 20% balance + 15% focus | Precision = 0.45 + 0.53n; higher precision reduces departure-angle error |
| Mobility | 45% speed + 30% agility + 25% strength | Multiplies the launch-power slider by 0.85 + 0.30n |
| Rifle handling | 45% dexterity + 30% technical_aptitude + 25% discipline | Reload seconds = 9.00 - 3.00n |
| Movement judgment | 40% tactical_awareness + 35% risk_assessment + 25% perception | Reduces noise in scoring potential launch destinations |
| Aggression | aggression | More aggressive fighters leave anchors sooner and prefer shared central routes more strongly |
| Patience (v0.32) | patience | Plans held and anchor waits stretched by up to 15% either way; switch margin 5-11 (8 average) |
| Steadiness (v0.32) | 50% discipline + 50% composure | Under 50, a cornered fighter (under 20% health, enemy within 600) may panic: up to 40% per spell at the lowest |

Actual shooting spread is `±[0.6 + (1 - aim_control) × 5 + drift_penalty]` degrees; drift adds 1.6 degrees. Targets are led, but shots can still miss or hit terrain. The displayed **Hit%** is observed hits divided by shots, distinct from the derived **Aim** rating.

Rifle direction, including spread, is limited to ±90 degrees from body facing. A rear target requires a gradual body turn before firing. Controlled turn rate is `80 + 80 × launch_precision` degrees/second (the converted precision parameter), multiplied by 1.2 when anchored. Collision-induced spin remains physical and is damped by attitude control. Front targets are preferred over rear targets. The visor, muzzle, and firing-arc overlay use the same facing state.

Aggression is a tendency with tradeoffs, not a damage bonus; it also biases engagement scores. Judgment affects route consistency. The shared intention evaluator scores cover and firing opportunities, while team mentality biases risk and preferred engagement range. Intelligent flanking and team coordination remain future work. All characters use equal-mass circular bodies for now; physical measurements, species, age, and identity fields do not alter combat. Identity fields provide names and IDs only.

Personality (v0.32) never makes a fighter disobey its role or the team call; the one exception is panic when nearly dead, described in `personality.py`. Loyalty is deliberately not used for obedience. Empathy, loyalty, recovery, stamina depletion, and other unused ratings are reserved for future teammate rescue, healing, fatigue, and role systems. They do not have hidden effects. Blank used ratings default to neutral 50; missing required columns, duplicate IDs, and out-of-range ratings fail validation. Restarting reloads the roster, so intentional edits made externally are picked up.

## Inspecting a fighter

Press **S** for all ten characters: HP, kills, damage dealt, actual hit percentage, aim, grip, jump precision, mobility, reload time, and alive/dead status. C and R identify the teams. Click a row to select that character for the sidebar. Damage counts actual health removed, excluding overkill; kills are awarded once to the last attacker. Deaths are match-local and never permanent roster changes.

## Historical initial pacing check (before facing restrictions)

Eight runs at default settings, seeds 42–49:

- First death: **5.9–10.9 seconds**, median **8.1 seconds**.
- Round duration: **19.7–40.4 seconds**, median **23.8 seconds**.
- All eight ended by elimination; three cyan wins and five coral wins.

This baseline predates the front-only aiming and long-reload changes and should not be treated as current pacing. It is a small reproducible smoke sample, not evidence of competitive balance. Focus fire can produce earlier deaths than a one-on-one exchange. Re-run `python balance_check.py` after tuning. All values describe simulated time, independent of playback speed.
