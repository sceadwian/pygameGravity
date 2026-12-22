"""Tournament screens (v0.23): setup (pick teams, format, arenas) and the hub (league table,
fixtures, next match, final, champion). Matches are watched in the arena or simulated here a slice
per frame, so the window stays responsive."""
import time
import pygame as pg
import theme as T
from arena_maps import MAPS
from fighter_classes import SHORT as CLASS_SHORT, COLORS as CLASS_COLORS
from teams import preset_classes
from tournament import Tournament, check_entrants, schedule, MIN_TEAMS, MAX_TEAMS
from match_series import Series, THREE, SINGLE
from core_mode import ELIMINATION, CORE
from match_report_ui import ReportView
from league_stats_ui import StatsView

DEFAULT_ARENAS = [i for i in range(len(MAPS)) if i != 4]   # Expanse is double size and slow: off by default


class TournamentScreen:
    def __init__(self, path, store):
        self.path, self.store = path, store
        self.message = ''
        try:
            self.t = Tournament.load(path)
        except (OSError, ValueError, KeyError) as exc:
            self.t = None
            self.message = f'Saved tournament could not be read ({exc}); starting fresh will replace it.'
        self.picked = []
        self.double = False
        self.match_format = SINGLE   # v0.34: single rounds or three-round matches
        self.match_mode = ELIMINATION   # v0.35: Elimination or Core
        self.arenas = list(DEFAULT_ARENAS)
        self.team_scroll = self.fixture_scroll = 0
        self.queue = []          # fixture indices waiting to be simulated
        self.sim = None          # (index, Series, World) being simulated
        self.confirm_abandon = False
        self.on_simulated = None  # callback(world, run_name) set by main to save career history
        self.report_view = None   # v0.36: a played fixture's match report while open
        self.show_stats = False   # v0.66: the stats page instead of the hub
        self.stats_view = StatsView(('players', 'teams', 'leaders'), club_word='Team')
        self.stats_button = pg.Rect(900, 780, 236, 40)
        # Setup layout.
        self.team_rows = [pg.Rect(72, 204+i*36, 408, 32) for i in range(14)]
        self.format_buttons = {False: pg.Rect(536, 204, 188, 40), True: pg.Rect(736, 204, 188, 40)}
        self.round_buttons = {SINGLE: pg.Rect(536, 254, 188, 40), THREE: pg.Rect(736, 254, 188, 40)}
        self.mode_buttons = {ELIMINATION: pg.Rect(536, 304, 188, 40), CORE: pg.Rect(736, 304, 188, 40)}
        self.arena_chips = [pg.Rect(536+(i % 2)*196, 450+(i//2)*38, 188, 32) for i in range(len(MAPS))]
        self.start_button = pg.Rect(964, 600, 420, 48)
        self.back = pg.Rect(56, 780, 236, 40)
        # Hub layout.
        self.watch = pg.Rect(72, 664, 190, 38)
        self.simulate = pg.Rect(274, 664, 190, 38)
        self.simulate_rest = pg.Rect(476, 664, 204, 38)
        self.abandon = pg.Rect(1148, 780, 236, 40)
        self.new_button = pg.Rect(72, 664, 260, 38)

    # --- state ---------------------------------------------------------------
    def save(self):
        try:
            self.t.save(self.path)
        except OSError as exc:
            self.message = f'Tournament could not be saved: {exc}'

    def saved_teams(self):
        return sorted(self.store.teams, key=lambda t: t['name'].casefold())

    def entrants(self):
        return [self.store.get(tid) for tid in self.picked if self.store.get(tid)]

    def busy(self):
        return self.sim is not None or bool(self.queue)

    def next_index(self):
        if self.t is None: return None
        before = len(self.t.fixtures)
        index = self.t.next_index()
        if len(self.t.fixtures) != before or (index is None and self.t.finished()): self.save()
        return index

    def stage_label(self, index):
        fx = self.t.fixtures[index]
        if fx['stage'] == 'final':
            return 'FINAL'+(f' / replay {fx["replay"]}' if fx.get('replay') else '')
        league = [i for i, f in enumerate(self.t.fixtures) if f['stage'] == 'league']
        return f'League match {league.index(index)+1} of {len(league)}'

    def recorded(self, index, world, series=None):
        """A finished match from either path (watched or simulated)."""
        if self.t is None or index >= len(self.t.fixtures): return False
        fresh = self.t.record(index, world, series)
        if fresh:
            self.save()
            self.next_index()
        return fresh

    def make_series(self, index):
        fx = self.t.fixtures[index]
        return Series(self.t.format, fx['seed'], fx['arena'], [self.t.team(fx['left']), self.t.team(fx['right'])],
                      self.t.mode)

    def make_world(self, index, settings, series=None):
        """The next round's world. Simulated three-round matches keep their starters (no substitutions)."""
        from simulation import World
        series = series or self.make_series(index)
        seed, teams, draft_seed = series.world_args()
        world = World(seed, settings, series.map_index, teams, draft_seed=draft_seed, mode=series.mode)
        world.series = series.info()
        return world

    def tick(self, settings, budget=.025):
        """Simulate queued fixtures for about `budget` seconds of real time."""
        if not self.busy(): return
        end = time.perf_counter()+budget
        while time.perf_counter() < end:
            if self.sim is None:
                if not self.queue: return
                index = self.queue.pop(0)
                if self.t.fixtures[index]['result'] is not None: continue
                series = self.make_series(index)
                self.sim = (index, series, self.make_world(index, settings, series))
            index, series, world = self.sim
            for _ in range(60):
                world.step()
                if world.round_over: break
            if world.round_over:
                series.record(world)
                run = f'tournament-{self.t.data["id"][:8]}-{index+1}'+(f'-r{len(series.rounds)}' if series.format == THREE else '')
                if self.on_simulated: self.on_simulated(world, run)
                if not series.over():
                    self.sim = (index, series, self.make_world(index, settings, series))
                    continue
                self.sim = None
                self.recorded(index, world, series)

    # --- input ---------------------------------------------------------------
    def handle(self, event, mouse=None):
        if self.report_view is not None:
            if event.type == pg.KEYDOWN and self.report_view.key(event.key) == 'close': self.report_view = None
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and mouse is not None:
                if self.report_view.click(mouse) == 'close': self.report_view = None
            return None
        if self.show_stats and self.t is not None:      # v0.66
            if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE: self.show_stats = False
            elif event.type == pg.MOUSEWHEEL: self.stats_view.wheel(event.y)
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and mouse is not None:
                if self.back.collidepoint(mouse) or self.stats_button.collidepoint(mouse): self.show_stats = False
                else: self.stats_view.handle(mouse)
            return None
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE: return 'tournament_back', None
        if event.type == pg.MOUSEWHEEL:
            if self.t is None:
                self.team_scroll = max(0, min(max(0, len(self.saved_teams())-14), self.team_scroll-event.y))
            else:
                self.fixture_scroll = max(0, min(max(0, len(self.t.fixtures)-20), self.fixture_scroll-event.y*2))
        if event.type != pg.MOUSEBUTTONDOWN or event.button != 1 or mouse is None: return None
        if self.back.collidepoint(mouse): return 'tournament_back', None
        if self.t is None: return self.handle_setup(mouse)
        return self.handle_hub(mouse)

    def handle_setup(self, mouse):
        teams = self.saved_teams()
        for i, rect in enumerate(self.team_rows):
            k = self.team_scroll+i
            if k < len(teams) and rect.collidepoint(mouse):
                tid = teams[k]['id']
                if tid in self.picked: self.picked.remove(tid)
                elif len(self.picked) < MAX_TEAMS: self.picked.append(tid)
                else: self.message = f'At most {MAX_TEAMS} teams.'
        for double, rect in self.format_buttons.items():
            if rect.collidepoint(mouse): self.double = double
        for fmt, rect in self.round_buttons.items():
            if rect.collidepoint(mouse): self.match_format = fmt
        for mode, rect in self.mode_buttons.items():
            if rect.collidepoint(mouse): self.match_mode = mode
        for i, rect in enumerate(self.arena_chips):
            if rect.collidepoint(mouse):
                if i in self.arenas:
                    if len(self.arenas) > 1: self.arenas.remove(i)
                else: self.arenas = sorted(self.arenas+[i])
        if self.start_button.collidepoint(mouse):
            return 'tournament_start', None
        return None

    def start(self, seed):
        entrants = self.entrants()
        try:
            self.t = Tournament.create(f'Tournament / {len(entrants)} teams', entrants, self.arenas, seed, self.double,
                                       self.match_format, self.match_mode)
        except ValueError as exc:
            self.message = str(exc)
            return False
        self.save()
        self.fixture_scroll = 0
        self.message = 'Tournament started. Watch a match in the arena or let it simulate.'
        return True

    def fixture_rows(self):
        """(fixture index, row rect) of the fixtures on screen."""
        return [(i, pg.Rect(732, 186+row*28, 640, 26)) for row, i in
                enumerate(range(self.fixture_scroll, min(len(self.t.fixtures), self.fixture_scroll+20)))]

    def open_report(self, index):
        res = self.t.fixtures[index]['result']
        if res is None: return
        report = res.get('report')
        if report is None:
            self.message = 'No report for this match: it was played before v0.36.'
            return
        colors = [T.color_of(self.t.team(tid).get('color') or 'Cyan') for tid in (self.t.fixtures[index]['left'],
                                                                                  self.t.fixtures[index]['right'])]
        self.report_view = ReportView(report, colors)

    def handle_hub(self, mouse):
        if self.stats_button.collidepoint(mouse):          # v0.66
            self.show_stats = True
            return None
        for i, rect in self.fixture_rows():
            if rect.collidepoint(mouse) and self.t.fixtures[i]['result'] is not None:
                self.open_report(i)
                return None
        if self.abandon.collidepoint(mouse) and not self.t.finished():
            if self.confirm_abandon:
                self.reset()
                self.message = 'Tournament abandoned.'
            else:
                self.confirm_abandon = True
            return None
        self.confirm_abandon = False
        if self.t.finished():
            if self.new_button.collidepoint(mouse): self.reset()
            return None
        index = self.next_index()
        if index is None or self.busy(): return None
        if self.watch.collidepoint(mouse): return 'tournament_watch', index
        if self.simulate.collidepoint(mouse): self.queue = [index]
        if self.simulate_rest.collidepoint(mouse):
            self.queue = [i for i, fx in enumerate(self.t.fixtures) if fx['result'] is None and fx['stage'] == 'league'] or [index]
        return None

    def reset(self):
        self.t, self.queue, self.sim, self.confirm_abandon = None, [], None, False
        self.report_view, self.show_stats = None, False
        try:
            if self.path.exists(): self.path.unlink()
        except OSError as exc:
            self.message = f'Old tournament file could not be removed: {exc}'

    # --- drawing -------------------------------------------------------------
    def draw(self, canvas, world):
        canvas.text('Tournament', (56, 70), 32, T.INK, 'head')
        if self.t is None: self.draw_setup(canvas)
        elif self.show_stats: self.draw_stats(canvas)
        else: self.draw_hub(canvas)
        if self.t is not None:
            canvas.button(self.stats_button, 'Back to fixtures' if self.show_stats else 'Stats', size=15, align='center')
        canvas.button(self.back, 'Back' if self.show_stats and self.t is not None else 'Back to menu', size=15)
        if self.message: canvas.text(self.message[:110], (310, 800), 12, T.AMBER, 'mono', 'midleft')
        if self.report_view is not None and self.t is not None: self.report_view.draw(canvas, (56, 130, 1328, 640))

    def stats_rows(self):
        """(players, teams) rows for the stats view (v0.66)."""
        t = self.t
        names = {c.character_id: c.name for c in self.store.roster}
        colors = {tid: T.color_of(team.get('color') or 'Cyan') for tid, team in t.data['teams'].items()}
        players = [dict(id=cid, name=names.get(cid, cid), club=line['team'], club_name=t.name_of(line['team']),
                        color=colors.get(line['team'], T.MUTED), t=line, mine=False)
                   for cid, line in t.player_totals().items()]
        teams = [dict(id=tid, name=t.name_of(tid), color=colors.get(tid, T.MUTED), t=line, mine=False)
                 for tid, line in t.team_totals().items()]
        return players, teams

    def draw_stats(self, canvas):
        key = sum(fx['result'] is not None for fx in self.t.fixtures)
        if getattr(self, '_stats_key', None) != (id(self.t), key):
            self._stats_key = (id(self.t), key)
            missing = self.t.missing_stats()
            self.stats_view.set_data(*self.stats_rows(), note=f'{missing} earlier matches have team totals only' if missing else '')
        self.stats_view.draw(canvas)

    def draw_setup(self, canvas):
        text = canvas.text
        text('Pick 3 to 8 saved teams. Everyone plays everyone in a league; the top two meet in a final.', (56, 113), 16, T.MUTED)
        teams = self.saved_teams()
        canvas.panel((56, 160, 440, 600), title=f'Teams  /  {len(self.picked)} picked')
        for i, rect in enumerate(self.team_rows):
            k = self.team_scroll+i
            if k >= len(teams): break
            team = teams[k]
            on = team['id'] in self.picked
            hot = canvas.hover(rect)
            canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if hot else T.RAISED), rect, border_radius=6)
            canvas.rect(T.ACCENT if on else T.BORDER, rect, 1, border_radius=6)
            box = pg.Rect(rect.x+10, rect.centery-7, 14, 14)
            canvas.rect(T.ACCENT if on else T.PRESSED, box, border_radius=3)
            canvas.rect(T.ACCENT if on else T.BORDER_HI, box, 1, border_radius=3)
            if on: canvas.lines(T.DARK_INK, False, [(box.x+3, box.centery), (box.x+6, box.bottom-4), (box.right-3, box.y+3)], 2)
            canvas.circle(T.color_of(team.get('color') or 'Cyan'), (rect.x+40, rect.centery), 6)
            text(team['name'][:22], (rect.x+54, rect.centery), 14, T.INK, 'head', 'midleft')
            x = rect.right-10
            for cls in reversed(preset_classes(team)):
                x -= 16
                text(CLASS_SHORT[cls], (x+6, rect.centery), 11, CLASS_COLORS[cls], 'head', 'center')
        if not teams: text('No saved teams yet: build some in Teams & presets.', (72, 210), 13, T.MUTED, 'head')
        canvas.panel((520, 160, 420, 210), title='Format')
        canvas.button(self.format_buttons[False], 'Single league', active=not self.double, size=14, align='center')
        canvas.button(self.format_buttons[True], 'Double league', active=self.double, size=14, align='center')
        canvas.button(self.round_buttons[SINGLE], 'Single rounds', active=self.match_format == SINGLE, size=14, align='center')
        canvas.button(self.round_buttons[THREE], 'Three rounds', active=self.match_format == THREE, size=14, align='center')
        canvas.button(self.mode_buttons[ELIMINATION], 'Elimination', active=self.match_mode == ELIMINATION, size=14, align='center')
        canvas.button(self.mode_buttons[CORE], 'Core', active=self.match_mode == CORE, size=14, align='center')
        text('Double: every pair meets twice, sides swapped.', (536, 350), 11, T.MUTED, 'head')
        canvas.panel((520, 394, 420, 260), title=f'Arenas  /  rotate, one per match ({len(self.arenas)} on)')
        for i, rect in enumerate(self.arena_chips):
            on = i in self.arenas
            canvas.button(rect, f'{i+1:02}  {MAPS[i][0]}', active=on, size=13)
        n = len(self.picked)
        matches = len(schedule(range(n), self.double)) if n >= 2 else 0
        canvas.panel((964, 160, 420, 420), title='Preview')
        y = 200
        three = self.match_format == THREE
        lines = [(f'{n} teams  /  {matches} league matches + final', T.INK),
                 ('Win 3 points, draw 1, loss 0.', T.MUTED)]
        if self.match_mode == CORE:
            lines += [('Core: the zone opens at 30 s; 25 s of', T.MUTED),
                      ('sole control wins a round.', T.MUTED)]
        if three:
            lines += [('Each match is three rounds: the round', T.MUTED),
                      ('winner scores its survivors.', T.MUTED),
                      ('Ties: point difference, damage', T.MUTED)]
        else:
            lines += [('Ties: survivor difference, damage', T.MUTED)]
        lines += [('difference, then head to head.', T.MUTED),
                  ('A drawn final is replayed (up to 3).', T.MUTED),
                  ('Orders start Balanced in every match;', T.MUTED),
                  ('change them live with the tactics pills.', T.MUTED)]
        if three: lines += [('Simulated matches keep their starters.', T.MUTED)]
        for line, color in lines:
            text(line, (984, y), 13, color, 'head')
            y += 24
        problems = check_entrants(self.entrants()) if n else [f'Pick {MIN_TEAMS} to {MAX_TEAMS} teams.']
        for p in problems[:5]:
            for chunk in [p[i:i+48] for i in range(0, len(p), 48)][:2]:
                text(chunk, (984, y+10), 12, T.AMBER, 'head')
                y += 18
        canvas.button(self.start_button, 'Start tournament', 'primary', size=17, align='center', enabled=not problems)

    def draw_hub(self, canvas):
        text = canvas.text
        t = self.t
        played, total = t.progress()
        index = self.next_index()
        status = ('Champion decided' if t.finished() else
                  (f'League  {played}/{total} played' if not t.league_done() else 'Final'))
        text(f'{t.data["name"]}   /   {status}', (56, 113), 16, T.MUTED)
        colors = {tid: T.color_of(team.get('color') or 'Cyan') for tid, team in t.data['teams'].items()}
        # League table.
        canvas.panel((56, 150, 640, 420), title='League table')
        cols = (('#', 72, 'topleft'), ('Team', 104, 'topleft'), ('P', 400, 'topright'), ('W', 440, 'topright'),
                ('D', 480, 'topright'), ('L', 520, 'topright'), ('PD' if t.format == THREE else 'SD', 572, 'topright'),
                ('Pts', 672, 'topright'))
        for label, x, anchor in cols: text(label, (x, 186), 12, T.MUTED, 'head', anchor)
        for i, row in enumerate(t.table()):
            y = 212+i*42
            r = pg.Rect(64, y-6, 624, 38)
            top = i < 2
            canvas.rect(T.mix(T.RAISED, T.ACCENT, .10) if top else T.RAISED, r, border_radius=6)
            canvas.rect(colors[row['team']], (r.x+1, r.y+7, 4, r.h-14), border_radius=2)
            text(str(i+1), (72+6, y+4), 15, T.INK if top else T.MUTED, 'head')
            text(t.name_of(row['team'])[:24], (104, y+4), 16, colors[row['team']], 'head')
            if top and not t.finished(): canvas.chip((330, y+3, 56, 20), 'FINAL', T.ACCENT, size=10)
            for value, (_, x, anchor) in zip((row['played'], row['won'], row['drawn'], row['lost'],
                                               f'{row["sdiff"]:+d}', row['points']), cols[2:]):
                text(str(value), (x, y+5), 16 if anchor and x == 672 else 14,
                     T.INK if x == 672 else T.MUTED, 'mono', anchor)
        # Fixtures.
        canvas.panel((720, 150, 664, 610), title='Fixtures  /  wheel to scroll  /  click a result for its report')
        sim_index = self.sim[0] if self.sim else None
        for row, i in enumerate(range(self.fixture_scroll, min(len(t.fixtures), self.fixture_scroll+20))):
            fx = t.fixtures[i]
            y = 186+row*28
            r = pg.Rect(732, y, 640, 26)
            res = fx['result']
            if i == sim_index: canvas.rect(T.mix(T.RAISED, T.AMBER, .18), r, border_radius=5)
            elif i == index and not self.busy(): canvas.rect(T.ACCENT_SOFT, r, border_radius=5)
            elif row % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), r, border_radius=5)
            tag = 'F' if fx['stage'] == 'final' else str(i+1)
            text(tag, (744, r.centery), 12, T.ACCENT if fx['stage'] == 'final' else T.FAINT, 'head', 'midleft')
            mid = 1010
            for side, tid in enumerate((fx['left'], fx['right'])):
                won = res is not None and res['winner'] == tid
                color = colors[tid] if (res is None or won or res['winner'] is None) else T.dim(colors[tid], .55)
                text(t.name_of(tid)[:18], (mid-44 if side == 0 else mid+44, r.centery), 14, color, 'head',
                     'midright' if side == 0 else 'midleft')
            if res is not None:
                shown = res.get('points', res['survivors'])
                score = f'{shown[0]} : {shown[1]}'
                text(score, (mid, r.centery), 14, T.INK, 'mono', 'center')
            elif i == sim_index:
                done = (len(self.sim[1].rounds)+self.sim[2].time/120)/self.sim[1].total
                canvas.bar((mid-30, r.centery-2, 60, 4), done, T.AMBER, T.PRESSED)
            else:
                text('vs', (mid, r.centery), 12, T.FAINT, 'head', 'center')
            text(MAPS[fx['arena']][0][:12], (1364, r.centery), 11, T.FAINT, 'head', 'midright')
        # Next match / champion card.
        card = pg.Rect(56, 590, 640, 170)
        if t.finished():
            champ = t.data['champion']
            canvas.panel(card, color=T.mix(T.SURFACE, colors[champ], .10), border=colors[champ], radius=12)
            text('CHAMPION', (72, 606), 12, T.MUTED, 'head')
            text(t.name_of(champ), (72, 622), 30, colors[champ], 'head')
            canvas.button(self.new_button, 'New tournament', 'primary', size=15, align='center')
        elif index is not None:
            fx = t.fixtures[index]
            canvas.panel(card, title='Next  /  '+self.stage_label(index), radius=12,
                         border=T.ACCENT if fx['stage'] == 'final' else T.BORDER)
            x = 72+text(t.name_of(fx['left']), (72, 622), 22, colors[fx['left']], 'head')+14
            x += text('vs', (x, 628), 14, T.MUTED, 'head')+14
            text(t.name_of(fx['right']), (x, 622), 22, colors[fx['right']], 'head')
            rounds = '  /  three rounds, survivor points' if t.format == THREE else ''
            if t.mode == CORE: rounds = '  /  Core'+rounds
            text(f'{MAPS[fx["arena"]][0]}  /  seed {fx["seed"]}  /  left side first{rounds}', (72, 640+12), 12, T.MUTED, 'head')
            idle = not self.busy()
            canvas.button(self.watch, 'Watch in arena', 'primary', size=14, align='center', enabled=idle)
            canvas.button(self.simulate, 'Simulate match', size=14, align='center', enabled=idle)
            canvas.button(self.simulate_rest, 'Simulate final' if t.league_done() else 'Simulate rest of league',
                          size=13, align='center', enabled=idle)
            if self.busy():
                text(f'Simulating {len(self.queue)+1} match{"es" if self.queue else ""}...', (72, 718), 12, T.AMBER, 'head')
        if not t.finished():
            canvas.button(self.abandon, 'Click again to abandon' if self.confirm_abandon else 'Abandon tournament',
                          'danger', size=14, align='center')
