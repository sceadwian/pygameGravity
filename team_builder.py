"""Pygame team editor: searchable competitors, saved presets and matchup slots."""
import sqlite3
import pygame as pg
import theme as T
import fighter_art as art
from characters import load_roster
from teams import TeamStore, preset_classes
import roles as R
from telemetry_trends import load_observations, metrics
from fighter_classes import (CLASSES, DEFAULT_CLASS, RANDOM_MODES, RANDOM_MODE_LABELS, fit, best_fit,
                             COLORS as CLASS_COLORS)


def class_chip(i):
    return pg.Rect(1236, 252+i*32, 104, 26)


def role_chip(i):
    """v0.28: the role button on each lineup row (click cycles the roles; v0.29 right-click picks an
    Escort's partner)."""
    return pg.Rect(1150, 252+i*32, 82, 26)


# Roster columns (v0.23): sort key, header, x. Click a header to sort; click again to reverse.
COLUMNS = (('name', 'Competitor', 327), ('aim', 'Aim', 520), ('grip', 'Grip', 562), ('launch', 'Jump', 604),
           ('judgment', 'Judge', 646), ('aggression', 'Aggro', 696), ('fit:Assault', 'Asl', 752),
           ('fit:Healer', 'Heal', 794), ('fit:Tank', 'Tank', 840), ('id', 'ID', 892))


def header_rect(i):
    x = COLUMNS[i][2]-6
    right = COLUMNS[i+1][2]-6 if i+1 < len(COLUMNS) else 968
    return pg.Rect(x, 218, right-x, 28)


# Kit picker (v0.26): one popup under the KIT button with colour, trim, helmet pattern and a preview.
KIT_BOX = pg.Rect(700, 205, 692, 306)


def swatch_rect(i):
    return pg.Rect(916+(i % 5)*94, 234+(i//5)*34, 90, 30)


def trim_rect(i):
    return pg.Rect(916+(i % 7)*67, 324+(i//7)*30, 64, 26)


def pattern_rect(i):
    return pg.Rect(916+i*78, 404, 74, 76)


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
        self.roles = []            # v0.28: one role per member, in member order
        self.partners = []         # v0.29: the member id each Escort guards (None for other roles)
        self.team_id = None
        self.inspected = None
        self.focus = 'search'
        self.scroll = self.saved_scroll = 0
        self.message = self.store.error or 'Pick five competitors, name your team, then save it.'
        self.search_box = pg.Rect(318, 171, 650, 36)
        self.name_box = pg.Rect(994, 171, 256, 36)
        self.color_button = pg.Rect(1258, 171, 126, 36)
        self.color = None          # draft team colour (palette name); None: suggest a free one
        self.trim = self.pattern = None   # draft kit trim / helmet pattern; None: the defaults
        self.color_open = False
        self.sort, self.sort_desc = 'name', False
        self.saved_area = pg.Rect(56, 220, 236, 450)
        self.roster_area = pg.Rect(318, 252, 650, 432)
        self.buttons = {
            'new': pg.Rect(56, 171, 236, 36),
            'save': pg.Rect(994, 445, 185, 38), 'clear': pg.Rect(1190, 445, 194, 38),
            'cyan': pg.Rect(56, 704, 225, 38), 'coral': pg.Rect(296, 704, 225, 38),
            'random_cyan': pg.Rect(536, 704, 225, 38), 'random_coral': pg.Rect(776, 704, 225, 38),
            'history': pg.Rect(1016, 704, 368, 38),
            'random_classes': pg.Rect(1016, 748, 368, 30),
            'auto_roles': pg.Rect(1290, 221, 94, 24),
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
        found = [c for c in self.roster if q in c.name.casefold() or q in c.character_id.casefold()]
        if self.sort == 'name': key = lambda c: c.name.casefold()
        elif self.sort == 'id': key = lambda c: c.character_id
        elif self.sort.startswith('fit:'): key = lambda c: fit(c, self.sort[4:])
        else: key = lambda c: c.ratings[self.sort]
        return sorted(found, key=key, reverse=self.sort_desc)

    def colors_taken(self):
        return {t.get('color') for t in self.store.teams if t['id'] != self.team_id and t.get('color')}

    def draft_color(self):
        """The chosen colour, or the first palette colour no other saved team uses."""
        if self.color: return self.color
        taken = self.colors_taken()
        return next((n for n in T.PALETTE_NAMES if n not in taken), T.PALETTE_NAMES[0])

    def draft_trim(self):
        return self.trim or T.DEFAULT_TRIM

    def draft_pattern(self):
        return self.pattern or T.DEFAULT_PATTERN

    def draft_kit(self):
        return art.kit_for(T.color_of(self.draft_color()), T.trim_rgb(self.draft_trim()), self.draft_pattern())

    def pick_kit(self, mouse):
        """A click inside the open kit picker: colour, trim or pattern."""
        for i, name in enumerate(T.PALETTE_NAMES):
            if swatch_rect(i).collidepoint(mouse):
                self.color = name
                self.message = f'Team colour {name}. Save team to keep it.'
                if T.trim_clash(name, self.draft_trim()):
                    self.message = f'Team colour {name}; {self.draft_trim()} trim is too close to it, so the trim is back to Dark.'
                    self.trim = T.DEFAULT_TRIM
        for i, name in enumerate(T.TRIM_NAMES):
            if trim_rect(i).collidepoint(mouse):
                if T.trim_clash(self.draft_color(), name):
                    self.message = f'{name} trim is too close to {self.draft_color()}: it would not show. Pick another.'
                else:
                    self.trim = name
                    self.message = f'Trim {name}. Save team to keep it.'
        for i, name in enumerate(T.PATTERNS):
            if pattern_rect(i).collidepoint(mouse):
                self.pattern = name
                self.message = f'Helmet pattern {name}. Save team to keep it.'

    def saved(self):
        return sorted(self.store.teams, key=lambda t: t['name'].casefold())

    def select(self, team):
        self.team_id, self.name, self.members = team['id'], team['name'], team['members'][:]
        self.classes = preset_classes(team)
        self.roles = R.preset_roles(team)
        self.partners = R.preset_partners(team, self.classes)
        self.color = team.get('color')
        self.trim, self.pattern = team.get('trim'), team.get('pattern')
        self.message = f'Editing {team["name"]} / lineup revision {team["revision"]}.'

    def saved_draft(self):
        team = self.store.get(self.team_id)
        if (not team or team['name'] != self.name.strip() or team['members'] != self.members
                or preset_classes(team) != self.classes or R.preset_roles(team) != self.roles
                or R.preset_partners(team, preset_classes(team)) != self.partners):
            raise ValueError('Save your team changes first.')
        return team

    def add_member(self, cid):
        self.members.append(cid)
        self.classes.append(DEFAULT_CLASS)
        self.roles.append(R.DEFAULT_ROLE)
        self.partners.append(None)

    def remove_member(self, i):
        self.classes.pop(i)
        self.roles.pop(i)
        self.partners.pop(i)
        gone = self.members.pop(i)
        self.partners = R.fill_partners(self.roles, self.classes, self.members, self.partners)   # re-home Escorts
        return gone

    def cycle_class(self, i):
        self.classes[i] = CLASSES[(CLASSES.index(self.classes[i])+1) % len(CLASSES)]
        c = self.by_id.get(self.members[i])
        if c: self.message = f'{c.name}: {self.classes[i]} (fit {fit(c, self.classes[i]):.0f}; best fit {best_fit(c)}). Save to keep.'

    def cycle_role(self, i):
        self.roles[i] = R.ROLES[(R.ROLES.index(self.roles[i])+1) % len(R.ROLES)]
        self.partners = R.fill_partners(self.roles, self.classes, self.members, self.partners)
        c = self.by_id.get(self.members[i])
        self.message = f'{c.name if c else self.members[i]}: {self.roles[i]}. {R.NOTES[self.roles[i]]}'
        if self.roles[i] == 'Escort': self.message += self.guards(i)

    def guards(self, i):
        partner = self.by_id.get(self.partners[i]) if self.partners[i] else None
        return f' Guards {partner.name}.' if partner else ' Needs another player to guard.'

    def cycle_partner(self, i):
        """v0.29: right-click an Escort's role chip to pick the next teammate it guards."""
        if self.roles[i] != 'Escort':
            self.message = 'Right-click works on an Escort: it picks the teammate the Escort guards.'
            return
        others = [j for j in range(len(self.members)) if j != i]
        if not others: return
        now = self.members.index(self.partners[i]) if self.partners[i] in self.members else i
        j = next((j for j in others if j > now), others[0])
        self.partners[i] = self.members[j]
        c = self.by_id.get(self.members[i])
        self.message = f'{c.name if c else self.members[i]} (Escort).'+self.guards(i)+' Save to keep.'

    def auto_roles(self):
        if not self.members:
            self.message = 'Pick players first; Auto roles suggests a role for each from its class.'
            return
        suggestion = R.auto_roles(self.classes)
        self.roles = suggestion[:len(self.members)]
        self.partners = R.fill_partners(self.roles, self.classes, self.members)
        self.message = 'Suggested roles from the classes: '+' / '.join(self.roles)+'. Change any, then save.'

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
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 3 and mouse is not None and not self.color_open:
            for i in range(len(self.members)):
                if role_chip(i).collidepoint(mouse):
                    self.inspected = self.members[i]
                    self.cycle_partner(i)
            return
        if event.type != pg.MOUSEBUTTONDOWN or event.button != 1 or mouse is None: return
        if self.color_open:
            # The kit picker is open: a click inside picks colour, trim or pattern and keeps it open;
            # a click outside closes it.
            if KIT_BOX.collidepoint(mouse): self.pick_kit(mouse)
            else: self.color_open = False
            return
        if self.color_button.collidepoint(mouse):
            self.color_open = True
            return
        for i, (key, _, _) in enumerate(COLUMNS):
            if header_rect(i).collidepoint(mouse):
                if self.sort == key: self.sort_desc = not self.sort_desc
                else: self.sort, self.sort_desc = key, key not in ('name', 'id')
                self.scroll = 0
                return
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
            if role_chip(i).collidepoint(mouse):
                self.inspected = self.members[i]
                self.cycle_role(i)
                break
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
                self.team_id, self.name, self.members, self.classes, self.roles, self.partners = None, '', [], [], [], []
                self.color = self.trim = self.pattern = None
                self.focus = 'name'
                self.message = 'New preset. Pick five competitors and enter a unique team name.'
            elif action == 'clear': self.members, self.classes, self.roles, self.partners = [], [], [], []
            elif action == 'auto_roles': self.auto_roles()
            elif action == 'save':
                self.select(self.store.save(self.name, self.members, self.team_id, self.classes, self.draft_color(),
                                            self.draft_trim(), self.draft_pattern(),
                                            self.roles if len(self.roles) == 5 else None,
                                            self.partners if len(self.partners) == 5 else None))
                self.message = 'Saved. Assign this preset to the left or right side below.'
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
        ink, muted = T.INK, T.MUTED
        mine = T.color_of(self.draft_color())
        def text(value, pos, size=14, color=ink, family='mono', anchor='topleft'):
            return canvas.text(value, pos, size, color, family, anchor)
        text('Build a team', (56, 70), 32, ink, 'head')
        text('Five active players per preset. Click competitors to add or remove; click a column to sort.', (56, 113), 16, muted)
        text('SAVED PRESETS / wheel to scroll', (56, 145), 12, muted, 'head')
        text('SEARCH COMPETITORS / name or ID', (318, 145), 12, muted, 'head')
        text('TEAM NAME', (994, 145), 12, muted, 'head')
        text('KIT', (1258, 145), 12, muted, 'head')
        for rect, value, focus, placeholder in ((self.search_box, self.query, 'search', 'Search all competitors...'),
                                                 (self.name_box, self.name, 'name', 'Name your team...')):
            canvas.input(rect, value, placeholder, self.focus == focus)
        # Colour button: swatch, name and a caret.
        r = self.color_button
        hot = canvas.hover(r) or self.color_open
        canvas.rect(T.HOVER if hot else T.RAISED, r, border_radius=T.RADIUS)
        canvas.rect(mine if hot else T.BORDER, r, 1, border_radius=T.RADIUS)
        trim = T.trim_rgb(self.draft_trim()) or T.mix(mine, (12, 18, 30), .62)
        canvas.circle(trim, (r.x+18, r.centery), 10)
        canvas.circle(mine, (r.x+18, r.centery), 7)
        text(self.draft_color(), (r.x+32, r.centery), 14, ink, 'head', 'midleft')
        d = 1 if not self.color_open else -1
        canvas.polygon(mine, [(r.right-17, r.centery-2*d), (r.right-9, r.centery-2*d), (r.right-13, r.centery+3*d)])
        for i, team in enumerate(self.saved()[self.saved_scroll:self.saved_scroll+15]):
            rect = pg.Rect(56, 220+i*30, 236, 28)
            canvas.button(rect, '   '+team['name'][:23], active=team['id'] == self.team_id, size=14)
            dot = T.color_of(team['color']) if team.get('color') else T.FAINT
            ring = T.trim_rgb(team.get('trim'))
            if ring and team.get('color'): canvas.circle(ring, (rect.x+16, rect.centery), 7)
            canvas.circle(dot, (rect.x+16, rect.centery), 5)
        if not self.store.teams: text('No saved presets yet.', (64, 232), 14, muted)
        canvas.panel((310, 216, 666, 470), radius=8)
        for i, (key, label, x) in enumerate(COLUMNS):
            hr = header_rect(i)
            active = self.sort == key
            if canvas.hover(hr): canvas.rect(T.HOVER, hr.inflate(0, -4), border_radius=5)
            w = text(label, (x, 225), 13, T.ACCENT if active else muted, 'head')
            if active:
                d = 1 if self.sort_desc else -1
                cx = x+w+7
                canvas.polygon(T.ACCENT, [(cx-3, 232-2*d), (cx+3, 232-2*d), (cx, 232+2*d)])
        candidates = self.filtered()
        for i, c in enumerate(candidates[self.scroll:self.scroll+18]):
            y = 252+i*24
            row = pg.Rect(318, y, 650, 23)
            chosen = c.character_id in self.members
            if chosen:
                canvas.rect(T.mix(T.SURFACE, mine, .18), row, border_radius=5)
                canvas.rect(mine, (row.x, row.y+4, 3, row.h-8), border_radius=1)
            elif canvas.hover(row):
                canvas.rect(T.HOVER, row, border_radius=5)
            elif i % 2:
                canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), row, border_radius=5)
            text(c.name[:21], (330, y+4), 14, ink)
            # Ratings on a soft shaded bar behind each number (1-99 potentials).
            for attr, x in (('aim', 520), ('grip', 562), ('launch', 604), ('judgment', 646), ('aggression', 696)):
                value = c.ratings[attr]
                canvas.rect(T.mix(T.SURFACE, T.ACCENT, .20 if value >= 70 else .09),
                            (x-4, y+3, max(2, 36*value/99), 17), border_radius=4)
                text(f'{value:.0f}', (x, y+3), 14, ink if value >= 70 else muted)
            # Class fit: the best fit is shown in its class colour, the others muted.
            best = best_fit(c)
            for cls, x in (('Assault', 752), ('Healer', 794), ('Tank', 840)):
                text(f'{fit(c, cls):.0f}', (x, y+3), 14, CLASS_COLORS[cls] if cls == best else T.FAINT)
            text(c.character_id, (892, y+5), 12, T.FAINT)
        if not candidates: text('No competitors match your search.', (330, 270), 14, muted)
        text(f'LINEUP {len(self.members)}/5', (994, 226), 14, mine, 'head')
        text('click role / class to change', (1096, 228), 12, muted, 'head')
        for i, cid in enumerate(self.members):
            c = self.by_id.get(cid)
            card = pg.Rect(994, 250+i*32, 390, 30)
            canvas.rect(T.HOVER if canvas.hover(card) else T.RAISED, card, border_radius=6)
            canvas.rect(T.BORDER, card, 1, border_radius=6)
            canvas.rect(mine, (card.x+1, card.y+6, 3, card.h-12), border_radius=1)
            text(f'{i+1}  '+(c.name if c else 'MISSING: '+cid)[:14], (1006, card.centery), 14, ink, 'head', 'midleft')
            role = self.roles[i]
            label = role
            if role == 'Escort' and self.partners[i] in self.members:
                label = f'Escort {self.members.index(self.partners[i])+1}'     # guards that lineup slot
            canvas.chip(role_chip(i), label, R.COLORS[role] if role != 'Free' else T.FAINT, size=11)
            cls = self.classes[i]
            chip = class_chip(i)
            canvas.chip(chip, f'{cls} {fit(c, cls):.0f}' if c else cls, CLASS_COLORS[cls], size=11)
            text('x', (1362, card.centery), 14, T.DANGER, 'head', 'midleft')
        for i in range(len(self.members), 5):
            card = pg.Rect(994, 250+i*32, 390, 30)
            canvas.rect(T.BORDER, card, 1, border_radius=6)
            text(f'{i+1}  empty slot', (1006, card.centery), 13, T.FAINT, 'head', 'midleft')
        notes = (R.warnings(self.roles, self.classes, R.partner_slots(self.roles, self.partners, self.members))
                 if len(self.members) == 5 else [])
        for i, note in enumerate(notes[:2]):
            text(('! ' if i == 0 else '  ')+note[:64], (994, 413+i*14), 11, T.AMBER, 'head')
        selected = [self.by_id[cid] for cid in self.members if cid in self.by_id]
        text('AVERAGE RATINGS / potentials 1–99', (994, 500), 13, muted, 'head')
        for i, attr in enumerate(('aim', 'grip', 'launch', 'judgment', 'mobility', 'handling', 'durability', 'aggression')):
            avg = sum(c.ratings[attr] for c in selected)/len(selected) if selected else None
            bx, by = 994+(i % 2)*200, 524+i//2*22
            text(attr.title(), (bx, by), 13, muted, 'head')
            canvas.bar((bx+82, by+7, 76, 5), (avg or 0)/99, mine, T.PRESSED)
            text(f'{avg:.0f}' if avg is not None else '--', (bx+190, by), 14, ink, 'mono', 'topright')
        if self.inspected in self.by_id:
            c = self.by_id[self.inspected]
            rows = [r for r in self.history if r['character_id'] == c.character_id]
            m = metrics(rows)
            rate = f'{m["hit_rate"]:.1f}%' if m['hit_rate'] is not None else '--'
            text(c.name[:30]+f'  / best fit {best_fit(c)}', (994, 625), 14, ink, 'head')
            kpm = f'{m["kills_min"]:.2f}' if m['kills_min'] is not None else '--'
            dpm = f'{m["damage_min"]:.0f}' if m['damage_min'] is not None else '--'
            text(f'Career: {m["runs"]} matches / Hit {rate} / Kills/min {kpm} / Dmg/min {dpm} (completed AI)', (994, 649), 12, muted)
            text('Fit  '+'   '.join(f'{cls} {fit(c, cls):.0f}' for cls in CLASSES)+'  (advisory)', (994, 673), 12,
                 CLASS_COLORS[best_fit(c)])
        labels = dict(new='New preset', save='Save team', clear='Clear lineup', cyan='Assign to left side',
                      coral='Assign to right side', random_cyan='Random left', random_coral='Random right',
                      history='Selected team statistics', back='Back to menu', apply='Apply matchup / reset round',
                      random_classes='Random-side classes: '+RANDOM_MODE_LABELS[self.store.random_classes],
                      auto_roles='Auto roles')
        variants = dict(save='primary', apply='primary', clear='danger')
        for action, rect in self.buttons.items():
            canvas.button(rect, labels[action], variants.get(action, 'normal'), size=14)
        choices = [self.store.get(tid) for tid in self.store.assignments]
        colors = [T.color_of(n) for n in T.match_colors(choices)]
        x = 56+text('NEXT MATCH', (56, 754), 13, muted, 'head')+16
        x += text(choices[0]['name'] if choices[0] else 'Random draft', (x, 753), 15, colors[0], 'head')+14
        x += text('vs', (x, 754), 13, muted, 'head')+14
        text(choices[1]['name'] if choices[1] else 'Random draft', (x, 753), 15, colors[1], 'head')
        text(self.message[:105], (310, 804), 12, T.AMBER)
        if self.color_open: self.draw_kit(canvas, text)

    def draw_kit(self, canvas, text):
        """The kit picker: preview on the left, colour / trim / helmet pattern on the right."""
        ink, muted = T.INK, T.MUTED
        box = KIT_BOX
        canvas.rect(T.SHADOW, box.move(0, 6), border_radius=12)
        canvas.panel(box, color=T.BG_TOP, border=T.BORDER_HI, radius=12)
        kit, mine = self.draft_kit(), T.color_of(self.draft_color())
        # Preview: Assault, Healer and Tank at 3x, then at true match size.
        text('PREVIEW', (716, 218), 11, muted, 'head')
        canvas.rect(T.mix(T.BG, T.SURFACE, .5), (712, 238, 186, 260), border_radius=8)
        for j, cls in enumerate(('Assault', 'Healer', 'Tank')):
            for scale, pos in ((3, (745+j*60, 350)), (1, (775+j*30, 452))):
                art.draw(canvas.surface, canvas.at(pos), -90, canvas.scale*scale, cls, kit, 'drifting',
                         class_color=CLASS_COLORS[cls])
        text('true size', (805, 474), 10, T.FAINT, 'head', 'midtop')
        # Colour.
        taken = self.colors_taken()
        text('TEAM COLOUR  /  dot: used by another team', (916, 216), 11, muted, 'head')
        for i, (name, rgb) in enumerate(T.PALETTE):
            sr = swatch_rect(i)
            chosen, hot = name == self.draft_color(), canvas.hover(sr)
            canvas.rect(T.mix(T.RAISED, rgb, .22 if hot or chosen else .08), sr, border_radius=6)
            canvas.rect(rgb if hot or chosen else T.BORDER, sr, 2 if chosen else 1, border_radius=6)
            canvas.circle(rgb, (sr.x+14, sr.centery), 7)
            text(name, (sr.x+27, sr.centery), 12, ink if hot or chosen else muted, 'head', 'midleft')
            if name in taken: canvas.circle(T.MUTED, (sr.right-8, sr.y+8), 3)
        # Trim.
        text('TRIM  /  helmet pattern and back of the shoulders', (916, 306), 11, muted, 'head')
        for i, (name, rgb) in enumerate(T.TRIMS):
            tr = trim_rect(i)
            swatch = rgb or T.mix(mine, (12, 18, 30), .62)
            off = T.trim_clash(self.draft_color(), name)
            chosen, hot = name == self.draft_trim(), canvas.hover(tr) and not off
            canvas.rect(T.mix(T.RAISED, swatch, .2) if hot or chosen else T.RAISED, tr, border_radius=6)
            canvas.rect(T.INK if chosen else (T.BORDER_HI if hot else T.BORDER), tr, 2 if chosen else 1, border_radius=6)
            canvas.circle(T.BORDER_HI, (tr.x+12, tr.centery), 7)
            canvas.circle(swatch, (tr.x+12, tr.centery), 6)
            text(name, (tr.x+22, tr.centery), 10, T.FAINT if off else (ink if hot or chosen else muted), 'head', 'midleft')
            if off: canvas.line(T.FAINT, (tr.x+5, tr.centery), (tr.right-5, tr.centery))
        # Helmet pattern: each chip shows the helmet in this kit.
        text('HELMET PATTERN', (916, 388), 11, muted, 'head')
        for i, name in enumerate(T.PATTERNS):
            pr = pattern_rect(i)
            chosen, hot = name == self.draft_pattern(), canvas.hover(pr)
            canvas.rect(T.HOVER if hot or chosen else T.RAISED, pr, border_radius=7)
            canvas.rect(T.INK if chosen else T.BORDER, pr, 2 if chosen else 1, border_radius=7)
            art.draw(canvas.surface, canvas.at((pr.centerx, pr.y+36)), -90, canvas.scale*1.8, 'Assault',
                     dict(kit, pattern=name), 'drifting')
            text(name, (pr.centerx, pr.bottom-9), 11, ink if hot or chosen else muted, 'head', 'center')
        text('Click outside to close. Save team to keep the kit.', (916, 488), 11, T.FAINT, 'head')
