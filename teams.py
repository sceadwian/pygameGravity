"""Saved five-player presets and immutable match lineup snapshots."""
import copy
import json
from theme import PALETTE_NAMES, TRIM_NAMES, PATTERNS, trim_clash
import os
from pathlib import Path
import random
import tempfile
import uuid
from fighter_classes import CLASSES, DEFAULT_CLASS, RANDOM_MODES, valid_classes
from roles import ROLES, valid_roles, valid_partners, fill_partners


def preset_classes(team):
    """Presets saved before v0.17 have no classes: everyone is Assault."""
    classes = team.get('classes') if team else None
    return classes[:] if valid_classes(classes) else [DEFAULT_CLASS]*5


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
        if used.intersection(team['members']):
            raise ValueError('Opposing teams share competitors. Choose another preset or a random opponent.')
        used.update(team['members'])


def draft_teams(roster, seed, presets=None):
    presets = copy.deepcopy(presets if presets is not None else [None, None])
    validate_matchup(presets, roster)
    by_id = {c.character_id: c for c in roster}
    used = {cid for p in presets if p for cid in p['members']}
    random_players = iter(random.Random(seed+310).sample(
        [c for c in roster if c.character_id not in used], 5*presets.count(None)))
    players = []
    for team in presets:
        players.extend([by_id[cid] for cid in team['members']] if team else [next(random_players) for _ in range(5)])
    return players, presets


class TeamStore:
    def __init__(self, path, roster):
        self.path, self.roster = Path(path), roster
        self.teams = []
        self.assignments = [None, None]
        self.random_classes = 'assault'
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
                if 'roles' in team and not valid_roles(team['roles']):
                    raise ValueError('Invalid role list ('+', '.join(ROLES)+' for each player).')
                if 'partners' in team and not valid_partners(team.get('roles', ['Free']*5), team['partners'], team['members']):
                    raise ValueError('Invalid escort partners (each Escort guards another member).')
            assignments = data.get('assignments', [None, None])
            if (not isinstance(assignments, list) or len(assignments) != 2
                    or any(x is not None and (not isinstance(x, str) or x not in ids) for x in assignments)):
                raise ValueError('Invalid match selections.')
            random_classes = data.get('random_classes', 'assault')
            if random_classes not in RANDOM_MODES: raise ValueError('Invalid random-draft class mode.')
            self.teams, self.assignments, self.random_classes = teams, assignments, random_classes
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
                json.dump(dict(schema=1, teams=teams, assignments=assignments, random_classes=self.random_classes),
                          file, ensure_ascii=False, indent=2)
                file.write('\n')
            os.replace(temp, self.path)
        finally:
            if temp is not None and temp.exists(): temp.unlink()
        self.teams, self.assignments = copy.deepcopy(teams), assignments[:]

    def save(self, name, members, team_id=None, classes=None, color=None, trim=None, pattern=None, roles=None,
             partners=None):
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
        # v0.28 roles: one per player, in member order. Like the kit, they keep the lineup revision.
        # Leaving them out keeps the saved roles only while the members are unchanged.
        if roles is None and old and old.get('roles') and old['members'] == members:
            roles = old['roles']
            if partners is None: partners = old.get('partners')
        if roles is not None:
            if not valid_roles(roles): raise ValueError('Each player needs a role: '+', '.join(ROLES)+'.')
            team['roles'] = roles[:]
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

    def set_random_classes(self, mode):
        if mode not in RANDOM_MODES: raise ValueError('Unknown random-draft class mode.')
        previous = self.random_classes
        self.random_classes = mode
        try:
            self._write(self.teams, self.assignments)
        except Exception:
            self.random_classes = previous
            raise


def team_report(path, team, include_partial=False, include_manual=False, version=None, arena=None):
    from telemetry_trends import load_observations, group_by, table
    rows = [r for r in load_observations(path, version, arena, include_partial=include_partial, include_manual=include_manual)
            if r['context'].get('team_id') == team['id']]
    runs = {}
    for r in rows: runs.setdefault(r['run'], r)
    complete = [r for r in runs.values() if r['complete']]
    wins = sum(r['context'].get('winner') == r['context']['team'] for r in complete)
    draws = sum(r['context'].get('winner') is None for r in complete)
    losses = len(complete)-wins-draws
    lines = [f'TEAM HISTORY: {team["name"]}',
             f'Current lineup revision: {team["revision"]} | History includes all revisions of this preset.',
             f'Partial rounds: {include_partial} | Human-involved runs: {include_manual}'
             + (f' | Version: {version}' if version else '')+(f' | Map: {arena}' if arena else ''), '',
             f'Completed: {len(complete)}   Wins: {wins}   Draws: {draws}   Losses: {losses}   Unfinished: {len(runs)-len(complete)}',
             'Win rate: '+(f'{100*wins/len(complete):.1f}%' if complete else '--'), '']
    if not rows:
        return '\n'.join(lines+['No matching team history yet. Assign this preset and play a match.',
                                'Earlier random matches are not retroactively attributed to saved teams.'])
    alive_min = sum(r['seconds'] for r in rows)/60
    def rate(key): return f'{sum(r[key] for r in rows)/alive_min:.2f}' if alive_min else '--'
    lines += [f'Combat per minute alive: shots {rate("shots")} / hits {rate("hits")} / kills {rate("kills")} / '
              f'damage {rate("damage")} | deaths per match: {sum(r["died"] for r in rows)/max(1, len(runs)):.2f}', '']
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
