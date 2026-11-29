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

## Phase 1 — Movement audition lab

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

Add a small combat audition with a target opponent and endangered teammate to develop aim, recoil, aggression under fire, awareness, and rescue behavior. Then build a three-versus-three match with Assault, Tank, and Healer before expanding to the complete roster and five-versus-five management game. Choose a movement-driving match objective during the small-team prototype.
