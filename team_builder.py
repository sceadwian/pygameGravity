"""Pygame team editor: searchable competitors, saved presets and matchup slots."""
import sqlite3
import pygame as pg
from characters import load_roster
from teams import TeamStore, preset_classes
from telemetry_trends import load_observations, metrics
from fighter_classes import (CLASSES, DEFAULT_CLASS, RANDOM_MODES, RANDOM_MODE_LABELS, fit, best_fit,
                             COLORS as CLASS_COLORS)


def class_chip(i):
    return pg.Rect(1236, 252+i*32, 104, 26)


class TeamBuilder:
    def __init__(self, path, history_path):
        self.roster = sorted(load_roster(), key=lambda c: c.name.casefold())
        self.by_id = {c.character_id: c for c in self.roster}
        self.store = TeamStore(path, self.roster)
        self.history_path = history_path
        self.history = []
        self.name = ''
        self.query = ''
        self.members = []
        self.classes = []
        self.team_id = None
        self.inspected = None
        self.focus = 'search'
        self.scroll = self.saved_scroll = 0
        self.message = self.store.error or 'Pick five competitors, name your team, then save it.'
        self.search_box = pg.Rect(318, 171, 650, 36)
        self.name_box = pg.Rect(994, 171, 390, 36)
        self.saved_area = pg.Rect(56, 220, 236, 450)
        self.roster_area = pg.Rect(318, 252, 650, 432)
        self.buttons = {
            'new': pg.Rect(56, 171, 236, 36),
            'save': pg.Rect(994, 445, 185, 38), 'clear': pg.Rect(1190, 445, 194, 38),
            'cyan': pg.Rect(56, 704, 225, 38), 'coral': pg.Rect(296, 704, 225, 38),
            'random_cyan': pg.Rect(536, 704, 225, 38), 'random_coral': pg.Rect(776, 704, 225, 38),
            'history': pg.Rect(1016, 704, 368, 38),
            'random_classes': pg.Rect(1016, 748, 368, 30),
            'back': pg.Rect(56, 792, 236, 38), 'apply': pg.Rect(1054, 792, 330, 38),
        }

    def refresh_history(self):
        try:
            self.history = load_observations(self.history_path)
        except (OSError, sqlite3.Error) as exc:
            self.history = []
            self.message = f'Player history unavailable: {exc}'

    def filtered(self):
        q = self.query.casefold()
        return [c for c in self.roster if q in c.name.casefold() or q in c.character_id.casefold()]

    def saved(self):
        return sorted(self.store.teams, key=lambda t: t['name'].casefold())

    def select(self, team):
        self.team_id, self.name, self.members = team['id'], team['name'], team['members'][:]
        self.classes = preset_classes(team)
        self.message = f'Editing {team["name"]} / lineup revision {team["revision"]}.'

    def saved_draft(self):
        team = self.store.get(self.team_id)
        if (not team or team['name'] != self.name.strip() or team['members'] != self.members
                or preset_classes(team) != self.classes):
            raise ValueError('Save your team changes first.')
        return team

    def add_member(self, cid):
        self.members.append(cid)
        self.classes.append(DEFAULT_CLASS)

    def remove_member(self, i):
        self.classes.pop(i)
        return self.members.pop(i)

    def cycle_class(self, i):
        self.classes[i] = CLASSES[(CLASSES.index(self.classes[i])+1) % len(CLASSES)]
        c = self.by_id.get(self.members[i])
        if c: self.message = f'{c.name}: {self.classes[i]} (fit {fit(c, self.classes[i]):.0f}; best fit {best_fit(c)}). Save to keep.'

    def handle(self, event, mouse=None):
        try:
            return self._handle(event, mouse)
        except (OSError, ValueError) as exc:
            self.message = str(exc)
            return None

    def _handle(self, event, mouse):
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE: return 'teams_back', None
            if event.key == pg.K_TAB: self.focus = 'name' if self.focus == 'search' else 'search'
            attr = 'query' if self.focus == 'search' else 'name'
            if event.key == pg.K_BACKSPACE:
                setattr(self, attr, getattr(self, attr)[:-1])
                if attr == 'query': self.scroll = 0
            if event.key == pg.K_a and getattr(event, 'mod', 0) & pg.KMOD_CTRL:
                setattr(self, attr, '')
                if attr == 'query': self.scroll = 0
        if event.type == pg.TEXTINPUT:
            attr = 'query' if self.focus == 'search' else 'name'
            value = getattr(self, attr)+''.join(c for c in event.text if c.isprintable())
            setattr(self, attr, value[:64 if attr == 'query' else 32])
            if attr == 'query': self.scroll = 0
        if event.type == pg.MOUSEWHEEL:
            if mouse is not None and self.saved_area.collidepoint(mouse):
                self.saved_scroll = max(0, min(max(0, len(self.saved())-15), self.saved_scroll-event.y*3))
            else:
                self.scroll = max(0, min(max(0, len(self.filtered())-18), self.scroll-event.y*3))
        if event.type != pg.MOUSEBUTTONDOWN or event.button != 1 or mouse is None: return
        if self.search_box.collidepoint(mouse): self.focus = 'search'
        if self.name_box.collidepoint(mouse): self.focus = 'name'
        if self.saved_area.collidepoint(mouse):
            index = self.saved_scroll+int((mouse[1]-220)//30)
            if index < len(self.saved()): self.select(self.saved()[index])
        if self.roster_area.collidepoint(mouse):
            index = self.scroll+int((mouse[1]-252)//24)
            if index < len(self.filtered()):
                c = self.filtered()[index]
                self.inspected = c.character_id
                if c.character_id in self.members: self.remove_member(self.members.index(c.character_id))
                elif len(self.members) < 5: self.add_member(c.character_id)
                else: self.message = 'Team is full. Click a selected player to remove them before adding another.'
        for i in range(len(self.members)):
            if class_chip(i).collidepoint(mouse):
                self.inspected = self.members[i]
                self.cycle_class(i)
                break
            if pg.Rect(994, 250+i*32, 390, 30).collidepoint(mouse):
                self.inspected = self.remove_member(i)
                break
        for action, rect in self.buttons.items():
            if not rect.collidepoint(mouse): continue
            if action == 'new':
                self.team_id, self.name, self.members, self.classes = None, '', [], []
                self.focus = 'name'
                self.message = 'New preset. Pick five competitors and enter a unique team name.'
            elif action == 'clear': self.members, self.classes = [], []
            elif action == 'save':
                self.select(self.store.save(self.name, self.members, self.team_id, self.classes))
                self.message = 'Saved. Assign this preset to Cyan or Coral below.'
            elif action == 'random_classes':
                mode = RANDOM_MODES[(RANDOM_MODES.index(self.store.random_classes)+1) % len(RANDOM_MODES)]
                self.store.set_random_classes(mode)
                self.message = ('Random sides: everyone Assault (comparable with older history).' if mode == 'assault' else
                                'Random sides: best healer fit plays Healer, best tank fit plays Tank, rest Assault.')
                self.message += ' Applies at the next reset.'
            elif action in ('cyan', 'coral'):
                team = self.saved_draft()
                self.store.assign(0 if action == 'cyan' else 1, team['id'])
                self.message = 'Match selection saved. Apply matchup resets the current round.'
            elif action in ('random_cyan', 'random_coral'):
                self.store.assign(0 if action == 'random_cyan' else 1, None)
                self.message = 'Random side selected. Apply matchup resets the current round.'
            elif action == 'history': return 'team_history', self.saved_draft()
            elif action == 'apply': return 'lineups', self.store.matchup()
            elif action == 'back': return 'teams_back', None

    def draw(self, canvas, fonts, world):
        ink, muted, cyan, coral = (220, 231, 241), (121, 143, 166), (70, 223, 222), (255, 140, 99)
        def text(value, pos, size=14, color=ink):
            canvas.blit(fonts[size].render(str(value), True, color), pos)
        text('Build a team', (56, 73), 28)
        text('Five active players per preset. Click competitors to add/remove. Bench and substitutions come later.', (56, 113), 16, muted)
        text('SAVED PRESETS / wheel to scroll', (56, 145), 12, muted)
        text('SEARCH COMPETITORS / name or ID', (318, 145), 12, muted)
        text('TEAM NAME / click to edit', (994, 145), 12, muted)
        for rect, value, focus, placeholder in ((self.search_box, self.query, 'search', 'Search all competitors...'),
                                                 (self.name_box, self.name, 'name', 'Name your team...')):
            pg.draw.rect(canvas, (20, 32, 46), rect, border_radius=5)
            pg.draw.rect(canvas, cyan if self.focus == focus else (47, 63, 82), rect, 1, border_radius=5)
            text((value+('|' if self.focus == focus else '')) if value else placeholder, (rect.x+10, rect.y+10), 14)
        for i, team in enumerate(self.saved()[self.saved_scroll:self.saved_scroll+15]):
            rect = pg.Rect(56, 220+i*30, 236, 28)
            pg.draw.rect(canvas, (35, 65, 78) if team['id'] == self.team_id else (20, 32, 46), rect, border_radius=3)
            text(team['name'][:25], (rect.x+8, rect.y+7), 14)
        if not self.store.teams: text('No saved presets yet.', (64, 232), 14, muted)
        text('Competitor', (327, 226), 14, muted)
        for label, x in (('Aim', 520), ('Grip', 562), ('Jump', 604), ('Judge', 646), ('Aggro', 696),
                         ('Asl', 752), ('Heal', 794), ('Tank', 840), ('ID', 892)):
            text(label, (x, 226), 14, muted)
        candidates = self.filtered()
        for i, c in enumerate(candidates[self.scroll:self.scroll+18]):
            y = 252+i*24
            pg.draw.rect(canvas, (27, 65, 72) if c.character_id in self.members else (16, 25, 38), (318, y, 650, 23))
            text((' + ' if c.character_id in self.members else '   ')+c.name[:21], (322, y+4), 14)
            for attr, x in (('aim', 520), ('grip', 562), ('launch', 604), ('judgment', 646), ('aggression', 696)):
                text(f'{c.ratings[attr]:.0f}', (x, y+4), 14, cyan)
            # Class fit: the best fit is shown in its class colour, the others muted.
            best = best_fit(c)
            for cls, x in (('Assault', 752), ('Healer', 794), ('Tank', 840)):
                text(f'{fit(c, cls):.0f}', (x, y+4), 14, CLASS_COLORS[cls] if cls == best else muted)
            text(c.character_id, (892, y+4), 12, muted)
        if not candidates: text('No competitors match your search.', (330, 270), 14, muted)
        text(f'LINEUP {len(self.members)}/5 / click class to change, row to remove', (994, 226), 14, cyan)
        for i, cid in enumerate(self.members):
            c = self.by_id.get(cid)
            pg.draw.rect(canvas, (20, 32, 46), (994, 250+i*32, 390, 30), border_radius=4)
            text(f'{i+1}. '+(c.name if c else 'MISSING: '+cid)[:26], (1004, 258+i*32), 14)
            cls = self.classes[i]
            chip = class_chip(i)
            pg.draw.rect(canvas, (33, 50, 66), chip, border_radius=4)
            pg.draw.rect(canvas, CLASS_COLORS[cls], chip, 1, border_radius=4)
            text(f'{cls} {fit(c, cls):.0f}' if c else cls, (chip.x+8, chip.y+6), 12, CLASS_COLORS[cls])
            text('x', (1362, 258+i*32), 14, coral)
        selected = [self.by_id[cid] for cid in self.members if cid in self.by_id]
        text('AVERAGE RATINGS / potentials 1–99', (994, 500), 14, muted)
        for i, attr in enumerate(('aim', 'grip', 'launch', 'judgment', 'mobility', 'handling', 'durability', 'aggression')):
            value = f'{sum(c.ratings[attr] for c in selected)/len(selected):.0f}' if selected else '--'
            text(f'{attr.title():11} {value:>3}', (994+(i%2)*195, 526+i//2*22), 14, cyan)
        if self.inspected in self.by_id:
            c = self.by_id[self.inspected]
            rows = [r for r in self.history if r['character_id'] == c.character_id]
            m = metrics(rows)
            rate = f'{m["hit_rate"]:.1f}%' if m['hit_rate'] is not None else '--'
            text(c.name[:30]+f'  / best fit {best_fit(c)}', (994, 625), 14)
            kpm = f'{m["kills_min"]:.2f}' if m['kills_min'] is not None else '--'
            dpm = f'{m["damage_min"]:.0f}' if m['damage_min'] is not None else '--'
            text(f'Career: {m["runs"]} matches / Hit {rate} / Kills/min {kpm} / Dmg/min {dpm} (completed AI)', (994, 649), 12, muted)
            text('Fit  '+'   '.join(f'{cls} {fit(c, cls):.0f}' for cls in CLASSES)+'  (advisory)', (994, 673), 12,
                 CLASS_COLORS[best_fit(c)])
        labels = dict(new='New preset', save='Save team', clear='Clear lineup', cyan='Assign to Cyan', coral='Assign to Coral',
                      random_cyan='Random Cyan', random_coral='Random Coral', history='Selected team statistics',
                      back='Back to menu', apply='Apply matchup / reset round',
                      random_classes='Random-side classes: '+RANDOM_MODE_LABELS[self.store.random_classes])
        for action, rect in self.buttons.items():
            pg.draw.rect(canvas, (27, 45, 61), rect, border_radius=6)
            text(labels[action], (rect.x+12, rect.y+(7 if rect.height < 36 else 11)), 14)
        choices = [self.store.get(tid) for tid in self.store.assignments]
        text('NEXT MATCH:  Cyan / '+(choices[0]['name'] if choices[0] else 'Random draft')+
             '    vs    Coral / '+(choices[1]['name'] if choices[1] else 'Random draft'), (56, 754), 14, cyan)
        text(self.message[:105], (310, 804), 12, (255, 205, 113))
