"""Saved team presets (five starters plus a bench of up to three, v0.33) and immutable match lineup snapshots."""
import copy
import json
from theme import PALETTE_NAMES, TRIM_NAMES, PATTERNS, trim_clash, clash
import os
from pathlib import Path
import random
import tempfile
import uuid
from fighter_classes import CLASSES, DEFAULT_CLASS, RANDOM_MODES, valid_classes
from roles import ROLES, valid_roles, valid_partners, fill_partners, valid_sides, preset_sides
import focus as F
from characters import boosted

SOUND_DEFAULT = 60   # v0.49: sound volume (percent) until the player changes it
EFFECT_LEVELS = ('full', 'light', 'off')   # v0.62: impact effects (impacts.py); Full by default
BENCH_SIZE = 3   # v0.33: substitutes per team, swapped in between rounds (never during one)


def preset_classes(team):
    """Presets saved before v0.17 have no classes: everyone is Assault."""
    classes = team.get('classes') if team else None
    return classes[:] if valid_classes(classes) else [DEFAULT_CLASS]*5


def preset_bench(team):
    """v0.33: the substitutes (competitor ids) and the class each would play. Older presets: no bench."""
    bench = list(team.get('bench') or []) if team else []
    classes = list(team.get('bench_classes') or []) if team else []
    if len(classes) != len(bench) or any(c not in CLASSES for c in classes): classes = [DEFAULT_CLASS]*len(bench)
    return bench, classes


def squad(team):
    """Everyone in the team: the five starters and the bench."""
    return list(team['members'])+preset_bench(team)[0] if team else []


def bench_problem(bench, bench_classes, members):
    """Why a bench is invalid, or '' if it is fine."""
    if not isinstance(bench, list) or len(bench) > BENCH_SIZE: return f'A bench holds up to {BENCH_SIZE} substitutes.'
    if any(not isinstance(cid, str) for cid in bench) or len(set(bench)) != len(bench):
        return 'Each substitute can appear only once on the bench.'
    if set(bench) & set(members): return 'A starter cannot also sit on the bench.'
    if bench_classes is not None and (not isinstance(bench_classes, list) or len(bench_classes) != len(bench)
                                      or any(c not in CLASSES for c in bench_classes)):
        return 'Each substitute needs a class: '+', '.join(CLASSES)+'.'
    return ''


def validate_members(members, roster):
    if not isinstance(members, list) or len(members) != 5:
        raise ValueError('Choose exactly five competitors.')
    if any(not isinstance(cid, str) for cid in members) or len(set(members)) != 5:
        raise ValueError('Each competitor can appear only once in a team.')
    known = {c.character_id for c in roster}
    missing = set(members)-known
    if missing:
        raise ValueError('Competitors missing from the roster: '+', '.join(sorted(missing)))


def validate_matchup(presets, roster):
    if len(presets) != 2: raise ValueError('A match needs two sides.')
    used = set()
    for team in presets:
        if team is None: continue
        validate_members(team['members'], roster)
        bench = preset_bench(team)[0]
        missing = set(bench)-{c.character_id for c in roster}
        if missing: raise ValueError('Substitutes missing from the roster: '+', '.join(sorted(missing)))
        # v0.33: the bench counts too, so a substitute can never face their own team.
        if used.intersection(squad(team)):
            raise ValueError('Opposing teams share competitors. Choose another preset or a random opponent.')
        used.update(squad(team))


def draft_teams(roster, seed, presets=None):
    presets = copy.deepcopy(presets if presets is not None else [None, None])
    validate_matchup(presets, roster)
    by_id = {c.character_id: c for c in roster}
    used = {cid for p in presets if p for cid in squad(p)}   # random sides never take a substitute either
    # v0.51: random sides draw from the master roster only, so random matches are unchanged by the extras.
    random_players = iter(random.Random(seed+310).sample(
        [c for c in roster if c.character_id not in used and not c.extra], 5*presets.count(None)))
    players = []
    for team in presets:
        # v0.55: a career club's players in a training camp play with the camp's boost (team['boosts']).
        boosts = (team or {}).get('boosts') or {}
        players.extend([boosted(by_id[cid], boosts.get(cid)) for cid in team['members']] if team else
                       [next(random_players) for _ in range(5)])
    return players, presets


class TeamStore:
    def __init__(self, path, roster):
        self.path, self.roster = Path(path), roster
        self.teams = []
        self.assignments = [None, None]
        self.random_classes = 'assault'
        self.match_format = 'single'    # v0.34: 'single' or 'three' rounds
        self.match_mode = 'elimination'  # v0.35: 'elimination' or 'core'
        self.sound_volume = SOUND_DEFAULT  # v0.49: 0-100
        self.effects_level = 'full'        # v0.62: impact effects Full / Light / Off
        self.screen_shake = False          # v0.62: blasts shake the arena (off by default, user)
        self.error = ''
        if not self.path.exists(): return
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if data.get('schema') != 1: raise ValueError('Unsupported team file version.')
            teams = data['teams']
            if not isinstance(teams, list): raise ValueError('Invalid team list.')
            ids = set()
            for team in teams:
                if not isinstance(team['id'], str) or not team['id'] or team['id'] in ids:
                    raise ValueError('Team IDs must be unique.')
                ids.add(team['id'])
                if not isinstance(team['name'], str) or not team['name'].strip() or len(team['name']) > 32: raise ValueError('Invalid team name.')
                if type(team['revision']) is not int or team['revision'] < 1: raise ValueError('Invalid team revision.')
                # Preserve presets with removed roster IDs so they can be repaired in the editor.
                if (not isinstance(team['members'], list) or len(team['members']) != 5
                        or any(not isinstance(x, str) for x in team['members']) or len(set(team['members'])) != 5):
                    raise ValueError('Invalid competitor list.')
                if 'classes' in team and not valid_classes(team['classes']):
                    raise ValueError('Invalid class list (Assault, Healer or Tank for each player).')
                if 'color' in team and team['color'] not in PALETTE_NAMES: raise ValueError('Unknown team colour.')
                if 'trim' in team and team['trim'] not in TRIM_NAMES: raise ValueError('Unknown kit trim.')
                if 'pattern' in team and team['pattern'] not in PATTERNS: raise ValueError('Unknown helmet pattern.')
                if 'away' in team and team['away'] not in PALETTE_NAMES: raise ValueError('Unknown away colour.')
                problem = bench_problem(team.get('bench', []), team.get('bench_classes'), team['members'])
                if problem: raise ValueError(problem)
                if 'roles' in team and not valid_roles(team['roles']):
                    raise ValueError('Invalid role list ('+', '.join(ROLES)+' for each player).')
                if 'partners' in team and not valid_partners(team.get('roles', ['Free']*5), team['partners'], team['members']):
                    raise ValueError('Invalid escort partners (each Escort guards another member).')
                if 'sides' in team and not valid_sides(team['sides']): raise ValueError('Invalid flank sides (Auto, Top or Bottom).')
                if 'focus' in team and team['focus'] not in F.RULES: raise ValueError('Unknown focus rule.')
            assignments = data.get('assignments', [None, None])
            if (not isinstance(assignments, list) or len(assignments) != 2
                    or any(x is not None and (not isinstance(x, str) or x not in ids) for x in assignments)):
                raise ValueError('Invalid match selections.')
            random_classes = data.get('random_classes', 'assault')
            if random_classes not in RANDOM_MODES: raise ValueError('Invalid random-draft class mode.')
            match_format = data.get('match_format', 'single')
            if match_format not in ('single', 'three'): raise ValueError('Invalid match format.')
            match_mode = data.get('match_mode', 'elimination')
            if match_mode not in ('elimination', 'core'): raise ValueError('Invalid match mode.')
            sound_volume = data.get('sound_volume', SOUND_DEFAULT)
            if type(sound_volume) is not int or not 0 <= sound_volume <= 100: raise ValueError('Invalid sound volume.')
            effects_level = data.get('effects', 'full')
            if effects_level not in EFFECT_LEVELS: raise ValueError('Invalid effects setting.')
            screen_shake = data.get('screen_shake', False)
            if type(screen_shake) is not bool: raise ValueError('Invalid screen shake setting.')
            self.teams, self.assignments, self.random_classes = teams, assignments, random_classes
            self.match_format, self.match_mode, self.sound_volume = match_format, match_mode, sound_volume
            self.effects_level, self.screen_shake = effects_level, screen_shake
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            self.error = f'Cannot load team presets: {exc}. Existing file left untouched.'

    def get(self, team_id):
        return next((copy.deepcopy(t) for t in self.teams if t['id'] == team_id), None)

    def matchup(self):
        teams = [self.get(tid) for tid in self.assignments]
        validate_matchup(teams, self.roster)
        return teams

    def _write(self, teams, assignments):
        if self.error: raise ValueError(self.error)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.path.parent,
                                             prefix=self.path.name+'.', suffix='.tmp', delete=False) as file:
                temp = Path(file.name)
                # Still schema 1: classes and random_classes are optional additions older builds ignore.
                data = dict(schema=1, teams=teams, assignments=assignments, random_classes=self.random_classes)
                if self.match_format != 'single': data['match_format'] = self.match_format   # v0.34
                if self.match_mode != 'elimination': data['match_mode'] = self.match_mode    # v0.35
                if self.sound_volume != SOUND_DEFAULT: data['sound_volume'] = self.sound_volume  # v0.49
                if self.effects_level != 'full': data['effects'] = self.effects_level            # v0.62
                if self.screen_shake: data['screen_shake'] = True                                 # v0.62
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.write('\n')
            os.replace(temp, self.path)
        finally:
            if temp is not None and temp.exists(): temp.unlink()
        self.teams, self.assignments = copy.deepcopy(teams), assignments[:]

    def save(self, name, members, team_id=None, classes=None, color=None, trim=None, pattern=None, roles=None,
             partners=None, bench=None, bench_classes=None, away=None, sides=None, focus=None):
        name = name.strip()
        if not name or len(name) > 32: raise ValueError('Enter a team name of 1–32 characters.')
        validate_members(members, self.roster)
        classes = classes[:] if classes is not None else [DEFAULT_CLASS]*5
        if not valid_classes(classes): raise ValueError('Each player needs a class: '+', '.join(CLASSES)+'.')
        if any(t['name'].casefold() == name.casefold() and t['id'] != team_id for t in self.teams):
            raise ValueError('That name is already used by another preset.')
        old = self.get(team_id)
        if team_id and not old: raise ValueError('That preset no longer exists.')
        # A lineup revision covers players and their classes; a rename alone keeps the revision.
        changed = old is not None and (old['members'] != members or preset_classes(old) != classes)
        team = dict(id=old['id'] if old else uuid.uuid4().hex, name=name, members=members[:], classes=classes,
                    revision=old['revision']+int(changed) if old else 1)
        # v0.23 team colour; like a rename, a new colour keeps the lineup revision.
        color = color or (old or {}).get('color')
        if color is not None:
            if color not in PALETTE_NAMES: raise ValueError('Pick a colour from the palette.')
            team['color'] = color
        # v0.26 kit: trim colour and helmet pattern. Like the colour, they keep the lineup revision.
        trim, pattern = trim or (old or {}).get('trim'), pattern or (old or {}).get('pattern')
        if trim is not None:
            if trim not in TRIM_NAMES: raise ValueError('Pick a trim from the list.')
            if color and trim_clash(color, trim): raise ValueError(f'{trim} trim is too close to {color}: pick another.')
            team['trim'] = trim
        if pattern is not None:
            if pattern not in PATTERNS: raise ValueError('Pick a helmet pattern from the list.')
            team['pattern'] = pattern
        # v1.3.0 away colour, worn when the other side's colour is too close. Left out (None): the saved one is
        # kept while it still differs from the team colour; '' clears it (theme.away_of then picks a default).
        if away is None:
            away = (old or {}).get('away')
            if away is not None and color and clash(color, away): away = None
        elif away == '':
            away = None
        if away is not None:
            if away not in PALETTE_NAMES: raise ValueError('Pick an away colour from the palette.')
            if color and clash(color, away): raise ValueError(f'Away colour {away} is too close to {color}: pick another.')
            team['away'] = away
        # v0.28 roles: one per player, in member order. Like the kit, they keep the lineup revision.
        # Leaving them out keeps the saved roles only while the members are unchanged.
        if roles is None and old and old.get('roles') and old['members'] == members:
            roles = old['roles']
            if partners is None: partners = old.get('partners')
        if roles is not None:
            if not valid_roles(roles): raise ValueError('Each player needs a role: '+', '.join(ROLES)+'.')
            team['roles'] = roles[:]
            # v1.13 flank sides, one per player; only a Flanker's counts, and all Auto is left out of the file.
            if sides is None: sides = preset_sides(old) if old and old['members'] == members else ['Auto']*5
            if not valid_sides(sides): raise ValueError('Each flank side is Auto, Top or Bottom.')
            sides = [s if r == 'Flank' else 'Auto' for s, r in zip(sides, roles)]
            if any(s != 'Auto' for s in sides): team['sides'] = sides
            # v0.29 Escort partners (competitor ids); missing ones get the default partner.
            if 'Escort' in roles:
                given = partners or [None]*5
                if any(r == 'Escort' and q is not None and (q not in members or q == m)
                       for r, q, m in zip(roles, given, members)):
                    raise ValueError('Each Escort needs a partner: another member of the team.')
                partners = fill_partners(roles, classes, members, partners)
                if not valid_partners(roles, partners, members):
                    raise ValueError('Each Escort needs a partner: another member of the team.')
                team['partners'] = partners
        # v1.13 focus rule (Off is left out of the file). Like the kit, it keeps the lineup revision.
        if focus is None: focus = F.preset_rule(old)
        if focus not in F.RULES: raise ValueError('Pick a focus rule from the list.')
        if focus != F.DEFAULT_RULE: team['focus'] = focus
        # v0.33 bench. Like the kit it keeps the lineup revision (the revision describes the five who start).
        # Leaving it out keeps the saved bench, minus anyone who now starts.
        if bench is None:
            old_bench, old_classes = preset_bench(old)
            kept = [(b, c) for b, c in zip(old_bench, old_classes) if b not in members]
            bench, bench_classes = [b for b, _ in kept], [c for _, c in kept]
        if bench_classes is None: bench_classes = [DEFAULT_CLASS]*len(bench) if isinstance(bench, list) else None
        problem = bench_problem(bench, bench_classes, members)
        if problem: raise ValueError(problem)
        missing = set(bench)-{c.character_id for c in self.roster}
        if missing: raise ValueError('Substitutes missing from the roster: '+', '.join(sorted(missing)))
        if bench: team['bench'], team['bench_classes'] = bench[:], bench_classes[:]
        teams = [team if t['id'] == team['id'] else t for t in self.teams]
        if not old: teams.append(team)
        # Editing a selected team may create an overlap. Keep the edit, but require
        # a valid selection before the next match; never alter a running snapshot.
        self._write(teams, self.assignments)
        return copy.deepcopy(team)

    def assign(self, side, team_id):
        if side not in (0, 1): raise ValueError('Unknown side.')
        if team_id is not None and not self.get(team_id): raise ValueError('Save or select a team first.')
        assignments = self.assignments[:]
        assignments[side] = team_id
        validate_matchup([self.get(tid) for tid in assignments], self.roster)
        self._write(self.teams, assignments)

    def set_match_format(self, fmt):
        """v0.34: remember the chosen format (single round or three rounds) for the next matches."""
        if fmt not in ('single', 'three'): raise ValueError('Unknown match format.')
        previous = self.match_format
        self.match_format = fmt
        try:
            self._write(self.teams, self.assignments)
        except Exception:
            self.match_format = previous
            raise

    def set_match_mode(self, mode):
        """v0.35: remember the chosen mode (Elimination or Core) for the next matches."""
        if mode not in ('elimination', 'core'): raise ValueError('Unknown match mode.')
        previous = self.match_mode
        self.match_mode = mode
        try:
            self._write(self.teams, self.assignments)
        except Exception:
            self.match_mode = previous
            raise

    def set_effects(self, level=None, shake=None):
        """v0.62: remember the impact effects level and/or the screen shake switch."""
        if level is not None and level not in EFFECT_LEVELS: raise ValueError('Effects must be Full, Light or Off.')
        if shake is not None and type(shake) is not bool: raise ValueError('Screen shake must be on or off.')
        previous = self.effects_level, self.screen_shake
        if level is not None: self.effects_level = level
        if shake is not None: self.screen_shake = shake
        try:
            self._write(self.teams, self.assignments)
        except Exception:
            self.effects_level, self.screen_shake = previous
            raise

    def set_sound_volume(self, volume):
        """v0.49: remember the sound volume (0-100)."""
        if type(volume) is not int or not 0 <= volume <= 100: raise ValueError('Sound volume must be 0-100.')
        previous = self.sound_volume
        self.sound_volume = volume
        try:
            self._write(self.teams, self.assignments)
        except Exception:
            self.sound_volume = previous
            raise

    def set_random_classes(self, mode):
        if mode not in RANDOM_MODES: raise ValueError('Unknown random-draft class mode.')
        previous = self.random_classes
        self.random_classes = mode
        try:
            self._write(self.teams, self.assignments)
        except Exception:
            self.random_classes = previous
            raise


def team_report(path, team, include_partial=False, include_manual=False, version=None, arena=None,
                engine='current', source='both', rows=None):
    from telemetry_trends import load_observations, group_by, table, scope_line
    if rows is None:      # v1.6: the statistics screen passes the records it has already read and selected
        rows = [r for r in load_observations(path, version, arena, include_partial, include_manual, engine=engine, source=source)
                if r['context'].get('team_id') == team['id']]
    from career_stats import group_matches
    runs = {}
    for r in rows: runs.setdefault(r['run'], r)
    # v0.36: a three-round match counts once, decided on survivor points.
    matches = group_matches(rows)
    complete = [m for m in matches if m['outcome'] != 'UNFINISHED']
    wins = sum(m['outcome'] == 'WIN' for m in complete)
    draws = sum(m['outcome'] == 'DRAW' for m in complete)
    losses = len(complete)-wins-draws
    lines = [f'TEAM HISTORY: {team["name"]}',
             f'Current lineup revision: {team["revision"]} | History includes all revisions of this preset.',
             scope_line(engine, source),
             f'Partial rounds: {include_partial} | Human-involved runs: {include_manual}'
             + (f' | Version: {version}' if version else '')+(f' | Map: {arena}' if arena else ''), '',
             f'Completed: {len(complete)}   Wins: {wins}   Draws: {draws}   Losses: {losses}   '
             f'Unfinished: {len(matches)-len(complete)}   (matches; {len(runs)} rounds played)',
             'Win rate: '+(f'{100*wins/len(complete):.1f}%' if complete else '--'), '']
    if not rows:
        return '\n'.join(lines+['No matching team history yet. Assign this preset and play a match.',
                                'Earlier random matches are not retroactively attributed to saved teams.'])
    alive_min = sum(r['seconds'] for r in rows)/60
    def rate(key): return f'{sum(r[key] for r in rows)/alive_min:.2f}' if alive_min else '--'
    lines += [f'Combat per minute alive: shots {rate("shots")} / hits {rate("hits")} / kills {rate("kills")} / '
              f'damage {rate("damage")} | deaths per round: {sum(r["died"] for r in rows)/max(1, len(runs)):.2f}', '']
    lines += table([('THIS TEAM / ALL REVISIONS', rows)])
    lines += ['', 'PLAYERS WHILE REPRESENTING THIS TEAM']+table(group_by(rows, lambda r: r['character_id']+' '+r['name']))
    lines += ['', 'LINEUP REVISIONS']+table(group_by(rows, lambda r: 'Revision '+str(r['context']['team_revision'])))
    lines += ['', 'MAPS']+table(group_by(rows, lambda r: r['arena']))
    lines += ['', 'ENGINE VERSIONS']+table(group_by(rows, lambda r: r['version']))
    from tactical_metrics import summary, comparison
    lines += ['', 'TACTICAL MEASUREMENTS']+summary(rows)+['']+comparison(rows)
    lines += ['', 'LATEST 20 MATCHES / SAVED LINEUPS']
    for run, r in sorted(runs.items(), reverse=True)[:20]:
        ctx = r['context']
        outcome = 'UNFINISHED' if not r['complete'] else ('DRAW' if ctx['winner'] is None else ('WIN' if ctx['winner'] == ctx['team'] else 'LOSS'))
        lines += [f'{run} | {outcome} | {r["arena"]} | seed {r["seed"]} | rev {ctx["team_revision"]}',
                  '  Opponent: '+ctx.get('opponent_name', 'Random draft')+' | Players: '+', '.join(ctx['team_roster'])
                  +' | Classes: '+'/'.join(c[0] for c in ctx.get('team_classes', ['Assault']*5))]
    lines += ['', 'Hit% uses total hits / shots. Dmg/min and K/min use summed fighter alive time.',
              'Results count once per match. Unfinished matches never count as draws or losses.',
              'Manual filters exclude entire human-involved matches, including AI opponents.',
              'Maps, opponents, engine versions, lineup edits and repeated seeds affect comparisons.']
    return '\n'.join(lines)
