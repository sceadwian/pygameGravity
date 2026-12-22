"""Career screens (v0.50, step C1): saved careers and a new league, picking your club, the season hub (table,
matchday, your match) and your squad. The other clubs' matches play in background processes (career_runner)
while you watch yours; tick() collects them every frame.
v0.52 (C2): money on the hub, closing a season (prizes, contracts end) and the pre-season, the free-agent market
(you pick first; computer clubs sign when you start the season), contracts on the squad page.
v0.53 (C2b): player profiles (aptitudes, contracts, stats per season and for the career), opened by clicking a
player's name on the squad page, from the market, or from a club's page (click a club in the table).
v0.55 (C2d): training camps (a page opened from your squad) and scouts (other clubs' players show "?" until you buy
a report on the club page or a player's profile).
v0.56 (C3): transfers. The market has three tabs (Free agents, Transfer list, Your players); buying, selling and
releasing always ask for confirmation in a box first.
v0.57 (C4): growth. The pre-season lists how your players grew or declined; profiles show grown attributes in green
and the career's growth; every screen uses the career's (grown) players.
v0.58 (C5): injuries: a new-career setting (on by default); the squad page, your match panel and profiles show who
is injured, until when, and who plays instead.
v0.59 (C6): familiarity: the squad page shows each player's chemistry with the starters, the boost it gives them
(+n to their best partner's bond attribute) and the starting five's chemistry; profiles list a player's most
familiar partners with each pair's bond attribute."""
import textwrap
import pygame as pg
import theme as T
from arena_maps import MAPS
from fighter_classes import CLASSES, SHORT as CLASS_SHORT, COLORS as CLASS_COLORS, fit, best_fit
from match_series import SINGLE, THREE, LABELS as FORMAT_LABELS
from core_mode import ELIMINATION, CORE, LABELS as MODE_LABELS
import career as C
import chemistry
from career_runner import Runner
from roles import ROLES, auto_roles
import focus as F
from league_stats import empty_line
from league_stats_ui import StatsView
import awards as AW
import cup as CUP
import scouting as SC
import spotlight as SPOT
import season_news as NEWS
from portrait_manager import draw_portrait, fit_label, portrait_label


def class_balance(classes):
    """v0.65: a warning when the squad has no Tank or no Healer (measured: teams without both do much worse)."""
    missing = [cls for cls in ('Tank', 'Healer') if cls not in classes]
    return f'No {" and no ".join(missing)} in the squad: teams without both do clearly worse.' if missing else ''
from characters import WEIGHTS

# v0.55: the attributes a camp page lists (the 8 price attributes first) and what each one feeds.
CAMP_ORDER = C.PRICE_ATTRIBUTES+tuple(a for a in C.ATTRIBUTES if a not in C.PRICE_ATTRIBUTES)
CAMP_EFFECTS = {a: [name.replace('_fit', ' fit') for name, w in WEIGHTS.items() if a in w] for a in C.ATTRIBUTES}
CAMP_EFFECTS['charisma'] = ['income bonus']

ROW = 34
MARKET_ROWS = 14


def top_classes(character):
    """Classes by fit, best first (ties keep the class order), so a versatile player's second class shows too."""
    return sorted(CLASSES, key=lambda cls: -fit(character, cls))
SORTS = ('price', 'strength', 'charisma', 'name')


RACES = (None, 'human', 'elf', 'dwarf', 'mossfolk', 'other')      # v0.69: market race filter
_SPECIES = {}


def species_of(character_id):
    """The roster's species column (read once from both roster files): 'human', 'elf', ... ('other' if unknown)."""
    if not _SPECIES:
        import csv
        from characters import ROSTER_PATH, EXTRA_PATH
        for path in (ROSTER_PATH, EXTRA_PATH):
            try:
                with path.open(encoding='utf-8-sig', newline='') as f:
                    for row in csv.DictReader(f): _SPECIES[row['character_id']] = (row.get('species') or '').strip().casefold()
            except OSError:
                pass
    sp = _SPECIES.get(character_id, '')
    return sp if sp in RACES else 'other'


def money(value):
    """Credits as thousands: 7500 -> '7.5k', -12000 -> '-12k'."""
    k = value/1000
    return (f'{k:,.0f}' if abs(k-round(k)) < .05 else f'{k:,.1f}')+'k'


class CareerScreen:
    def __init__(self, folder, store, runner=None):
        self.folder, self.store = folder, store
        self.runner = runner or Runner()
        self.c = None                 # the open Career
        self.on_pool = None           # v1.6: callback(rows) set by main to save background matches' records
        self.page = 'saves'           # saves / pick / hub / squad / market / club / profile / camp / stats
        self.profile_id, self.profile_from, self.club_view = None, 'hub', None
        self.message = ''
        self.clubs, self.double, self.mode, self.format = 12, True, ELIMINATION, SINGLE
        self.tiers = 4                # v1.4: four leagues of 8 by default (v0.54-v1.3: two)
        self.injuries = True          # v0.58: injuries on by default
        self.start = 'drafted'        # v0.65: 'empty': every club starts with no players and builds its squad
        self.view_tier = None         # league shown in the hub table (None: your own)
        self.chosen = None            # club highlighted on the pick page
        self.selected = None          # squad slot picked for a swap
        self.market_sort, self.market_page, self.market_pick, self.market_seasons = 'price', 0, None, 1
        self.market_query, self.search_focus, self.market_class, self.market_race = '', False, None, None   # v0.69
        self.camp_pick, self.camp_attr = None, None     # v0.55: training camp page
        self.market_tab, self.list_pick, self.mine_pick = 'free', None, None     # v0.56: transfers
        self.confirm = None           # v0.56: dict(kind=buy/accept/release, player, buyer, seasons) while asking
        self.stats_view = StatsView(('squad', 'players', 'clubs', 'leaders'), profiles=True)     # v0.66
        self.cup_view = StatsView(('players', 'leaders'), profiles=True)                         # v0.68: cup stats
        self.cup_stats_on, self.cup_key = False, None
        self.stats_season, self.stats_key = None, None
        self.save_list = []
        self.refresh_saves()
        # Layout: saves page.
        self.save_rows = [pg.Rect(72, 184+i*44, 608, 38) for i in range(12)]
        self.delete_rects = [pg.Rect(r.right-78, r.y+5, 70, 28) for r in self.save_rows]      # v0.66
        self.tier_buttons = {n: pg.Rect(744+(n-1)*154, 196, 146, 38) for n in C.TIER_COUNTS}     # v1.4: 1-4 leagues
        self.count_buttons = {n: pg.Rect(744+i*124, 260, 116, 38) for i, n in enumerate(C.CLUB_COUNTS)}
        self.league_buttons = {False: pg.Rect(744, 324, 300, 38), True: pg.Rect(1056, 324, 300, 38)}
        self.mode_buttons = {ELIMINATION: pg.Rect(744, 388, 300, 38), CORE: pg.Rect(1056, 388, 300, 38)}
        self.format_buttons = {SINGLE: pg.Rect(744, 452, 300, 38), THREE: pg.Rect(1056, 452, 300, 38)}
        self.injury_buttons = {True: pg.Rect(744, 516, 300, 38), False: pg.Rect(1056, 516, 300, 38)}   # v0.58
        self.start_buttons = {'drafted': pg.Rect(744, 580, 300, 38), 'empty': pg.Rect(1056, 580, 300, 38)}   # v0.65
        self.create_button = pg.Rect(744, 712, 612, 40)
        # Pick page.
        self.manage_button = pg.Rect(964, 780, 420, 40)
        # Hub.
        self.watch = pg.Rect(796, 590, 140, 40)
        self.instant = pg.Rect(946, 590, 140, 40)
        self.squad_button = pg.Rect(1096, 590, 132, 40)
        self.market_button = pg.Rect(1238, 590, 130, 40)
        self.next_button = pg.Rect(780, 676, 604, 48)
        self.saves_button = pg.Rect(1188, 780, 196, 40)
        self.stats_button = pg.Rect(744, 780, 120, 40)             # v0.66: the stats page
        self.fame_button = pg.Rect(872, 780, 150, 40)              # v0.67: the Hall of Fame
        self.cup_button = pg.Rect(1030, 780, 150, 40)              # v0.68: the I Am'nt Cup
        self.report_button = pg.Rect(1238, 462, 130, 26)           # v0.69: the scouting report (Your match header)
        self.report_cells = []
        # v0.67: the awards ceremony (one card at a time) and the Hall of Fame page.
        self.award_card = pg.Rect(300, 146, 840, 540)
        self.award_next = pg.Rect(560, 700, 320, 46)
        self.award_skip = pg.Rect(892, 700, 150, 46)
        self.ceremony, self.award_i, self.fame_top, self.fame_cells = [], 0, 0, []
        self.fame_tab, self.fame_tab_button = 'seasons', pg.Rect(1180, 145, 196, 24)   # v0.69: Retired legends
        self.season_prev, self.season_next = pg.Rect(1112, 104, 36, 30), pg.Rect(1348, 104, 36, 30)
        # v1.5: the season news page (after the ceremony, and from the Hall of Fame).
        self.news_season, self.news_from, self.news_cells = None, 'hub', []
        self.news_button = pg.Rect(976, 145, 196, 24)
        self.news_done = pg.Rect(1064, 780, 320, 40)
        self.renewed_tab, self.left_tab = pg.Rect(982, 487, 110, 22), pg.Rect(1294, 487, 82, 22)     # v1.7
        self.news_renewed, self.news_left = None, False         # None: renewals show when nobody retired
        # Squad page.
        self.squad_rows = [pg.Rect(72, 186+i*56, 1296, 50) for i in range(C.SQUAD_MAX)]      # v1.2: 10 rows
        # Market.
        self.sort_buttons = {k: pg.Rect(540+i*92, 168, 86, 26) for i, k in enumerate(SORTS)}
        self.market_rows = [pg.Rect(66, 222+i*35, 840, 31) for i in range(MARKET_ROWS)]
        self.search_box = pg.Rect(72, 168, 200, 26)                 # v0.69: search and filters
        self.mclass_button = pg.Rect(280, 168, 124, 26)
        self.race_button = pg.Rect(410, 168, 124, 26)
        self.page_prev, self.page_next = pg.Rect(72, 722, 96, 28), pg.Rect(178, 722, 96, 28)
        self.length_buttons = {n: pg.Rect(948+i*106, 580, 98, 44) for i, n in enumerate(C.CONTRACT_SEASONS)}
        self.sign_button = pg.Rect(948, 686, 420, 46)
        self.draft_button = pg.Rect(948, 686, 236, 46)          # v0.65.2: the draft (empty-squads start)
        self.pass_button = pg.Rect(1192, 686, 84, 46)
        self.done_button = pg.Rect(1284, 686, 84, 46)
        self.profile_button = pg.Rect(1268, 166, 100, 30)
        # Portrait in the Story and contracts panel.
        self.portrait_rect = pg.Rect(528, 518, 112, 140)
        # Hub table rows (a click opens the club's page).
        self.table_rows = [pg.Rect(66, 196+k*ROW, 680, ROW-4) for k in range(16)]
        self.spot_rows = []                                       # v1.2: spotlight rows on show (id, rect)
        self.back = pg.Rect(56, 780, 236, 40)
        # v0.55 (C2d): Training camp (squad page) / Scout (club page), and the camp page.
        self.action_button = pg.Rect(1064, 780, 320, 40)
        self.auto_roles_button = pg.Rect(732, 780, 320, 40)     # v0.65: squad page, back to Auto roles
        self.focus_button = pg.Rect(400, 780, 320, 40)          # v1.13: squad page, focus-fire rule
        # v1.14: saved setups on the squad page, a Load and a Save button each.
        self.setup_load = [pg.Rect(372+i*272, 149, 194, 28) for i in range(C.SETUP_SLOTS)]
        self.setup_save = [pg.Rect(570+i*272, 149, 62, 28) for i in range(C.SETUP_SLOTS)]
        self.setup_sure, self.setup_note = None, ''        # the slot waiting for a second click, the last result
        self.profile_scout = pg.Rect(72, 300, 408, 40)
        self.camp_rows = [pg.Rect(72, 184+i*44, 488, 38) for i in range(C.SQUAD_MAX)]
        self.attr_buttons = {a: pg.Rect(608+(i//17)*388, 176+(i % 17)*26, 376, 23) for i, a in enumerate(CAMP_ORDER)}
        self.book_button = pg.Rect(904, 700, 464, 46)
        # v0.56 (C3): market tabs, your players' panel, the confirmation box.
        self.tab_buttons = {k: pg.Rect(300+i*206, 104, 198, 30) for i, k in enumerate(('free', 'list', 'mine'))}
        self.pct_buttons = {n: pg.Rect(948+i*106, 306, 98, 44) for i, n in enumerate(C.LIST_PCTS)}
        self.unlist_button = pg.Rect(948, 360, 420, 32)
        self.offer_rows = [pg.Rect(948, 432+i*40, 420, 34) for i in range(5)]
        self.release_button = pg.Rect(948, 686, 420, 46)
        self.confirm_box = pg.Rect(400, 200, 640, 440)
        self.confirm_lengths = {n: pg.Rect(424+i*150, 440, 140, 46) for i, n in enumerate(C.CONTRACT_SEASONS)}
        self.confirm_ok = pg.Rect(424, 570, 288, 48)
        self.confirm_cancel = pg.Rect(728, 570, 288, 48)
        self.renew_rows = [pg.Rect(424, 314+i*25, 592, 23) for i in range(C.SQUAD_MAX)]  # v0.69: close-season box

    # --- state -------------------------------------------------------------------
    def refresh_saves(self):
        try:
            self.save_list = C.saves(self.folder)
        except OSError as exc:
            self.save_list, self.message = [], f'Saved careers could not be listed: {exc}'

    def roster(self):
        return self.store.roster

    def by_id(self):
        return {c.character_id: c for c in self.roster()}

    def save(self):
        try:
            self.c.save()
        except OSError as exc:
            self.message = f'Career could not be saved: {exc}'

    def open(self, path):
        self.close()
        try:
            self.c = C.Career.load(path, self.roster())
        except (OSError, ValueError, KeyError) as exc:
            self.message = f'Career could not be opened: {exc}'
            return False
        if any(cid not in self.by_id() for cid in list(self.c.contracts)+self.c.data['free_agents']):
            self.c, self.message = None, 'This career uses characters that are no longer in the roster.'
            return False
        self.page = 'hub' if self.c.control else 'pick'
        self.message = ''
        if self.c.control and self.c.data.get('ceremony') is not None: self.start_ceremony()     # v0.67
        return True

    def close(self):
        self.runner.stop()
        self.c, self.page, self.chosen, self.selected = None, 'saves', None, None
        self.market_page, self.market_pick, self.view_tier = 0, None, None

    def create(self, seed=None):
        try:
            self.c = C.Career.create(self.roster(), self.store.teams, self.clubs, self.double, self.mode, self.format, seed,
                                     tiers=self.tiers, injuries=self.injuries, start=self.start)
        except ValueError as exc:
            self.message = str(exc)
            return False
        self.c.path = C.new_path(self.folder)
        self.save()
        self.page, self.chosen = 'pick', self.store.assignments[0] if self.c.club(self.store.assignments[0] or '') else None
        self.message = 'League made. Pick the club you will manage.'
        return True

    def job(self, index):
        fx = self.c.fixtures[index]
        s = self.c.data['settings']
        fmt = SINGLE if (fx.get('cup') or {}).get('decider') else s['format']      # v0.68: sudden death is one round
        job = dict(format=fmt, mode=s['mode'], seed=fx['seed'], arena=fx['arena'],
                   teams=[self.c.preset(fx['left'], fx['matchday']), self.c.preset(fx['right'], fx['matchday'])])
        if self.on_pool: job['pool'] = True
        return job

    def key(self, index):
        return f'{self.c.data["id"][:8]}-s{self.c.data["season"]}-{index}'

    def queue_day(self):
        """Send this matchday's other matches to the background (your own waits for you)."""
        if self.c is None or not self.c.control: return
        own = self.c.own_fixture()
        for i in self.c.day_fixtures():
            if i == own or self.c.fixtures[i]['result'] is not None: continue
            key = self.key(i)      # v1.14.1: build a job once, and leave one that failed until you ask again
            if key not in self.runner.failed and not self.runner.busy(key): self.runner.add(key, self.job(i))

    failures_told = 0        # failed background matches the hub message has already mentioned

    def failed_today(self):
        """This matchday's fixtures that could not be played in the background."""
        return [i for i in self.c.day_fixtures() if self.c.fixtures[i]['result'] is None and self.key(i) in self.runner.failed]

    def retry_failed(self):
        for i in self.failed_today(): self.runner.add(self.key(i), self.job(i))

    def tick(self):
        """Every frame: collect finished background matches and save."""
        if self.c is None: return
        self.queue_day()
        changed = False
        for key, result in self.runner.poll():
            records = result.pop('pool', None)      # v1.6: for the simulation pool, never part of the career
            if records and self.on_pool: self.on_pool(records)
            if not key.startswith(f'{self.c.data["id"][:8]}-s{self.c.data["season"]}-'): continue
            index = int(key.rsplit('-', 1)[1])
            if self.c.fixtures[index]['matchday'] == self.c.matchday and self.c.record(index, result): changed = True
        failed = self.runner.failed
        if len(failed) > self.failures_told:
            self.message = (f'{len(failed)} background match{"es" if len(failed) > 1 else ""} could not be played: '
                            f'{self.runner.errors.get(failed[-1], "unknown error")}')
        self.failures_told = len(failed)
        if changed: self.save()

    def recorded(self, index, world, series=None):
        """Your match, watched in the arena, has finished (main calls this once it is over)."""
        if self.c is None or index >= len(self.c.fixtures) or self.c.fixtures[index]['result'] is not None: return False
        if self.runner.busy(self.key(index)): return False         # already being played instantly
        try:
            fresh = self.c.record(index, C.result_of(world, series))
        except ValueError:
            return False
        if fresh: self.save()
        return fresh

    def teams_for(self, index):
        fx = self.c.fixtures[index]
        return [self.c.preset(fx['left'], fx['matchday']), self.c.preset(fx['right'], fx['matchday'])]

    # --- input -------------------------------------------------------------------
    def set_search(self, on):
        """v0.69: focus the market search box (typing goes into it) or leave it."""
        if on and not self.search_focus: pg.key.start_text_input()
        self.search_focus = on

    def handle_search_key(self, event):
        """Typing in the market search box; True if the event was used."""
        if event.type == pg.TEXTINPUT:
            self.market_query = (self.market_query+event.text)[:30]
            self.market_page = 0
            return True
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_BACKSPACE: self.market_query, self.market_page = self.market_query[:-1], 0
            elif event.key in (pg.K_ESCAPE, pg.K_RETURN, pg.K_KP_ENTER): self.set_search(False)
            return True
        return False

    def handle(self, event, mouse=None):
        if self.search_focus and self.page == 'market' and self.confirm is None and self.handle_search_key(event):
            return None
        if self.confirm is not None:          # v0.56: the confirmation box takes every click and Escape
            if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE: self.confirm = None
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and mouse is not None: self.handle_confirm(mouse)
            return None
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
            if self.page == 'awards':                              # v0.67: Escape skips the ceremony
                self.end_ceremony()
                return None
            if self.page in ('squad', 'market', 'club', 'profile', 'camp', 'stats', 'fame', 'cup', 'report', 'news'):
                self.go_back()
                return None
            return 'career_back', None
        if event.type == pg.MOUSEWHEEL and self.page == 'stats': self.stats_view.wheel(event.y)
        if event.type == pg.MOUSEWHEEL and self.page == 'cup' and self.cup_stats_on: self.cup_view.wheel(event.y)
        if event.type == pg.MOUSEWHEEL and self.page == 'fame':
            n = len(AW.legends(self.c)) if self.fame_tab == 'legends' else len(AW.fame_rows(self.c))
            self.fame_top = max(0, min(n-1, self.fame_top-event.y))
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 3 and mouse is not None and self.page == 'squad':
            for slot, rect in enumerate(self.squad_rows[:C.STARTERS]):       # v1.13: a Flanker's side
                if self.role_rect(rect).collidepoint(mouse) and len(self.c.club(self.c.control)['members']) == C.STARTERS:
                    self.c.cycle_side(slot)
                    self.save()
            return None
        if event.type != pg.MOUSEBUTTONDOWN or event.button != 1 or mouse is None: return None
        if self.back.collidepoint(mouse) and self.page != 'awards':
            if self.page in ('squad', 'market', 'club', 'profile', 'camp', 'stats', 'fame', 'cup', 'report', 'news'):
                self.go_back()
                return None
            return 'career_back', None
        return getattr(self, 'handle_'+self.page)(mouse)

    def handle_saves(self, mouse):
        for i, rect in enumerate(self.delete_rects):              # v0.66: Delete asks first
            if i < len(self.save_list) and rect.collidepoint(mouse):
                self.confirm = dict(kind='delete', path=self.save_list[i][0], name=self.save_list[i][1],
                                    season=self.save_list[i][2], club=self.save_list[i][3])
                return None
        for i, rect in enumerate(self.save_rows):
            if i < len(self.save_list) and rect.collidepoint(mouse):
                self.open(self.save_list[i][0])
                return None
        for v, rect in self.tier_buttons.items():
            if rect.collidepoint(mouse): self.tiers = v
        for n, rect in self.count_buttons.items():
            if rect.collidepoint(mouse) and self.tiers == 1: self.clubs = n
        for v, rect in self.league_buttons.items():
            if rect.collidepoint(mouse): self.double = v
        for v, rect in self.mode_buttons.items():
            if rect.collidepoint(mouse): self.mode = v
        for v, rect in self.format_buttons.items():
            if rect.collidepoint(mouse): self.format = v
        for v, rect in self.injury_buttons.items():
            if rect.collidepoint(mouse): self.injuries = v
        for v, rect in self.start_buttons.items():
            if rect.collidepoint(mouse): self.start = v
        if self.create_button.collidepoint(mouse): self.create()
        return None

    def handle_pick(self, mouse):
        for i, rect in enumerate(self.club_cards()):
            order = self.pick_order()
            if i < len(order) and rect.collidepoint(mouse): self.chosen = order[i]['id']
        if self.manage_button.collidepoint(mouse) and self.chosen:
            self.c.pick(self.chosen)
            self.save()
            self.page = 'hub'
            self.message = (f'You manage {self.c.name_of(self.chosen)}. The draft is on: open Draft and take your first player '
                            f'({C.SQUAD_MIN}-{C.SQUAD_MAX} players, a Tank and a Healer recommended).' if self.c.drafting else
                            f'You manage {self.c.name_of(self.chosen)}. Pre-season 1: sign your squad in the market.'
                            if self.c.phase == 'preseason'
                            else f'You manage {self.c.name_of(self.chosen)}. Season 1 starts.')
        return None

    def go_back(self):
        self.set_search(False)
        self.setup_sure, self.setup_note = None, ''
        self.page = self.profile_from if self.page == 'profile' else ('squad' if self.page == 'camp' else
                                                                      self.news_from if self.page == 'news' else 'hub')
        self.selected = None

    def open_profile(self, character_id):
        self.profile_from, self.profile_id, self.page = self.page, character_id, 'profile'

    def tier_view_buttons(self):
        """v1.4: one button per league (A-D) at the top right of the hub table."""
        n = self.c.tiers
        return {t: pg.Rect(740-(n-t)*94, 145, 88, 24) for t in range(n)} if n > 1 else {}

    def club_cards(self):
        """Pick page: one column per league (v1.4: four narrow columns for 24-32 clubs), else two columns."""
        n = len(self.c.clubs) if self.c else 16
        if n > 16: return [pg.Rect(56+(i//8)*335, 150+(i % 8)*74, 323, 66) for i in range(n)]
        return [pg.Rect(56+(i//8)*672, 150+(i % 8)*74, 656, 66) for i in range(n)]

    def handle_hub(self, mouse):
        if self.c.tiers > 1:
            for t, rect in self.tier_view_buttons().items():
                if rect.collidepoint(mouse):
                    self.view_tier = t
                    return None
        rows = self.table_rows_shown()
        for rect, row in zip(self.table_rows, rows):
            if rect.collidepoint(mouse):
                self.club_view, self.page = row['club'], 'club'
                return None
        for cid, rect in self.spot_rows:                            # v1.2: a spotlight row opens the profile
            if rect.collidepoint(mouse) and cid in self.c.people:
                self.open_profile(cid)
                return None
        if self.saves_button.collidepoint(mouse):
            self.close()
            self.refresh_saves()
            return None
        if self.stats_button.collidepoint(mouse):                  # v0.66
            self.open_stats()
            return None
        if self.fame_button.collidepoint(mouse):                   # v0.67
            self.page, self.fame_top, self.message, self.fame_tab = 'fame', 0, '', 'seasons'
            return None
        if self.report_button.collidepoint(mouse) and SC.next_opponent(self.c)[0] is not None:     # v0.69
            self.page, self.message = 'report', ''
            return None
        if self.cup_button.collidepoint(mouse) and self.c.cup is not None:     # v0.68
            self.page, self.cup_stats_on, self.cup_key, self.message = 'cup', False, None, ''
            return None
        if self.market_button.collidepoint(mouse) and not self.c.season_over():
            self.open_market()
            return None
        if self.c.season_over():
            if self.next_button.collidepoint(mouse):
                ending = self.c.expiring()
                if ending: self.confirm = dict(kind='close', players=ending)     # v0.69: renew before they go
                else: self.close_now()
            return None
        if self.c.phase == 'preseason':
            if self.squad_button.collidepoint(mouse):
                self.page, self.selected = 'squad', None
            elif self.next_button.collidepoint(mouse):
                try:
                    done = self.c.start_season()
                except ValueError as exc:
                    self.message = str(exc)
                    return None
                self.save()
                mine = done['filled'].get(self.c.control, 0)
                self.message = (f'Season {self.c.data["season"]} starts. Computer clubs signed '
                                f'{sum(done["signed"].values())} players.'
                                + (f' {len(done["left"])} free agents left the market.' if done['left'] else '')     # v1.7
                                + (f' The league added {mine} to your squad.' if mine else '')
                                + ' '+self.round_text(done['transfers']))
            return None
        own = self.c.own_fixture()
        free = own is not None and self.c.fixtures[own]['result'] is None and not self.runner.busy(self.key(own))
        if self.squad_button.collidepoint(mouse):
            self.page, self.selected = 'squad', None
        elif free and self.watch.collidepoint(mouse):
            return 'career_watch', own
        elif free and self.instant.collidepoint(mouse):
            self.runner.add(self.key(own), self.job(own))
        elif self.next_button.collidepoint(mouse) and self.failed_today():
            self.retry_failed()
            self.message = ''
        elif self.next_button.collidepoint(mouse) and self.c.day_done():
            done = self.c.next_matchday()
            self.save()
            self.message = self.round_text(done)
        return None

    def name_rect(self, row):
        return pg.Rect(row.x+80, row.y+2, 280, row.h-4)

    @staticmethod
    def portrait_name(canvas, ch, x, y, side, right, size):
        """Keep the portrait and name together within the available column."""
        portrait_label(canvas, ch.character_id, ch.name, x, y, side, right, size, T.INK, gap=9)

    def role_rect(self, row):
        """v0.65: a starter's role (click to change)."""
        return pg.Rect(row.x+366, row.y+10, 96, 30)

    def handle_club(self, mouse):
        for cid, rect in zip(self.c.squad(self.club_view), self.squad_rows):
            if rect.collidepoint(mouse): self.open_profile(cid)
        if self.action_button.collidepoint(mouse) and not self.c.is_scouted(self.club_view): self.buy_scout(self.club_view)
        return None

    def handle_profile(self, mouse):
        club = self.c.club_of(self.profile_id)
        if club and not self.c.visible(self.profile_id) and self.profile_scout.collidepoint(mouse): self.buy_scout(club)
        elif club and club != self.c.control and self.c.control and self.action_button.collidepoint(mouse):
            self.confirm = dict(kind='buy', player=self.profile_id, seasons=1)
        elif club and club == self.c.control and self.profile_id in self.c.expiring() \
                and self.action_button.collidepoint(mouse):              # v0.69: renew from the profile
            self.confirm = dict(kind='renew', player=self.profile_id)
        return None

    def close_now(self):
        """Close the season (after the expiring contracts were shown), then the ceremony."""
        ended = self.c.close_season()
        self.save()
        gone = self.c.data.get('retirements', {}).get('players', [])
        mine = [cid for cid in gone if self.c.retired[cid]['club'] == self.c.control]
        self.message = (f'Season {self.c.data["season"]-1} closed. Contracts ended: {len(ended)}. '
                        + (f'Retired: {len(gone)} ({len(mine)} yours). ' if gone else '')
                        + 'Pre-season: you pick free agents first.')
        self.start_ceremony()                                # v0.67

    # --- v0.67: the awards ceremony and the Hall of Fame -----------------------------
    def start_ceremony(self):
        season = self.c.data.get('ceremony')
        self.ceremony = AW.ceremony_cards(self.c, season) if season is not None else []
        self.ceremony_season, self.award_i = season, 0
        if self.ceremony: self.page = 'awards'
        else: self.end_ceremony()

    def end_ceremony(self):
        season = self.c.data.get('ceremony')
        self.c.data['ceremony'] = None
        self.save()
        self.ceremony, self.page = [], 'hub'
        if season is not None and NEWS.news(self.c, season): self.open_news(season, 'hub')    # v1.5

    def open_news(self, season, came_from):
        self.news_season, self.news_from, self.page = season, came_from, 'news'
        self.news_renewed, self.news_left = None, False

    def handle_awards(self, mouse):
        if self.award_skip.collidepoint(mouse): self.end_ceremony()
        elif self.award_next.collidepoint(mouse):
            self.award_i += 1
            if self.award_i >= len(self.ceremony): self.end_ceremony()
        return None

    # --- v1.5: the season news page ----------------------------------------------------
    def handle_news(self, mouse):
        seasons = NEWS.seasons(self.c)
        i = seasons.index(self.news_season) if self.news_season in seasons else len(seasons)-1
        if self.season_prev.collidepoint(mouse) and i > 0: self.news_season = seasons[i-1]
        elif self.season_next.collidepoint(mouse) and i < len(seasons)-1: self.news_season = seasons[i+1]
        elif self.news_done.collidepoint(mouse): self.go_back()
        elif self.renewed_tab.collidepoint(mouse): self.news_renewed = not self.shows_renewed(NEWS.news(self.c, self.news_season))
        elif self.left_tab.collidepoint(mouse): self.news_left = not self.news_left
        else:
            for rect, cid in self.news_cells:
                if cid in self.c.people and rect.collidepoint(mouse):
                    self.open_profile(cid)
                    break
        return None

    def draw_news(self, canvas):
        c, text = self.c, canvas.text
        n = NEWS.news(c, self.news_season)
        self.news_cells = []
        seasons = NEWS.seasons(c)
        i = seasons.index(self.news_season) if self.news_season in seasons else -1
        text(f'Season {self.news_season} news: the final tables, who goes up and down, the cup, awards, '
             'retirements and newcomers.', (56, 113), 16, T.MUTED)
        canvas.button(self.season_prev, '<', size=15, align='center', enabled=i > 0)
        canvas.button(self.season_next, '>', size=15, align='center', enabled=0 <= i < len(seasons)-1)
        text(f'Season {self.news_season}', ((self.season_prev.right+self.season_next.x)//2, 119), 15, T.INK, 'head', 'center')
        if n is None: return
        if n['yours']: text(n['yours'], (56, 150), 17, T.AMBER, 'head')
        color = {club['id']: T.color_of(club['color']) for club in c.clubs}
        k = len(n['leagues'])
        w = (1328-(k-1)*12)//k
        for t, league in enumerate(n['leagues']):
            self.draw_news_league(canvas, pg.Rect(56+t*(w+12), 180, w, 290), league, color)
        widths, x = (300, 444, 284, 276), 56
        boxes = []
        for wd in widths:
            boxes.append(pg.Rect(x, 482, wd, 284))
            x += wd+8
        self.draw_news_cup(canvas, boxes[0], n, color)
        self.draw_news_awards(canvas, boxes[1], n, color)
        self.draw_news_retired(canvas, boxes[2], n, color)
        self.draw_news_newcomers(canvas, boxes[3], n)
        if self.news_from == 'hub':
            canvas.button(self.news_done, 'To the pre-season' if c.phase == 'preseason' else 'Back to season', 'primary',
                          size=16, align='center')

    def shows_renewed(self, n):
        """v1.7: the Retired panel shows the renewals instead: when chosen, or when nobody retired."""
        if self.news_renewed is not None: return self.news_renewed
        return not n['retired'] and bool(n['renewed'])

    def news_person(self, canvas, rect, cid):
        if cid in self.c.people and canvas.hover(rect): canvas.rect(T.HOVER, rect, border_radius=5)
        self.news_cells.append((rect, cid))
        size = rect.h-4
        draw_portrait(canvas, cid, pg.Rect(rect.x+6, rect.y+2, size, size), min(7, size//5))
        return rect.x+size+14

    def draw_news_league(self, canvas, box, league, color):
        c, text = self.c, canvas.text
        canvas.panel(box, title=league['name'])
        rows = league['rows']
        champ = rows[0]
        text('CHAMPIONS', (box.x+16, box.y+38), 11, T.MUTED, 'head')
        text(champ['name'][:28 if box.w < 600 else 40], (box.x+16, box.y+54), 22, color.get(champ['club'], T.INK), 'head')
        cols = 2 if box.w > 600 and len(rows) > 8 else 1           # one league of 9-16 clubs: two columns
        cw = (box.w-16)//cols
        for j, row in enumerate(rows[:8*cols]):
            x0, y = box.x+8+(j//8)*cw, box.y+98+(j % 8)*21
            right = x0+cw-8
            if row['club'] == c.control: canvas.rect(T.ACCENT_SOFT, (x0, y-2, cw-8, 20), border_radius=5)
            text(f'{row["place"]}.', (x0+22, y), 12, T.MUTED, 'mono', 'topright')
            canvas.rect(color.get(row['club'], T.MUTED), (x0+30, y+3, 4, 12), border_radius=2)
            text(row['name'][:22 if cw < 500 else 30], (x0+40, y), 13, T.INK, 'head')
            if cw >= 500:
                text(f'{row["won"]}-{row["drawn"]}-{row["lost"]}', (x0+300, y), 12, T.MUTED, 'mono')
                text(money(row['prize']), (right-120, y), 12, T.MUTED, 'mono', 'topright')
            text(f'{row["points"]}', (right-58, y), 12, T.INK, 'mono', 'topright')
            if row['move']:
                text('UP' if row['move'] == 'up' else 'DOWN', (right-6, y), 11,
                     T.GOOD if row['move'] == 'up' else T.DANGER, 'head', 'topright')
        if len(rows) > 8*cols: text(f'+ {len(rows)-8*cols} more clubs', (box.x+48, box.y+98+8*21), 11, T.FAINT, 'head')

    def draw_news_cup(self, canvas, box, n, color):
        c, text = self.c, canvas.text
        canvas.panel(box, title=CUP.CUP_NAME)
        if not n['cup']:
            text('No cup this season.', (box.x+16, box.y+44), 13, T.FAINT, 'head')
            return
        for j, club in enumerate(n['cup'][:4]):
            y = box.y+38+j*44
            text(NEWS.CUP_PLACES[j].upper(), (box.x+16, y), 11, T.AMBER if j == 0 else T.MUTED, 'head')
            text(c.name_of(club)[:26], (box.x+16, y+15), 18 if j == 0 else 15, color.get(club, T.INK), 'head')
        a = n['cup_mvp']
        if a:
            y = box.y+218
            x = self.news_person(canvas, pg.Rect(box.x+8, y-4, box.w-16, 56), a['player'])
            room = box.right-14-x
            text("CUP'S BEST PLAYER", (x, y), 11, T.MUTED, 'head')
            text(fit_label(canvas, a['name'], 15, room), (x, y+15), 15, T.INK, 'head')
            info = f'{a["text"]}  /  {a["club_name"]}'
            text(fit_label(canvas, info, 11, room), (x, y+35), 11, color.get(a['club'], T.MUTED), 'head')

    def draw_news_awards(self, canvas, box, n, color):
        c, text = self.c, canvas.text
        canvas.panel(box, title='Awards')
        if not n['awards']: text('No awards this season.', (box.x+16, box.y+44), 13, T.FAINT, 'head')
        for j, a in enumerate(n['awards'][:5]):
            y = box.y+38+j*48
            x = self.news_person(canvas, pg.Rect(box.x+8, y-4, box.w-16, 46), a['player'])
            text(a['title'].upper(), (x, y), 11, T.MUTED, 'head')
            text(a['text'], (box.right-16, y), 11, T.GOOD, 'mono', 'topright')
            club = fit_label(canvas, a['club_name'], 12, 144)
            room = box.right-26-x-canvas.text_width(club, 12, 'head')
            text(fit_label(canvas, a['name'], 15, room), (x, y+16), 15, T.ACCENT if a.get('club') == c.control else T.INK, 'head')
            text(club, (box.right-16, y+18), 12, color.get(a['club'], T.MUTED), 'head', 'topright')

    def draw_news_retired(self, canvas, box, n, color):
        c, text = self.c, canvas.text
        gone, kept = n['retired'], n['renewed']
        if self.shows_renewed(n):                                 # v1.7: who stayed with their club
            canvas.panel(box, title='Renewed' + (f' ({len(kept)})' if kept is not None else ''))
            canvas.button(self.renewed_tab, f'Retired ({len(gone)})', size=11, align='center')
            if not kept:
                text('Not recorded for this season.' if kept is None else 'Nobody renewed.', (box.x+16, box.y+44), 12,
                     T.FAINT, 'head')
            for j, g in enumerate((kept or [])[:6 if len(kept or []) <= 6 else 5]):
                y = box.y+38+j*38
                x = self.news_person(canvas, pg.Rect(box.x+8, y-3, box.w-16, 36), g['player'])
                text(fit_label(canvas, g['name'], 14, box.right-x-48), (x, y), 14, T.ACCENT if g['club'] == c.control and g['club'] else T.INK, 'head')
                text(fit_label(canvas, f'stays with {g["club_name"]}', 11, box.right-x-16), (x, y+17), 11, color.get(g['club'], T.MUTED), 'head')
                text(f'{g["strength"]:.0f}', (box.right-16, y), 12, T.MUTED, 'mono', 'topright')
            if kept and len(kept) > 6: text(f'+ {len(kept)-5} more', (box.x+16, box.y+38+5*38), 12, T.MUTED, 'head')
            return
        canvas.panel(box, title=f'Retired ({len(gone)})')
        canvas.button(self.renewed_tab, f'Renewed ({len(kept)})' if kept is not None else 'Renewed', size=11, align='center')
        if not gone: text('Nobody retired. Careers last 9-12 seasons.', (box.x+16, box.y+44), 12, T.FAINT, 'head')
        show = gone[:6] if len(gone) <= 6 else gone[:5]
        for j, g in enumerate(show):
            y = box.y+38+j*38
            x = self.news_person(canvas, pg.Rect(box.x+8, y-3, box.w-16, 36), g['player'])
            text(fit_label(canvas, g['name'], 14, box.right-x-16), (x, y), 14, T.ACCENT if g['club'] == c.control and g['club'] else T.INK, 'head')
            text(fit_label(canvas, f'{g["club_name"]}  /  {g["seasons"]} seasons', 11, box.right-x-16), (x, y+17), 11,
                 color.get(g['club'], T.MUTED), 'head')
        if len(gone) > len(show): text(f'+ {len(gone)-len(show)} more', (box.x+16, box.y+38+5*38), 12, T.MUTED, 'head')

    def draw_news_newcomers(self, canvas, box, n):
        c, text = self.c, canvas.text
        new, left = n['newcomers'], n['left']
        if self.news_left:                                        # v1.7: the market is cut back when a season starts
            canvas.panel(box, title='Left the market' + (f' ({len(left)})' if left is not None else ''))
            canvas.button(self.left_tab, f'New ({len(new)})' if new is not None else 'New', size=11, align='center')
            if not left:
                text('Not recorded for this season.' if left is None else 'Nobody left the market.', (box.x+16, box.y+44), 12,
                     T.FAINT, 'head')
                return
            new, note = left, f'WHEN SEASON {n["season"]} STARTED'
        else:
            canvas.panel(box, title='New free agents' + (f' ({len(new)})' if new is not None else ''))
            canvas.button(self.left_tab, f'Left ({len(left)})' if left is not None else 'Left', size=11, align='center')
            note = 'STRONGEST FIRST'
        if new is None:
            text('Not recorded for this season.', (box.x+16, box.y+44), 12, T.FAINT, 'head')
            return
        if not new:
            text('Nobody new: every character', (box.x+16, box.y+44), 12, T.FAINT, 'head')
            text('is already in the league.', (box.x+16, box.y+62), 12, T.FAINT, 'head')
            return
        text(note, (box.x+16, box.y+36), 10, T.MUTED, 'head')
        show = new[:10] if len(new) <= 10 else new[:9]
        for j, cid in enumerate(show):
            y = box.y+54+j*22
            ch = c.people[cid]
            x = self.news_person(canvas, pg.Rect(box.x+8, y-2, box.w-16, 21), cid)
            cls = best_fit(ch)
            text(fit_label(canvas, ch.name, 13, box.right-x-84), (x, y), 13, T.INK, 'head')
            text(CLASS_SHORT[cls], (box.right-60, y), 12, CLASS_COLORS[cls], 'head', 'topright')
            text(f'{C.strength(ch):.0f}', (box.right-16, y), 12, T.MUTED, 'mono', 'topright')
        if len(new) > len(show): text(f'+ {len(new)-len(show)} more'+('' if self.news_left else ' in the market'), (box.x+16, box.y+54+9*22+2), 12, T.MUTED, 'head')

    # --- v0.69: the scouting report -------------------------------------------------
    def handle_report(self, mouse):
        for rect, cid in self.report_cells:
            if rect.collidepoint(mouse):
                self.open_profile(cid)
                return None
        return None

    def draw_report(self, canvas):
        c, text = self.c, canvas.text
        self.report_cells = []
        index, opp = SC.next_opponent(c)
        if index is None:
            text('No match left to scout this season.', (56, 113), 16, T.MUTED, 'head')
            return
        fx = c.fixtures[index]
        today = fx['matchday'] == c.matchday
        text(f'Scouting report  /  matchday {fx["matchday"]+1}{" (today)" if today else ""}  /  {c.fixture_label(fx)}'
             f'  /  {MAPS[fx["arena"]][0]}', (56, 113), 16, T.MUTED)
        self.draw_report_side(canvas, c.control, pg.Rect(56, 140, 430, 620), 'YOU')
        self.draw_report_side(canvas, opp, pg.Rect(954, 140, 430, 620), 'OPPONENT')
        mid = pg.Rect(502, 140, 436, 620)
        canvas.panel(mid, title='Head to head')
        a, d, b, games = SC.head_to_head(c, c.control, opp)
        mine, theirs = c.club(c.control), c.club(opp)
        text(f'{a}', (mid.centerx-90, 196), 34, T.color_of(mine['color']), 'mono', 'center')
        text(f'{d}', (mid.centerx, 196), 34, T.MUTED, 'mono', 'center')
        text(f'{b}', (mid.centerx+90, 196), 34, T.color_of(theirs['color']), 'mono', 'center')
        for x, label in ((-90, 'your wins'), (0, 'draws'), (90, 'their wins')):
            text(label, (mid.centerx+x, 226), 11, T.MUTED, 'head', 'center')
        if games:
            last = '   '.join(f'S{g["season"]} {g["outcome"]} {g["score"]}{" cup" if g["cup"] else ""}' for g in games[-4:])
            text(last[:60], (mid.centerx, 252), 12, T.FAINT, 'mono', 'center')
        else:
            text('First meeting.', (mid.centerx, 252), 12, T.FAINT, 'head', 'center')
        # The comparison bars: this season's league matches.
        text('THIS SEASON (LEAGUE MATCHES)', (mid.x+16, 290), 11, T.MUTED, 'head')
        ours, other = SC.compare(c, c.control), SC.compare(c, opp)
        for k, ((label, va, ta), (_, vb, tb)) in enumerate(zip(ours, other)):
            y = 318+k*68
            text(label, (mid.centerx, y), 13, T.INK, 'head', 'midtop')
            text(ta, (mid.x+16, y+30), 15, T.color_of(mine['color']), 'mono', 'midleft')
            text(tb, (mid.right-16, y+30), 15, T.color_of(theirs['color']), 'mono', 'midright')
            bar = pg.Rect(mid.x+76, y+24, mid.w-152, 12)
            canvas.rect(T.RAISED, bar, border_radius=6)
            total = (va or 0)+(vb or 0)
            if total > 0:
                left = int(bar.w*(va or 0)/total)
                canvas.rect(T.color_of(mine['color']), (bar.x, bar.y, left, bar.h), border_radius=6)
                canvas.rect(T.color_of(theirs['color']), (bar.x+left, bar.y, bar.w-left, bar.h), border_radius=6)
                better = (va or 0) > (vb or 0)
                if va != vb: text('better' if better else '', (mid.x+16, y+48), 10, T.GOOD, 'head', 'midleft')
                if va != vb and not better: text('better', (mid.right-16, y+48), 10, T.GOOD, 'head', 'midright')

    def draw_report_side(self, canvas, club_id, box, who):
        c, text = self.c, canvas.text
        club = c.club(club_id)
        color = T.color_of(club['color'])
        canvas.panel(box, title=who)
        x = box.x+16
        text(club['name'][:26], (x, box.y+40), 22, color, 'head')
        place, n, league = SC.position(c, club_id)
        row = next(r for r in c.table(c.tier_of(club_id)) if r['club'] == club_id)
        text(f'{place} of {n} in {league.split(" - ")[-1]}  /  {row["points"]} pts  /  {row["won"]}-{row["drawn"]}-{row["lost"]}',
             (x, box.y+76), 13, T.MUTED, 'head')
        text('LAST 5', (x, box.y+110), 11, T.MUTED, 'head')
        form = SC.last_five(c, club_id)
        if not form: text('No matches yet.', (x, box.y+134), 13, T.FAINT, 'head')
        for k, g in enumerate(form):
            r = pg.Rect(x+k*80, box.y+128, 72, 30)
            tint = {'W': T.GOOD, 'D': T.AMBER, 'L': T.DANGER}[g['outcome']]
            canvas.chip(r, '', tint, filled=True)
            text(g['outcome'], (r.x+14, r.centery), 15, tint, 'head', 'center')
            text(g['score'], (r.right-10, r.centery), 12, T.INK, 'mono', 'midright')
            text((c.name_of(g['opp']).split()[0]+(' cup' if g['cup'] else ''))[:11], (r.centerx, r.bottom+10), 10,
                 T.FAINT, 'head', 'center')
        text('MOST DANGEROUS', (x, box.y+190), 11, T.MUTED, 'head')
        top = SC.danger(c, club_id)
        if top:
            cid, cls, value = top
            rect = pg.Rect(box.x+8, box.y+204, box.w-16, 46)
            if canvas.hover(rect): canvas.rect(T.HOVER, rect, border_radius=6)
            self.report_cells.append((rect, cid))
            draw_portrait(canvas, cid, pg.Rect(x, rect.y+2, 42, 42))
            x_name = x+51
            text(fit_label(canvas, c.people[cid].name, 17, box.right-x_name-16), (x_name, box.y+216), 17, T.INK, 'head', 'midleft')
            text(f'{cls or "?"}  /  {value} points a minute', (x_name, box.y+238), 12,
                 CLASS_COLORS.get(cls, T.MUTED), 'head', 'midleft')
        else:
            text('Nobody has played yet.', (x, box.y+216), 13, T.FAINT, 'head', 'midleft')
        text('CLASS MAKEUP (STARTERS)', (x, box.y+270), 11, T.MUTED, 'head')
        for k, (cls, n) in enumerate(sorted(SC.makeup(c, club_id).items(), key=lambda kv: (-kv[1], kv[0]))):
            r = pg.Rect(x+(k % 3)*132, box.y+290+(k//3)*34, 124, 28)
            canvas.chip(r, '', CLASS_COLORS.get(cls, T.MUTED))
            text(f'{n} x {cls}', (r.centerx, r.centery), 12, CLASS_COLORS.get(cls, T.INK), 'head', 'center')
        text('STARTING FIVE', (x, box.y+370), 11, T.MUTED, 'head')
        for k, cid in enumerate(club['members'][:C.STARTERS]):
            y = box.y+398+k*42
            rect = pg.Rect(box.x+8, y-18, box.w-16, 38)
            if canvas.hover(rect): canvas.rect(T.HOVER, rect, border_radius=6)
            self.report_cells.append((rect, cid))
            cls = club['classes'][k] if k < len(club['classes']) else None
            self.portrait_name(canvas, c.people[cid], x, y, 34, box.x+250, 14)
            if cls: text(CLASS_SHORT[cls], (box.x+260, y), 12, CLASS_COLORS[cls], 'head', 'midleft')
            hurt = c.injury(cid)
            tag = 'injured' if hurt else ('final season' if c.final_season(cid) else '')
            if tag: text(tag, (box.right-16, y), 11, T.DANGER if hurt else T.AMBER, 'head', 'midright')

    def handle_fame(self, mouse):
        if self.news_button.collidepoint(mouse) and NEWS.seasons(self.c):         # v1.5
            self.open_news(NEWS.seasons(self.c)[-1], 'fame')
            return None
        if self.fame_tab_button.collidepoint(mouse):
            self.fame_tab, self.fame_top = ('legends' if self.fame_tab == 'seasons' else 'seasons'), 0
            return None
        for rect, cid in self.fame_cells:
            if cid in self.c.people and rect.collidepoint(mouse):
                self.open_profile(cid)
                return None
        return None

    def draw_trophy(self, canvas, cx, y, color):
        canvas.circle(color, (cx-52, y+22), 20, 6)
        canvas.circle(color, (cx+52, y+22), 20, 6)
        canvas.polygon(color, [(cx-50, y), (cx+50, y), (cx+30, y+62), (cx-30, y+62)])
        canvas.rect(color, (cx-8, y+60, 16, 26))
        canvas.rect(color, (cx-38, y+84, 76, 14), border_radius=3)
        canvas.polygon(T.mix(color, (255, 255, 255), .45), [(cx-36, y+8), (cx-20, y+8), (cx-12, y+50), (cx-24, y+50)])

    def draw_awards(self, canvas):
        c, text = self.c, canvas.text
        text(f'Season {self.ceremony_season} awards', (56, 113), 16, T.MUTED)
        if not self.ceremony: return
        a = self.ceremony[min(self.award_i, len(self.ceremony)-1)]
        card = self.award_card
        canvas.panel(card)
        club = c.club(a['club']) if a.get('club') else None
        color = T.color_of(club['color']) if club else T.MUTED
        champion = a['key'] in ('champion', 'cup')
        text(f'{self.award_i+1} of {len(self.ceremony)}', (card.right-20, card.y+16), 12, T.MUTED, 'head', 'topright')
        if champion:
            self.draw_trophy(canvas, card.centerx, card.y+44, color)
        else:
            frame = pg.Rect(card.centerx-68, card.y+24, 136, 136)
            canvas.rect(T.AMBER, frame.inflate(6, 6), border_radius=19)
            draw_portrait(canvas, a.get('player'), frame, 16)
            badge = (frame.right-4, frame.bottom-8)
            canvas.circle(T.BG_TOP, badge, 25)
            canvas.circle(T.AMBER, badge, 25, 2)
            self.draw_trophy(canvas.sub(.26, badge), 0, -46, T.AMBER)
        text(a['title'].upper(), (card.centerx, card.y+190), 24, T.ACCENT, 'head', 'center')
        text(a['name'], (card.centerx, card.y+250), 42, color if champion else T.INK, 'head', 'center')
        if champion:
            text(f'Season {self.ceremony_season}', (card.centerx, card.y+310), 18, T.MUTED, 'head', 'center')
            if a.get('runners'):                                     # v0.68: the cup's places 2-4
                text('  /  '.join(f'{p}: {n}' for p, n in zip(CUP.PLACES[1:], a['runners'])),
                     (card.centerx, card.y+350), 14, T.MUTED, 'head', 'center')
        else:
            text(a['club_name'], (card.centerx, card.y+306), 20, color, 'head', 'center')
            cls = a.get('cls')
            if cls: text(f'{cls}  /  {a.get("matches", 0)} matches', (card.centerx, card.y+340), 15, CLASS_COLORS.get(cls, T.MUTED), 'head', 'center')
            text(a['text'], (card.centerx, card.y+392), 26, T.GOOD, 'mono', 'center')
        mine = a.get('club') == c.control
        if mine: text('Your club!' if champion else 'Your player!', (card.centerx, card.y+450), 18, T.AMBER, 'head', 'center')
        last = self.award_i >= len(self.ceremony)-1
        canvas.button(self.award_next, 'To the pre-season' if last else 'Next award', 'primary', size=17, align='center')
        if not last: canvas.button(self.award_skip, 'Skip', size=15, align='center')

    def draw_fame(self, canvas):
        c, text = self.c, canvas.text
        text('Hall of Fame: every season\'s champions and award winners, and the all-time records.', (56, 113), 16, T.MUTED)
        rows = AW.fame_rows(c)
        self.fame_cells = []
        if self.fame_tab == 'legends':
            self.draw_legends(canvas)
        else:
            self.draw_fame_seasons(canvas, rows)
        canvas.button(self.fame_tab_button, 'Show seasons' if self.fame_tab == 'legends' else 'Retired legends', size=12,
                      align='center')
        canvas.button(self.news_button, 'Season news', size=12, align='center', enabled=bool(NEWS.seasons(c)))
        self.draw_records(canvas)

    def draw_legends(self, canvas):
        """v0.69: retired players who won an award, most awards first."""
        c, text = self.c, canvas.text
        legends = AW.legends(c)
        canvas.panel((56, 140, 1328, 412), title=f'Retired legends ({len(legends)})'
                     + ('  /  wheel to scroll' if len(legends) > 7 else ''))
        cols = (('Player', 72), ('Last club', 300), ('Career', 480), ('Awards', 640), ('Kills', 1180), ('Damage', 1300))
        for label, x in cols: text(label.upper(), (x, 176), 11, T.MUTED, 'head')
        if not legends: text('No award winner has retired yet. Careers last 9-12 seasons played.', (72, 214), 14, T.FAINT, 'head')
        for k, g in enumerate(legends[self.fame_top:self.fame_top+7]):
            y = 198+k*50
            if k % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), (64, y-2, 1312, 48), border_radius=6)
            rect = pg.Rect(64, y-2, 1312, 48)
            if canvas.hover(rect): canvas.rect(T.HOVER, rect, border_radius=6)
            self.fame_cells.append((rect, g['player']))
            cl = c.club(g['club']) if g['club'] else None
            portrait_label(canvas, g['player'], g['name'], 72, rect.centery, 42, 292, 15, T.INK)
            text((c.name_of(g['club']) if g['club'] else 'free agent')[:21], (300, y+12), 13,
                 T.color_of(cl['color']) if cl else T.MUTED, 'head')
            text(f'{g["seasons"]} seasons, retired S{g["season"]}', (480, y+12), 13, T.MUTED, 'head')
            for j, part in enumerate(textwrap.wrap(', '.join(g['awards']), 70)[:2]):
                text(part, (640, y+4+j*18), 12, T.AMBER, 'head')
            text(f'{g["kills"]:.0f}', (1180, y+12), 13, T.INK, 'mono')
            text(f'{g["damage"]:,.0f}', (1300, y+12), 13, T.INK, 'mono')

    def draw_fame_seasons(self, canvas, rows):
        c, text = self.c, canvas.text
        canvas.panel((56, 140, 1328, 412), title='Seasons' + ('  /  wheel to scroll' if len(rows) > 7 else ''))
        cols = [('Season', 72), ('Champion', 150)] + [(AW.TITLES[k], 360+i*205) for i, k in enumerate(('player', 'killer', 'healer', 'shield', 'newcomer'))]
        for label, x in cols: text(label.upper(), (x, 176), 11, T.MUTED, 'head')
        if not rows: text('No season finished yet. Awards are given when a season closes.', (72, 214), 14, T.FAINT, 'head')
        for k, row in enumerate(rows[self.fame_top:self.fame_top+7]):
            y = 198+k*50
            if k % 2: canvas.rect(T.mix(T.SURFACE, T.RAISED, .5), (64, y-2, 1312, 48), border_radius=6)
            text(str(row['season']), (72, y+12), 18, T.INK, 'mono')
            many = len(row['champions']) > 2           # v1.4: three or four leagues in a 2 x 2 grid
            for j, (league, club, name) in enumerate(row['champions'][:4]):
                cl = c.club(club)
                color = T.color_of(cl['color']) if cl else T.MUTED
                if many:
                    text(f'{"ABCD"[j]}: {name}'[:15], (150+(j % 2)*102, y+1+(j//2)*14), 11, color, 'head')
                    continue
                prefix = 'AB'[j]+': ' if len(row['champions']) == 2 else ''
                text((prefix+name)[:24], (150, y+1+j*16), 13 if j == 0 else 12, color, 'head')
            if row.get('cup'):                                           # v0.68: the cup winners
                cl = c.club(row['cup'][0])
                text(f'Cup: {c.name_of(row["cup"][0])}'[:26], (150, y+(29 if len(row['champions']) > 2 else 1+min(2, len(row['champions']))*16)), 12,
                     T.color_of(cl['color']) if cl else T.MUTED, 'head')
            for i, key in enumerate(('player', 'killer', 'healer', 'shield', 'newcomer')):
                a = row['awards'].get(key)
                x = 360+i*205
                if a is None:
                    text('-', (x, y+12), 13, T.FAINT, 'head')
                    continue
                rect = pg.Rect(x-6, y, 198, 42)
                if a['player'] in c.people and canvas.hover(rect): canvas.rect(T.HOVER, rect, border_radius=5)
                self.fame_cells.append((rect, a['player']))
                draw_portrait(canvas, a['player'], pg.Rect(x, y+2, 38, 38), 7)
                text(fit_label(canvas, a['name'], 14, 148), (x+44, y+3), 14, T.ACCENT if a.get('club') == c.control else T.INK, 'head')
                cl = c.club(a['club']) if a.get('club') else None
                stat = a['text'].replace('points a minute', 'pts/min').replace('damage blocked', 'blocked')
                info = f'{stat}  /  {a["club_name"]}'
                text(fit_label(canvas, info, 11, 148), (x+44, y+23), 11, T.color_of(cl['color']) if cl else T.MUTED, 'head')

    def draw_records(self, canvas):
        c, text = self.c, canvas.text
        recs = AW.records(c)
        canvas.panel((56, 562, 1328, 198), title='All-time records')
        if not recs: text('Records appear once matches are played.', (72, 604), 14, T.FAINT, 'head')
        w = (1328-32-4*12)//5
        for i, (label, who, name, value, is_club) in enumerate(recs[:10]):
            box = pg.Rect(72+(i % 5)*(w+12), 594+(i//5)*80, w, 72)
            hot = not is_club and who in c.people and canvas.hover(box)
            canvas.rect(T.HOVER if hot else T.RAISED, box, border_radius=8)
            canvas.rect(T.BORDER, box, 1, border_radius=8)
            x = box.x+12
            if not is_club:
                draw_portrait(canvas, who, pg.Rect(x, box.y+11, 50, 50))
                x += 60
            text(fit_label(canvas, label.upper(), 11, box.right-x-10), (x, box.y+9), 11, T.MUTED, 'head')
            cl = c.club(who) if is_club else None
            text(fit_label(canvas, name, 15, box.right-x-10), (x, box.y+27), 15, T.color_of(cl['color']) if cl else T.INK, 'head')
            text(value, (box.right-12, box.y+55), 15, T.ACCENT, 'mono', 'midright')
            if not is_club: self.fame_cells.append((box, who))

    # --- v0.68: the I Am'nt Cup page ---------------------------------------------------
    def cup_rows(self):
        c = self.c
        key = (c.data['season'], c.matchday, sum(fx['result'] is not None for fx in c.fixtures))
        if key == self.cup_key: return
        self.cup_key = key
        lines = c.data.get('cup_stats', {}).get(str(c.data['season']), {})
        color = {club['id']: T.color_of(club['color']) for club in c.clubs}
        players = [dict(id=cid, name=c.people[cid].name, club=t.get('club'), club_name=c.name_of(t.get('club')),
                        color=color.get(t.get('club'), T.MUTED), t=t, mine=cid in c.squad(c.control))
                   for cid, t in lines.items() if cid in c.people]
        self.cup_view.set_data(players, [], 'cup matches only')

    def handle_cup(self, mouse):
        if self.action_button.collidepoint(mouse):
            self.cup_stats_on = not self.cup_stats_on
            return None
        if self.cup_stats_on:
            out = self.cup_view.handle(mouse)
            if out and out[0] == 'profile' and out[1] in self.c.people: self.open_profile(out[1])
        return None

    def tie_score(self, fx, club):
        """The score of a played cup fixture from one club's side, e.g. '2-1'."""
        r = fx['result']
        if r is None: return ''
        side = 0 if fx['left'] == club else 1
        score = r.get('points', r['survivors'])
        return f'{score[side]}-{score[1-side]}'

    def draw_tie(self, canvas, rect, tie, label=None):
        c, text = self.c, canvas.text
        canvas.rect(T.RAISED, rect, border_radius=7)
        canvas.rect(T.BORDER, rect, 1, border_radius=7)
        if label: text(label.upper(), (rect.x+2, rect.y-15), 10, T.AMBER, 'head')
        main = [fx for fx in tie['fixtures'] if not fx['cup'].get('decider')]
        sd = [fx for fx in tie['fixtures'] if fx['cup'].get('decider')]
        rh = min(20, (rect.h-6)//2)                  # v1.4: slimmer ties in a round of 32
        fs = 13 if rh >= 18 else 10
        for k, club in enumerate((tie['left'], tie['right'])):
            row = pg.Rect(rect.x+4, rect.y+3+k*(rh+2), rect.w-8, rh)
            if club and club == c.control: canvas.rect(T.ACCENT_SOFT, row, border_radius=4)
            if not club:
                text('bye' if tie['bye'] else '-', (row.x+12, row.centery), min(12, fs), T.FAINT, 'head', 'midleft')
                continue
            cl = c.club(club)
            canvas.rect(T.color_of(cl['color']), (row.x+2, row.y+4, 3, row.h-8), border_radius=1)
            won = tie['winner'] == club
            lost = tie['winner'] is not None and not won
            text(c.name_of(club)[:21], (row.x+12, row.centery), fs, T.FAINT if lost else (T.GOOD if won else T.INK),
                 'head', 'midleft')
            score = self.tie_score(main[0], club) if main else ''
            if sd and sd[0]['result'] is not None: score += f' sd {self.tie_score(sd[0], club)}'
            text(score, (row.right-6, row.centery), min(12, fs), T.INK if won else T.MUTED, 'mono', 'midright')

    def draw_cup(self, canvas):
        c, text = self.c, canvas.text
        cup = c.cup
        if cup is None:
            text('No cup this season.', (56, 113), 16, T.MUTED)
            return
        canvas.button(self.action_button, 'Bracket' if self.cup_stats_on else 'Cup stats', size=15, align='center')
        if self.cup_stats_on:
            text(f'{CUP.CUP_NAME}, season {c.data["season"]}', (56, 113), 16, T.MUTED)
            self.cup_rows()
            self.cup_view.draw(canvas)
            return
        days = ', '.join(str(d+1) for d in cup['days'])
        text(f'{CUP.CUP_NAME}, season {c.data["season"]}: all {len(c.clubs)} clubs, drawn at random. '
             f'Cup matchdays {days}. {c.cup_status(c.control)}', (56, 113), 16, T.MUTED)
        canvas.panel((56, 140, 1328, 560))
        rounds = cup['rounds']
        col = (1328-32)//rounds
        for r in range(rounds):
            x = 72+r*col
            name = 'Final and third place' if r == rounds-1 else c.cup_round_name(r)
            text(name.upper(), (x, 156), 12, T.ACCENT if c.cup_round_of_day() == r else T.MUTED, 'head')
            ties = c.cup_ties(r) if any(c.is_cup(fx) and fx['cup']['round'] == r for fx in c.fixtures) else \
                [dict(left=cup['slots'][r][2*j], right=cup['slots'][r][2*j+1], fixtures=[], winner=c.tie_winner(r, j),
                      bye=bool(cup['slots'][r][2*j]) != bool(cup['slots'][r][2*j+1])) for j in range(len(cup['slots'][r])//2)]
            if r == rounds-1:
                if len(ties) == 1:
                    a, b = cup['losers'][r-1]
                    ties.append(dict(left=a, right=b, fixtures=[], winner=None, bye=False, third=True))
                for k, (tie, label) in enumerate(zip(ties, ('Final', 'Third place'))):
                    self.draw_tie(canvas, pg.Rect(x, 330+k*150, col-24, 48), tie, label)
                if cup['places']:
                    for k, club in enumerate(cup['places']):
                        cl = c.club(club)
                        text(f'{k+1}. {c.name_of(club)}', (x, 560+k*24), 14 if k == 0 else 13,
                             T.color_of(cl['color']), 'head')
                continue
            space = 510/len(ties)
            h = min(48, int(space)-2)
            for j, tie in enumerate(ties):
                self.draw_tie(canvas, pg.Rect(x, int(180+space*j+(space-h)/2), col-24, h), tie)
        p = CUP.CUP_PRIZES
        text(f'Prizes: winners {money(p[0])}, runners-up {money(p[1])}, third {money(p[2])}, fourth {money(p[3])}; '
             f'every tie won {money(CUP.CUP_ROUND_WIN)}. Each cup match: {money(CUP.CUP_TICKETS)} tickets, '
             f'{money(CUP.CUP_WIN)} to the winner.', (56, 716), 13, T.INK, 'head')
        text('A drawn tie goes to one sudden-death round (sd); drawn again, more damage goes through. '
             'Cup matches count in the cup stats, not the league tables.', (56, 740), 12, T.MUTED, 'head')

    # --- stats page (v0.66) ---------------------------------------------------------
    def open_stats(self):
        self.stats_season, self.stats_key, self.page, self.message = self.c.data['season'], None, 'stats', ''

    def season_label(self, season):
        if season == 'all': return 'All seasons'
        return f'Season {season}' + (' (now)' if season == self.c.data['season'] else '')

    def refresh_stats(self):
        """Rows for the stats view, rebuilt when the season shown or the results change."""
        c, season = self.c, self.stats_season
        key = (season, c.data['season'], c.matchday, sum(fx['result'] is not None for fx in c.fixtures), len(c.squad(c.control)))
        if key == self.stats_key: return
        self.stats_key = key
        lines = dict(c.season_lines(season))
        if season in ('all', c.data['season']):           # your current squad shows even before it has played
            for cid in c.squad(c.control):
                if cid not in lines: lines[cid] = dict(empty_line(), club=c.control)
        color = {club['id']: T.color_of(club['color']) for club in c.clubs}
        players = []
        for cid, t in lines.items():
            if cid not in c.people: continue
            club = t.get('club')
            mine = club == c.control if season != c.data['season'] else cid in c.squad(c.control)
            players.append(dict(id=cid, name=c.people[cid].name, club=club, club_name=c.name_of(club) if club else '',
                                color=color.get(club, T.MUTED), t=t, mine=mine))
        records, totals = c.club_records(season), c.club_totals(season)
        clubs = []
        for club in c.clubs:
            t = dict(totals.get(club['id']) or empty_line())
            t.update(records.get(club['id'], dict(played=0, won=0, drawn=0, lost=0)))
            clubs.append(dict(id=club['id'], name=club['name'], color=color[club['id']], t=t, mine=club['id'] == c.control))
        self.stats_view.set_data(players, clubs, self.season_label(season))

    def handle_stats(self, mouse):
        seasons = self.c.stat_seasons()+['all']
        i = seasons.index(self.stats_season) if self.stats_season in seasons else len(seasons)-2
        if self.season_prev.collidepoint(mouse): self.stats_season = seasons[max(0, i-1)]
        elif self.season_next.collidepoint(mouse): self.stats_season = seasons[min(len(seasons)-1, i+1)]
        else:
            out = self.stats_view.handle(mouse)
            if out and out[0] == 'profile' and out[1] in self.c.people: self.open_profile(out[1])
        return None

    def draw_stats(self, canvas):
        self.refresh_stats()
        seasons = self.c.stat_seasons()+['all']
        i = seasons.index(self.stats_season) if self.stats_season in seasons else 0
        canvas.button(self.season_prev, '<', size=15, align='center', enabled=i > 0)
        canvas.button(self.season_next, '>', size=15, align='center', enabled=i < len(seasons)-1)
        canvas.text(self.season_label(self.stats_season), ((self.season_prev.right+self.season_next.x)//2, 119), 15, T.INK,
                    'head', 'center')
        self.stats_view.draw(canvas)

    def round_text(self, done):
        """One line about a transfer round."""
        if not done: return ''
        deals, offers = len(done['deals']), done['offers']
        out = f'Transfer round: {deals} deal{"s" if deals != 1 else ""} between clubs, {len(done["listed"])} newly listed.'
        if offers: out += f' {offers} offer{"s" if offers != 1 else ""} for your players (Market > Your players).'
        return out

    # --- confirmation (v0.56) -------------------------------------------------------
    def confirm_lines(self):
        """(title, [(text, colour)], reason or None) for the open confirmation."""
        c, k = self.c, self.confirm
        if k['kind'] == 'delete':                                  # v0.66
            return (f'Delete {k["name"]}?'[:46],
                    [(f'{k["club"]}  /  season {k["season"]}', T.INK),
                     ('The save moves into the careers/deleted folder;', T.MUTED),
                     ('move it back from there to bring it back.', T.MUTED)], None)
        cash = c.club(c.control)['cash']
        if k['kind'] == 'close':                                   # v0.69: contracts ending at the close
            return (f'Close season {c.data["season"]}?',
                    [('These contracts end now. Renew one for a season, or let them go to free agency.', T.INK)], None)
        cid = k['player']
        ch = c.people[cid]
        if k['kind'] == 'renew':                                   # v0.69
            fee, now = c.renew_terms(cid)
            kk = c.contracts[cid]
            return (f'Renew {ch.name}?',
                    [(f'One more season, to season {kk["until"]+1}, at {money(fee)} a season '
                      f'(was {money(kk["fee"])}).', T.INK),
                     (f'Renewal fee now: {money(now)}; the season fee is paid when that season starts.', T.INK),
                     (f'Cash {money(cash)} -> {money(cash-now)}.', T.ACCENT)], c.can_renew(cid))
        if k['kind'] == 'buy':
            seller = c.club_of(cid)
            price = c.asking_price(cid) if seller else 0
            fee, now = c.signing_cost(ch, k['seasons'])
            reason = c.can_buy(cid, k['seasons'])
            n = k['seasons']
            lines = [(f'Transfer fee to {c.name_of(seller)}: {money(price)}'
                      + ('  (their list price)' if cid in c.listed else '  (not listed: their price)'), T.INK),
                     (f'Contract: {n} season{"s" if n > 1 else ""} at {money(fee)} a season; {money(now)} of it now.', T.INK),
                     (f'Pay now {money(price+now)}.  Cash {money(cash)} -> {money(cash-price-now)}.', T.ACCENT)]
            return f'Buy {ch.name}?', lines, reason
        if k['kind'] == 'accept':
            offer = next((o for o in c.offers.get(cid, []) if o['buyer'] == k['buyer']), None)
            reason = c.can_accept(cid, k['buyer'])
            price = offer['price'] if offer else 0
            size = len(c.squad(c.control))
            lines = [(f'{c.name_of(k["buyer"])} pays {money(price)} (standard fee {money(c.standard_fee(cid))}).', T.INK),
                     (f'{ch.name} leaves your squad now: {size} -> {size-1} players.', T.INK),
                     (f'Cash {money(cash)} -> {money(cash+price)}.', T.ACCENT)]
            return f'Sell {ch.name} to {c.name_of(k["buyer"])}?', lines, reason
        cost = c.release_cost(cid)
        lines = [(f'You pay the rest of the contract now: {money(cost)}.', T.INK),
                 (f'{ch.name} becomes a free agent that any club may sign.', T.INK),
                 (f'Cash {money(cash)} -> {money(cash-cost)}.', T.ACCENT)]
        return f'Release {ch.name}?', lines, c.can_release(cid)

    def handle_confirm(self, mouse):
        k = self.confirm
        if self.confirm_cancel.collidepoint(mouse):
            self.confirm = None
            return
        if k['kind'] == 'buy':
            for n, rect in self.confirm_lengths.items():
                if rect.collidepoint(mouse): k['seasons'] = n
        if k['kind'] == 'close':                                   # v0.69: Renew buttons, then Close season
            for cid, rect in zip(k['players'], self.renew_rows):
                if self.renew_button(rect).collidepoint(mouse) and self.c.can_renew(cid) is None:
                    paid = self.c.renew(cid)
                    self.save()
                    self.message = f'Renewed {self.c.people[cid].name}; paid {money(paid)} now.'
            if self.confirm_ok.collidepoint(mouse):
                self.confirm = None
                self.close_now()
            return
        if not self.confirm_ok.collidepoint(mouse) or self.confirm_lines()[2]: return     # Confirm is off
        if k['kind'] == 'renew':                                   # v0.69
            name = self.c.people[k['player']].name
            try:
                paid = self.c.renew(k['player'])
                self.message = f'Renewed {name} to season {self.c.contracts[k["player"]]["until"]}; paid {money(paid)} now.'
                self.save()
            except ValueError as exc:
                self.message = str(exc)
            self.confirm = None
            return
        if k['kind'] == 'delete':                                  # v0.66
            try:
                C.delete_save(k['path'])
                self.message = f'Deleted {k["name"]} (moved to careers/deleted).'
            except (OSError, ValueError) as exc:
                self.message = f'Could not delete: {exc}'
            self.confirm = None
            self.refresh_saves()
            return
        c, cid = self.c, k['player']
        name = c.people[cid].name
        try:
            if k['kind'] == 'buy':
                seller = c.name_of(c.club_of(cid))
                paid = c.buy(cid, k['seasons'])
                self.message = f'Bought {name} from {seller}; paid {money(paid)} now.'
                self.list_pick = None
            elif k['kind'] == 'accept':
                price = c.accept_offer(cid, k['buyer'])
                self.message = f'Sold {name} to {c.name_of(k["buyer"])} for {money(price)}.'
                self.mine_pick = None
            else:
                cost = c.release(cid)
                self.message = f'Released {name}; paid {money(cost)}.'
                self.mine_pick = None
        except ValueError as exc:
            self.message = str(exc)
            self.confirm = None
            return
        self.save()
        self.confirm = None
        if self.page == 'profile' and k['kind'] == 'buy': self.page = 'squad'

    def draw_confirm(self, canvas):
        title, lines, reason = self.confirm_lines()
        shade = pg.Surface(canvas.surface.get_size(), pg.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        canvas.surface.blit(shade, (0, 0))
        box = self.confirm_box
        canvas.rect(T.SURFACE, box, border_radius=12)
        canvas.rect(T.ACCENT, box, 2, border_radius=12)
        canvas.text(title[:46], (box.x+24, box.y+26), 22, T.INK, 'head')
        y = box.y+86
        for line, color in lines:
            canvas.text(line[:78], (box.x+24, y), 14, color, 'head')
            y += 30
        if self.confirm['kind'] == 'buy':
            canvas.text('CONTRACT LENGTH  (fee per season)', (424, 418), 11, T.MUTED, 'head')
            ch = self.c.people[self.confirm['player']]
            for n, rect in self.confirm_lengths.items():
                canvas.button(rect, '', active=n == self.confirm['seasons'], size=12, align='center')
                canvas.text(f'{n} season{"s" if n > 1 else ""}', (rect.centerx, rect.y+6), 12, T.INK, 'head', 'midtop')
                canvas.text(money(C.season_fee(ch, n)), (rect.centerx, rect.bottom-6), 12, T.INK, 'mono', 'midbottom')
        if self.confirm['kind'] == 'close': self.draw_close_rows(canvas)       # v0.69
        if reason: canvas.text(reason, (424, 540), 13, T.DANGER, 'head')
        canvas.button(self.confirm_ok, 'Delete' if self.confirm['kind'] == 'delete' else
                      'Close season' if self.confirm['kind'] == 'close' else 'Renew' if self.confirm['kind'] == 'renew'
                      else 'Confirm',
                      'danger' if self.confirm['kind'] == 'delete' else 'primary' if not reason else 'normal', size=16,
                      align='center', enabled=reason is None)
        canvas.button(self.confirm_cancel, 'Cancel', size=16, align='center')

    @staticmethod
    def renew_button(row):
        return pg.Rect(row.right-110, row.y, 110, row.h)

    def draw_close_rows(self, canvas):
        """v0.69: the close-season box: one row per expiring contract with its Renew button (or why not)."""
        c, text = self.c, canvas.text
        season = c.data['season']
        for cid, rect in zip(self.confirm['players'], self.renew_rows):
            ch = c.people[cid]
            y = rect.centery
            self.portrait_name(canvas, ch, 424, y, 21, 632, 14)
            k = c.contracts.get(cid)
            if k and k['until'] > season:
                text(f'renewed to season {k["until"]}', (rect.right, y), 13, T.GOOD, 'head', 'midright')
                continue
            if c.final_season(cid):
                text('retires: final season played', (rect.right, y), 13, T.MUTED, 'head', 'midright')
                continue
            fee, now = c.renew_terms(cid)
            text(f'{money(fee)}/season + {money(now)} now', (640, y), 12, T.MUTED, 'mono', 'midleft')
            reason = c.can_renew(cid)
            canvas.button(self.renew_button(rect), 'Renew',
                          'primary' if not reason else 'normal', size=13, align='center', enabled=reason is None)

    def buy_scout(self, club_id):
        try:
            paid = self.c.scout(club_id)
        except ValueError as exc:
            self.message = str(exc)
            return
        self.save()
        self.message = f'Scout report on {self.c.name_of(club_id)} for the rest of season {self.c.data["season"]}: paid {money(paid)}.'

    def own_busy(self):
        own = self.c.own_fixture() if self.c.phase == 'season' else None
        return own is not None and self.runner.busy(self.key(own))

    def handle_camp(self, mouse):
        for cid, rect in zip(self.c.squad(self.c.control), self.camp_rows):
            if rect.collidepoint(mouse): self.camp_pick = cid
        if self.camp_pick is None: return None
        for a, rect in self.attr_buttons.items():
            if rect.collidepoint(mouse) and a in C.CAMP_ATTRIBUTES: self.camp_attr = a
        if self.book_button.collidepoint(mouse) and self.camp_attr:
            if self.own_busy():
                self.message = 'Your match is being played; book the camp when it is over.'
                return None
            try:
                price = self.c.book_camp(self.camp_pick, self.camp_attr)
            except ValueError as exc:
                self.message = str(exc)
                return None
            self.save()
            k = self.c.camps[self.camp_pick]
            self.message = (f'{self.c.people[self.camp_pick].name} goes to camp: +{C.CAMP_BOOST} '
                            f'{self.camp_attr.replace("_", " ")}, matchdays {k["start"]+1}-{k["end"]}; paid {money(price)}.')
            self.camp_attr = None
        return None

    def handle_setups(self, mouse):
        """v1.14: the Load and Save buttons of the saved setups. Saving over a setup takes a second click."""
        c, sure = self.c, self.setup_sure
        self.setup_sure, self.setup_note = None, ''
        if len(c.club(c.control)['members']) != C.STARTERS: return False
        for i in range(C.SETUP_SLOTS):
            if self.setup_save[i].collidepoint(mouse):
                if c.setups[i] not in (None, c.current_setup()) and sure != i:
                    self.setup_sure, self.setup_note = i, f'Setup {i+1} is in use. Click Replace to save over it.'
                    return True
                c.save_setup(i)
                self.setup_note = f'Saved as setup {i+1}.'
            elif self.setup_load[i].collidepoint(mouse) and c.setups[i] is not None:
                name = lambda x: c.people[x].name if x in c.people else 'A player'
                changes = c.load_setup(i)
                self.setup_note = ' '.join([f'Loaded setup {i+1}.']+[f'{name(a)} has left: {name(b)} plays there.' for a, b in changes])
                self.selected = None
            else: continue
            self.save()
            return True
        return False

    def draw_setups(self, canvas):
        """v1.14: three slots, each showing the starters' class letters; hover for the players and roles."""
        c, tip = self.c, None
        ready = len(c.club(c.control)['members']) == C.STARTERS
        now = c.current_setup() if ready else None
        for i, (load, save) in enumerate(zip(self.setup_load, self.setup_save)):
            setup = c.setups[i]
            canvas.button(load, f'Load {i+1}' if setup else f'Setup {i+1}: empty', size=13, enabled=ready and setup is not None,
                          active=setup is not None and setup == now)
            for k, cls in enumerate(setup['classes'][:C.STARTERS] if setup else ()):
                canvas.text(CLASS_SHORT[cls], (load.x+92+k*20, load.centery), 13, CLASS_COLORS[cls], 'head', 'center')
            sure = self.setup_sure == i
            canvas.button(save, 'Replace' if sure else 'Save', 'danger' if sure else 'normal', size=12, align='center', enabled=ready)
            if setup and canvas.hover(load): tip = (load, setup)
        if self.setup_note: canvas.text(self.setup_note[:150], (1368, 776), 12, T.AMBER, 'head', 'bottomright')
        return tip

    def draw_setup_tip(self, canvas, tip):
        load, setup = tip
        roles = setup['roles'] or auto_roles(setup['classes'][:C.STARTERS])
        box = pg.Rect(load.x, load.bottom+6, 380, 142)
        canvas.rect(T.BG, box, border_radius=8)
        canvas.rect(T.BORDER_HI, box, 1, border_radius=8)
        squad = self.c.squad(self.c.control)
        for k, cid in enumerate(setup['players'][:C.STARTERS]):
            y, cls = box.y+18+k*21, setup['classes'][k]
            name = self.c.people[cid].name if cid in self.c.people else 'Unknown player'
            side = {'Top': ' top', 'Bottom': ' low'}.get(setup['sides'][k], '')
            canvas.text(fit_label(canvas, name, 13, 170), (box.x+12, y), 13, T.INK if cid in squad else T.DANGER, 'head', 'midleft')
            canvas.text(cls, (box.x+196, y), 13, CLASS_COLORS[cls], 'head', 'midleft')
            canvas.text(roles[k]+side, (box.x+286, y), 13, T.MUTED, 'head', 'midleft')
        rule = setup['focus'] if setup['focus'] in F.RULES else F.DEFAULT_RULE
        canvas.text(f'{"Your own roles" if setup["roles"] else "Auto roles"}  /  Focus fire: {F.LABELS[rule]}',
                    (box.x+12, box.y+126), 12, T.FAINT, 'head', 'midleft')

    def handle_squad(self, mouse):
        club = self.c.club(self.c.control)
        if self.handle_setups(mouse): return None
        if self.action_button.collidepoint(mouse):
            self.page, self.camp_pick, self.camp_attr, self.selected = 'camp', None, None, None
            return None
        if self.focus_button.collidepoint(mouse):
            self.c.cycle_focus()
            self.save()
            return None
        if self.auto_roles_button.collidepoint(mouse) and club.get('roles'):
            club.pop('roles', None), club.pop('partners', None)        # v0.65: back to Auto roles
            self.save()
            return None
        for slot, rect in enumerate(self.squad_rows):
            if slot >= len(club['members'])+len(club['bench']) or not rect.collidepoint(mouse): continue
            cls_rect = self.class_rect(rect)
            if slot < C.STARTERS and len(club['members']) == C.STARTERS and self.role_rect(rect).collidepoint(mouse):
                current = self.c.roles_of(self.c.control)[slot]
                self.c.set_role(slot, ROLES[(ROLES.index(current)+1) % len(ROLES)])
                self.save()
            elif self.name_rect(rect).collidepoint(mouse):
                self.selected = None
                self.open_profile((club['members']+club['bench'])[slot])
            elif cls_rect.collidepoint(mouse):
                current = (club['classes']+club['bench_classes'])[slot]
                self.c.set_class(slot, CLASSES[(CLASSES.index(current)+1) % len(CLASSES)])
                self.save()
            elif self.selected is None:
                self.selected = slot
            else:
                if self.selected != slot:
                    self.c.swap(self.selected, slot)
                    self.save()
                self.selected = None
        return None

    # --- market ------------------------------------------------------------------
    def open_market(self):
        self.page, self.market_page, self.market_pick, self.market_seasons = 'market', 0, None, 1

    def market_list(self):
        """Free agents in the chosen order (characters)."""
        c, people = self.c, self.c.people
        agents = [people[cid] for cid in c.data['free_agents'] if cid in people]
        q = self.market_query.strip().casefold()                   # v0.69: name or description, class, race
        if q: agents = [ch for ch in agents if q in ch.name.casefold() or q in (ch.description or '').casefold()]
        if self.market_class: agents = [ch for ch in agents if best_fit(ch) == self.market_class]
        if self.market_race: agents = [ch for ch in agents if species_of(ch.character_id) == self.market_race]
        key = dict(price=lambda ch: (-C.price_value(ch), ch.name.casefold()),
                   strength=lambda ch: (-C.strength(ch), ch.name.casefold()),
                   charisma=lambda ch: (-ch.attributes.get('charisma', 50), ch.name.casefold()),
                   name=lambda ch: ch.name.casefold())[self.market_sort]
        return sorted(agents, key=key)

    def handle_market(self, mouse):
        if self.market_tab != 'free': self.set_search(False)
        for k, rect in self.tab_buttons.items():
            if rect.collidepoint(mouse):
                self.market_tab = k
                return None
        return getattr(self, 'handle_market_'+self.market_tab)(mouse)

    def transfer_list(self):
        """Other clubs' listed players (characters), dearest first."""
        c = self.c
        ids = [cid for cid, l in c.listed.items() if l['club'] != c.control and cid in c.people]
        return [c.people[cid] for cid in sorted(ids, key=lambda x: (-c.listed[x]['ask'], x))]

    def handle_market_list(self, mouse):
        shown = self.transfer_list()[:MARKET_ROWS]
        for ch, rect in zip(shown, self.market_rows):
            if rect.collidepoint(mouse): self.list_pick = ch.character_id
        if self.list_pick not in self.c.listed: self.list_pick = None
        if self.list_pick and self.profile_button.collidepoint(mouse):
            self.open_profile(self.list_pick)
        elif self.list_pick and self.sign_button.collidepoint(mouse):
            self.confirm = dict(kind='buy', player=self.list_pick, seasons=1)
        return None

    def handle_market_mine(self, mouse):
        c = self.c
        for cid, rect in zip(c.squad(c.control), self.market_rows):
            if rect.collidepoint(mouse): self.mine_pick = cid
        cid = self.mine_pick
        if cid is None or c.club_of(cid) != c.control: return None
        for n, rect in self.pct_buttons.items():
            if rect.collidepoint(mouse):
                try:
                    ask = c.list_player(cid, n)
                except ValueError as exc:
                    self.message = str(exc)
                    return None
                self.save()
                got = len(c.offers.get(cid, []))
                self.message = (f'{c.people[cid].name} listed at {money(ask)}. '
                                + (f'{got} offer{"s" if got != 1 else ""} came in.' if c.phase == 'preseason' else
                                   'Clubs answer at the next matchday.'))
        if cid in c.listed and self.unlist_button.collidepoint(mouse):
            c.unlist(cid)
            self.save()
            self.message = f'{c.people[cid].name} is off the transfer list.'
        for offer, rect in zip(c.offers.get(cid, []), self.offer_rows):
            if rect.collidepoint(mouse): self.confirm = dict(kind='accept', player=cid, buyer=offer['buyer'])
        if self.release_button.collidepoint(mouse): self.confirm = dict(kind='release', player=cid)
        return None

    def handle_market_free(self, mouse):
        self.set_search(self.search_box.collidepoint(mouse))           # v0.69
        if self.mclass_button.collidepoint(mouse):
            order = [None]+list(CLASSES)
            self.market_class, self.market_page = order[(order.index(self.market_class)+1) % len(order)], 0
        if self.race_button.collidepoint(mouse):
            self.market_race, self.market_page = RACES[(RACES.index(self.market_race)+1) % len(RACES)], 0
        for k, rect in self.sort_buttons.items():
            if rect.collidepoint(mouse): self.market_sort, self.market_page = k, 0
        agents = self.market_list()
        pages = max(1, -(-len(agents)//MARKET_ROWS))
        if self.page_prev.collidepoint(mouse): self.market_page = max(0, self.market_page-1)
        if self.page_next.collidepoint(mouse): self.market_page = min(pages-1, self.market_page+1)
        shown = agents[self.market_page*MARKET_ROWS:(self.market_page+1)*MARKET_ROWS]
        for ch, rect in zip(shown, self.market_rows):
            if rect.collidepoint(mouse): self.market_pick = ch.character_id
        for n, rect in self.length_buttons.items():
            if rect.collidepoint(mouse): self.market_seasons = n
        if self.market_pick and self.profile_button.collidepoint(mouse):
            self.open_profile(self.market_pick)
            return None
        if self.c.drafting: return self.handle_draft(mouse)        # v0.65.2
        if self.sign_button.collidepoint(mouse) and self.market_pick:
            ch = self.c.people[self.market_pick]
            try:
                cost = self.c.sign(self.c.control, ch.character_id, self.market_seasons)
            except ValueError as exc:
                self.message = str(exc)
                return None
            self.save()
            n = self.market_seasons
            self.message = f'Signed {ch.name} for {n} season{"s" if n > 1 else ""}; paid {money(cost)} now.'
            self.market_pick = None
        return None

    def class_rect(self, row):
        return pg.Rect(row.x+470, row.y+10, 150, 30)

    def handle_draft(self, mouse):
        """v0.65.2: on your turn, draft the picked player, pass this round, or say you are done."""
        c = self.c
        if c.draft_turn() != c.control: return None
        try:
            if self.draft_button.collidepoint(mouse) and self.market_pick:
                ch = c.people[self.market_pick]
                made = c.draft_pick(ch.character_id, self.market_seasons)
                self.message = f'You drafted {ch.name}. '+self.draft_text(made)
                self.market_pick = None
            elif self.pass_button.collidepoint(mouse):
                made = c.draft_pass()
                self.message = 'You passed this round. '+self.draft_text(made)
            elif self.done_button.collidepoint(mouse):
                made = c.draft_pass(done=True)
                self.message = 'You are done drafting. '+self.draft_text(made)
            else:
                return None
        except ValueError as exc:
            self.message = str(exc)
            return None
        self.save()
        return None

    def draft_text(self, made):
        """What happened after your turn, in one line."""
        c = self.c
        if not c.drafting: return f'The draft is over ({len(c.draft["log"])} picks). The market is open; start the season from the hub.'
        last = ', '.join(f'{c.name_of(e["club"])}: {c.people[e["player"]].name}' for e in made[-3:])
        return f'{len(made)} picks since. Your turn in round {c.draft["round"]}.' + (f' Last: {last}.' if last else '')

    # --- drawing -----------------------------------------------------------------
    def draw(self, canvas, world=None):
        canvas.text('Career', (56, 70), 32, T.INK, 'head')
        getattr(self, 'draw_'+self.page)(canvas)
        label = {'profile': 'Back', 'squad': 'Back to season', 'market': 'Back to season', 'club': 'Back to season',
                 'camp': 'Back to squad', 'stats': 'Back to season', 'fame': 'Back to season', 'cup': 'Back to season',
                 'report': 'Back to season',
                 'news': 'Back to season' if self.news_from == 'hub' else 'Back to Hall of Fame'}
        if self.page != 'awards': canvas.button(self.back, label.get(self.page, 'Back to menu'), size=15)
        if self.message and self.page == 'hub':          # v1.7: above the hub's buttons, not under them
            for i, part in enumerate(textwrap.wrap(self.message, 84)[:2]):
                canvas.text(part, (782, 744+i*18), 12, T.AMBER, 'mono', 'midleft')
        elif self.message and self.page != 'squad':      # the squad page has its own buttons there
            canvas.text(self.message[:105], (310, 800), 12, T.AMBER, 'mono', 'midleft')
        if self.confirm is not None: self.draw_confirm(canvas)

    def draw_saves(self, canvas):
        text = canvas.text
        text(f'Manage one club through the {C.LEAGUE_NAME}, season after season. Your saved teams join as clubs.', (56, 113), 16, T.MUTED)
        canvas.panel((56, 140, 640, 620), title='Saved careers')
        if not self.save_list: text('None yet. Make a new league on the right.', (72, 190), 14, T.FAINT, 'head')
        for i, rect in enumerate(self.save_rows):
            if i >= len(self.save_list): break
            _, name, season, club = self.save_list[i]
            canvas.button(rect, '', size=13)
            text(name, (rect.x+14, rect.centery), 14, T.INK, 'head', 'midleft')
            text(f'{club}  /  season {season}'[:34], (rect.right-92, rect.centery), 12, T.MUTED, 'head', 'midright')
            canvas.button(self.delete_rects[i], 'Delete', 'danger', size=12, align='center')
        canvas.panel((728, 140, 656, 620), title='New career')
        label = lambda value, y: text(value, (744, y), 12, T.MUTED, 'head')
        label('LEAGUES', 176)
        for n, rect in self.tier_buttons.items():
            canvas.button(rect, ('One league', 'Two of 8', 'Three of 8', 'Four of 8')[n-1], active=self.tiers == n,
                          size=14, align='center')
        label('CLUBS IN THE LEAGUE' if self.tiers == 1 else f'CLUBS: {self.tiers*C.TIER_SIZE}, 8 IN EACH LEAGUE', 240)
        for n, rect in self.count_buttons.items():
            canvas.button(rect, str(n), active=self.tiers == 1 and n == self.clubs, size=15, align='center',
                          enabled=self.tiers == 1)
        label('MATCHES', 304)
        canvas.button(self.league_buttons[False], 'Single: meet once', active=not self.double, size=14, align='center')
        canvas.button(self.league_buttons[True], 'Double: home and away', active=self.double, size=14, align='center')
        label('MODE', 368)
        for v, rect in self.mode_buttons.items():
            canvas.button(rect, MODE_LABELS[v], active=v == self.mode, size=14, align='center')
        label('FORMAT', 432)
        for v, rect in self.format_buttons.items():
            canvas.button(rect, FORMAT_LABELS[v], active=v == self.format, size=14, align='center')
        label('INJURIES', 496)
        canvas.button(self.injury_buttons[True], f'On: up to {C.INJURY_CAP} injured at a time', active=self.injuries, size=13, align='center')
        canvas.button(self.injury_buttons[False], 'Off', active=not self.injuries, size=14, align='center')
        label('SQUADS', 560)
        canvas.button(self.start_buttons['drafted'], 'Drafted for every club', active=self.start == 'drafted', size=14, align='center')
        canvas.button(self.start_buttons['empty'], 'Empty: build from scratch', active=self.start == 'empty', size=14, align='center')
        n = len(self.roster())
        clubs = self.tiers*C.TIER_SIZE if self.tiers > 1 else self.clubs
        try:
            bench = C.bench_size(clubs, n)
        except ValueError as exc:
            text(str(exc), (744, 580), 13, T.DANGER, 'head')
            return
        presets = min(clubs, len(self.store.teams))
        days = (clubs//self.tiers-1)*(2 if self.double else 1)
        letters = 'ABCD'[:self.tiers]
        prizes = ', '.join(f'{money(C.league_prize(1, C.TIER_SIZE if self.tiers > 1 else clubs, t))}'
                           + (f' in {letters[t]}' if self.tiers > 1 else '') for t in range(self.tiers))
        market = min(n-clubs*(5+bench), C.FA_START)
        if self.start == 'empty':
            lines = [f'The same {clubs} clubs (your saved teams too), all empty. {min(n, clubs*(5+bench)+C.FA_START)} of the {n} characters start as free agents.',
                     f'Each club has {money(C.EMPTY_CASH)} for {C.SQUAD_MIN}-{C.SQUAD_MAX} players, season 1 fees included.',
                     'A draft: one player a round per club, yours too, in a new random order every round.',
                     f'Computer clubs renew one player a season. The market is cut back to {C.FA_CAP} when a season starts.',
                     ('Leagues are drawn at random. ' if self.tiers > 1 else '')+f'{days} matchdays a season. Champions win {prizes}.']
        else:
            lines = [f'{presets} of your saved teams join as clubs; {clubs-presets} more clubs are added.',
                     f'Squads: 5 starters + {bench} on the bench. {market} free agents at first; {C.FA_TRICKLE} more arrive each season.',
                     f'Computer clubs renew one player a season. The market is cut back to {C.FA_CAP} when a season starts.',
                     (f'The strongest 8 start in League A, the next 8 in B. The top {C.MOVERS} of each lower league go up, '
                      f'the bottom {C.MOVERS} go down.' if self.tiers > 1 else 'You pick your club next.'),
                     f'{days} matchdays a season. Champions win {prizes}.']
            if bench < C.BENCH:
                lines.append(f'{clubs} clubs x {C.STARTERS+C.BENCH} players is more than the {n} characters, so benches hold {bench}.')
        for k, line in enumerate(lines):
            text(line, (744, 628+k*17), 12, T.AMBER if 'more than the' in line else T.INK, 'head')
        canvas.button(self.create_button, 'Make the league', 'primary', size=17, align='center')

    def club_line(self, canvas, club, rect, by_id, hot=False, on=False):
        color = T.color_of(club['color'])
        canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if hot else T.RAISED), rect, border_radius=8)
        canvas.rect(T.ACCENT if on else T.BORDER, rect, 1, border_radius=8)
        canvas.rect(color, (rect.x+10, rect.y+10, 5, rect.h-20), border_radius=2)
        if rect.w < 400:                         # v1.4: four columns of 8
            canvas.text(club['name'][:24], (rect.x+24, rect.y+8), 15, color, 'head')
            canvas.text('your saved team' if club['source'] == 'preset' else 'new club', (rect.x+24, rect.y+29), 10, T.MUTED, 'head')
            x = rect.x+30
            for cls in club['classes']:
                canvas.text(CLASS_SHORT[cls], (x, rect.y+50), 12, CLASS_COLORS[cls], 'head', 'center')
                x += 19
            if not club['members']:
                canvas.text(f'empty / {money(club["cash"])}', (rect.right-10, rect.y+50), 11, T.MUTED, 'mono', 'midright')
            else:
                strength = sum(C.strength(by_id[c]) for c in club['members'])/len(club['members'])
                canvas.text(f'{strength:.1f}', (rect.right-10, rect.y+50), 12, T.INK, 'mono', 'midright')
            return
        canvas.text(club['name'], (rect.x+26, rect.y+10), 18, color, 'head')
        tag = 'your saved team' if club['source'] == 'preset' else 'new club'
        if self.c is not None and self.c.tiers > 1: tag = f'{C.TIER_NAMES[club.get("tier", 0)]}  /  {tag}'
        canvas.text(f'{tag}  /  kit {club["trim"] or "Dark"} {club["pattern"] or "stripe"}', (rect.x+26, rect.y+38), 11, T.MUTED, 'head')
        x = rect.x+300
        for cls in club['classes']:
            canvas.text(CLASS_SHORT[cls], (x, rect.centery), 14, CLASS_COLORS[cls], 'head', 'center')
            x += 22
        if not club['members']:                  # v0.65: an empty-squads start
            canvas.text(f'empty squad  /  {money(club["cash"])} to build it', (rect.right-16, rect.centery), 13, T.MUTED, 'mono', 'midright')
            return
        strength = sum(C.strength(by_id[c]) for c in club['members'])/len(club['members'])
        canvas.text(f'strength {strength:.1f}', (rect.right-16, rect.centery), 13, T.INK, 'mono', 'midright')

    def pick_order(self):
        """Clubs as the pick page shows them: one column per league, League A on the left."""
        return sorted(self.c.clubs, key=lambda club: club.get('tier', 0))

    def draw_pick(self, canvas):
        where = f'  Columns: League A to {"ABCD"[self.c.tiers-1]}.' if self.c.tiers > 1 else ''
        canvas.text(f'{len(self.c.clubs)} clubs. Pick the one you will manage; the computer runs the rest.{where}', (56, 113), 16, T.MUTED)
        by_id = self.by_id()
        cards = self.club_cards()
        if self.c.tiers > 2:
            for t in range(self.c.tiers):
                canvas.text(C.TIER_NAMES[t].upper(), (cards[8*t].x+4, 134), 11, T.ACCENT, 'head')
        for i, club in enumerate(self.pick_order()):
            rect = cards[i]
            self.club_line(canvas, club, rect, by_id, canvas.hover(rect), club['id'] == self.chosen)
        label = f'Manage {self.c.name_of(self.chosen)}' if self.chosen else 'Pick a club'
        canvas.button(self.manage_button, label, 'primary' if self.chosen else 'normal', size=16, align='center',
                      enabled=bool(self.chosen))

    def result_text(self, fx):
        r = fx['result']
        if r is None: return None
        score = r.get('points', r['survivors'])
        return f'{score[0]} - {score[1]}'

    def shown_tier(self):
        """The league in the hub table: the one picked with the A-D buttons, else your own (in the pre-season the
        one you finished last season in)."""
        c = self.c
        if c.tiers == 1: return 0
        if self.view_tier is not None: return self.view_tier
        if c.phase == 'preseason' and c.data['history']:
            tables = c.data['history'][-1].get('tables') or []
            return next((t for t, rows in enumerate(tables) if any(r['club'] == c.control for r in rows)), 0)
        return c.tier_of(c.control)

    def table_rows_shown(self):
        c, tier = self.c, self.shown_tier()
        if c.phase == 'preseason' and c.data['history']:
            last = c.data['history'][-1]
            return (last.get('tables') or [last['table']])[min(tier, len(last.get('tables') or [1])-1)]
        return c.table(tier)

    def draw_hub(self, canvas):
        c, text = self.c, canvas.text
        mine = c.club(c.control)
        pre = c.phase == 'preseason'
        day = min(c.matchday+1, c.matchdays)
        league = f'  /  {C.TIER_NAMES[mine.get("tier", 0)]}' if c.tiers > 1 else ''
        head = (f'{mine["name"]}{league}  /  pre-season {c.data["season"]}' if pre else
                f'{mine["name"]}{league}  /  season {c.data["season"]}  /  matchday {day} of {c.matchdays}  /  '
                f'{MODE_LABELS[c.data["settings"]["mode"]]}, {FORMAT_LABELS[c.data["settings"]["format"]].lower()}')
        text(head, (56, 113), 16, T.MUTED)
        text(f'cash {money(mine["cash"])}', (1384, 113), 16, T.DANGER if mine['cash'] < 0 else T.GOOD, 'mono', 'topright')
        # League table (the last final table during the pre-season). A row opens the club's page.
        rows = self.table_rows_shown()
        tier = self.shown_tier()
        name = C.TIER_NAMES[tier] if c.tiers > 1 else C.LEAGUE_NAME
        canvas.panel((56, 140, 700, 620), title=f'{name}  -  season {c.data["season"]-1} final' if pre and c.data['history'] else name)
        for t, rect in self.tier_view_buttons().items():
            canvas.button(rect, C.TIER_NAMES[t], active=t == tier, size=12, align='center')
        cols = (('#', 80), ('Club', 112), ('P', 420), ('W', 470), ('D', 520), ('L', 570), ('Diff', 640), ('Pts', 720))
        for name, x in cols:
            text(name, (x, 184), 11, T.MUTED, 'head', 'midright' if name not in ('#', 'Club') else 'midleft')
        for k, row in enumerate(rows):
            y = 196+k*ROW
            club = c.club(row['club'])
            own = row['club'] == c.control
            if own: canvas.rect(T.ACCENT_SOFT, (66, y, 680, ROW-4), border_radius=6)
            elif canvas.hover(self.table_rows[k]): canvas.rect(T.HOVER, (66, y, 680, ROW-4), border_radius=6)
            canvas.rect(T.color_of(club['color']), (100, y+8, 4, ROW-20), border_radius=2)
            vals = (str(k+1), club['name'], row['played'], row['won'], row['drawn'], row['lost'],
                    f'{row["sdiff"]:+d}', row['points'])
            for (name, x), v in zip(cols, vals):
                anchor = 'midleft' if name in ('#', 'Club') else 'midright'
                text(str(v), (x, y+(ROW-4)//2), 14 if name != 'Pts' else 15, T.INK if own or name == 'Pts' else T.MUTED,
                     'head' if name == 'Club' else 'mono', anchor)
        self.spot_rows = []
        if len(rows) <= SPOT.TABLE_ROOM:                                 # v1.2: the spotlight
            scope = C.TIER_NAMES[tier] if c.tiers > 1 else C.LEAGUE_NAME
            self.draw_spotlight(canvas, SPOT.build(c, {row['club'] for row in rows}, scope), 196+len(rows)*ROW+14)
        if pre:
            self.draw_preseason(canvas)
        else:
            self.draw_matchday(canvas)
        canvas.button(self.saves_button, 'Saved careers', size=15, align='center')
        canvas.button(self.stats_button, 'Stats', size=15, align='center')
        canvas.button(self.fame_button, 'Hall of Fame', size=15, align='center')
        canvas.button(self.cup_button, CUP.CUP_NAME, size=15, align='center', enabled=c.cup is not None)

    def draw_spotlight(self, canvas, spot, y0):
        """v1.2: one angle on the season's stats under a short table (see spotlight.py). Click a row for the profile."""
        if not spot: return
        c, text = self.c, canvas.text
        canvas.line(T.BORDER, (72, y0), (740, y0), 1)
        text('SPOTLIGHT', (72, y0+12), 11, T.ACCENT, 'head')
        text(spot['title'], (72, y0+28), 19, T.INK, 'head')
        text(spot['unit'], (600, y0+42), 11, T.MUTED, 'head', 'midright')
        text(spot['extra'], (732, y0+42), 11, T.MUTED, 'head', 'midright')
        top = max(abs(r['value']) for r in spot['rows']) or 1
        for i, r in enumerate(spot['rows']):
            y = y0+58+i*34
            rect = pg.Rect(66, y, 680, 30)
            self.spot_rows.append((r['id'], rect))
            club = c.club(r['club'])
            own = r['club'] == c.control
            if own: canvas.rect(T.ACCENT_SOFT, rect, border_radius=6)
            elif canvas.hover(rect): canvas.rect(T.HOVER, rect, border_radius=6)
            text(str(i+1), (80, y+15), 14, T.MUTED, 'mono', 'midleft')
            canvas.rect(T.color_of(club['color']), (100, y+6, 4, 18), border_radius=2)
            self.portrait_name(canvas, c.people[r['id']], 112, y+15, 26, 294, 14)
            if r['cls']: text(r['cls'], (300, y+15), 12, CLASS_COLORS[r['cls']], 'head', 'midleft')
            text(club['name'][:21], (378, y+15), 12, T.MUTED, 'head', 'midleft')
            canvas.rect(T.RAISED, (520, y+24, 80, 3))
            canvas.rect(T.ACCENT, (520, y+24, max(1, int(80*abs(r['value'])/top)), 3))
            text(r['text'], (600, y+12), 14, T.INK, 'mono', 'midright')
            text(r['extra'], (732, y+15), 13, T.MUTED, 'mono', 'midright')
        text(spot['note'], (72, y0+236), 11, T.FAINT, 'head')

    def newcomer_note(self):
        """v1.4: ' (16 new)' when new free agents arrived at the close of last season."""
        new = self.c.data.get('newcomers') or {}
        return f' ({len(new["players"])} new)' if new.get('season') == self.c.data['season']-1 and new.get('players') else ''

    def draw_preseason(self, canvas):
        c, text = self.c, canvas.text
        mine = c.control
        size = len(c.squad(mine))
        canvas.panel((780, 140, 604, 300), title=f'Pre-season {c.data["season"]}')
        names = [c.people[cid].name for cid in c.data.get('ended', []) if cid in c.people]
        ended = ', '.join(names) if names else 'none'
        last = c.data['history'][-1] if c.data['history'] else {}
        moves = []
        if c.tiers > 1 and last:
            now = c.tier_of(mine)
            pairs = last.get('moves') or [dict(tier=0, up=last.get('promoted', []), down=last.get('relegated', []))]
            for m in pairs:                      # v1.4: the moves into and out of your league
                if now not in (m['tier'], m['tier']+1): continue
                moves.append((f'{C.TIER_NAMES[m["tier"]]}/{"ABCD"[m["tier"]+1]}: up {", ".join(c.name_of(x) for x in m["up"])}; '
                              f'down {", ".join(c.name_of(x) for x in m["down"])}.', T.MUTED))
            moves.append((f'You play in {C.TIER_NAMES[now]} this season.', T.ACCENT))
        r = c.data.get('retirements') or {}
        if r.get('season') == c.data['season']-1 and r.get('players'):      # v0.69: who retired at the close
            own_gone = [c.people[x].name for x in r['players'] if c.retired[x]['club'] == mine]
            moves = moves+[(f'Retired after season {r["season"]}: {len(r["players"])} players'
                            + (f', yours: {", ".join(own_gone)}.' if own_gone else '.'), T.AMBER)]
        lines = moves+[(f'Your contracts that ended: {ended}', T.INK),
                 (f'Your squad: {size} players (needs {C.SQUAD_MIN} to {C.SQUAD_MAX}).', T.INK if size >= C.SQUAD_MIN else T.AMBER),
                 (f'Fees due when the season starts: {money(c.committed(mine))}.', T.INK),
                 ((f'{len(c.data["free_agents"])} free agents.'+(' The draft is on.' if c.drafting else ' The draft is over; the market is open.'))
                  if c.draft else (f'{len(c.data["free_agents"])} free agents{self.newcomer_note()}. '
                                   'You pick first: computer clubs sign when you start.'
                                   + (f' After that, {C.FA_CAP} stay.' if len(c.data['free_agents']) > C.FA_CAP else '')), T.MUTED)]
        balance = class_balance(c.club(mine)['classes']+c.club(mine)['bench_classes']) if size else ''
        if balance: lines.append((balance, T.AMBER))                   # v0.65
        grew = growth_text(c, c.squad(mine))
        if grew: lines.insert(len(moves)+1, (grew, T.GOOD))
        listed = len(self.transfer_list())
        offers = sum(len(c.offers.get(x, [])) for x in c.squad(mine))
        if listed or offers:
            lines.append((f'Transfer list: {listed} for sale' + (f'; {offers} offers for your players.' if offers else '.'), T.MUTED))
        wrapped = [(textwrap.wrap(line, 70)[:3], color) for line, color in lines]
        room = 252/max(1, sum(21*len(parts)+5 for parts, _ in wrapped))      # v1.7: a long list closes up to fit the panel
        step, gap = (21, 5) if room >= 1 else (max(15, int(21*room)), 5*room)
        y = 180
        for parts, color in wrapped:
            for part in parts:
                text(part, (796, round(y)), 14 if step > 17 else 13, color, 'head')
                y += step
            y += gap
        canvas.panel((780, 456, 604, 196), title='Your squad')
        nxt = c.data['season']
        if c.drafting:                                             # v0.65.2: the draft is on
            d = c.draft
            text(f'Draft round {d["round"]}: your pick ({d["pos"]+1} of {len(d["order"])}). {len(d["log"])} picks so far.',
                 (796, 500), 14, T.ACCENT, 'head')
            text('One free agent a round per club, in a new random order every round.', (796, 524), 13, T.MUTED, 'head')
            canvas.button(self.squad_button, 'Squad', size=15, align='center')
            canvas.button(self.market_button, 'Draft', 'primary', size=15, align='center')
            canvas.button(self.next_button, f'Finish the draft to start season {nxt}', size=15, align='center', enabled=False)
            return
        text('Sign free agents in the market, or set your lineup.', (796, 500), 14, T.MUTED, 'head')
        canvas.button(self.squad_button, 'Squad', size=15, align='center')
        canvas.button(self.market_button, 'Market', 'primary' if size < C.SQUAD_MIN else 'normal', size=15, align='center')
        if size >= C.SQUAD_MIN:
            canvas.button(self.next_button, f'Start season {nxt}', 'primary', size=17, align='center')
        elif c.cheapest_affordable(mine) is not None:
            canvas.button(self.next_button, f'Sign {C.SQUAD_MIN-size} more to start season {nxt}', size=15, align='center',
                          enabled=False)
        else:
            canvas.button(self.next_button, f'Start season {nxt} (the league adds the cheapest players)', 'primary',
                          size=15, align='center')

    def draw_matchday(self, canvas):
        c, text = self.c, canvas.text
        over = c.season_over()
        shown = c.matchday
        r_cup = c.cup_round_of_day(shown)                                  # v0.68: a cup day
        canvas.panel((780, 140, 604, 300), title=f'Matchday {shown+1}' + (
            f'  -  {CUP.CUP_NAME}: {c.cup_round_name(r_cup)}' if r_cup is not None else ''))
        own = c.own_fixture()
        day = c.day_fixtures(shown)
        if len(day) > 8:                         # v1.4: yours, then your league's, then the rest as a count
            mine_tier = c.tier_of(c.control)
            day = sorted(day, key=lambda i: (i != own, c.fixtures[i].get('tier', 0) != mine_tier))
            rest = day[7:]
            done = sum(c.fixtures[i]['result'] is not None for i in rest)
            busy = sum(self.runner.busy(self.key(i)) for i in rest)
            text(f'+ {len(rest)} more matches: {done} played, {busy} playing', (1080, 182+7*31), 13, T.MUTED, 'head', 'center')
            day = day[:7]
        for k, i in enumerate(day):
            fx = c.fixtures[i]
            y = 182+k*31
            if i == own: canvas.rect(T.ACCENT_SOFT, (790, y-12, 584, 26), border_radius=6)
            if c.is_cup(fx):
                k = fx['cup']
                tag = 'SD' if k.get('decider') else ('3rd' if k['slot'] == 'third' else 'Cup')
                text(tag, (800, y), 10, T.AMBER, 'head', 'midleft')
            elif c.tiers > 1: text('ABCD'[fx.get('tier', 0)], (800, y), 11, T.FAINT, 'head', 'midleft')
            text(c.name_of(fx['left']), (1040, y), 14, T.INK, 'head', 'midright')
            score = self.result_text(fx)
            if score is None: score = 'playing' if self.runner.busy(self.key(i)) else ('you' if i == own else 'waiting')
            text(score, (1080, y), 13, T.GOOD if fx['result'] else T.MUTED, 'mono', 'center')
            text(c.name_of(fx['right']), (1120, y), 14, T.INK, 'head', 'midleft')
            text(MAPS[fx['arena']][0], (1366, y), 10, T.FAINT, 'head', 'midright')
        # Your match.
        canvas.panel((780, 456, 604, 196), title='Your match')
        if over:
            champ = c.table(0)[0]['club']
            text(f'Season {c.data["season"]} is over. Champions: {c.name_of(champ)}', (796, 500), 18, T.GOOD, 'head')
            mine_tier = c.tier_of(c.control)
            table = c.table(mine_tier)
            place = next(k for k, row in enumerate(table) if row['club'] == c.control)+1
            where = f' in {C.TIER_NAMES[mine_tier]}' if c.tiers > 1 else ''
            text(f'{c.name_of(c.control)} finished {place}. of {len(table)}{where}: prize '
                 f'{money(C.league_prize(place, len(table), mine_tier))}.', (796, 532), 15, T.INK, 'head')
            if c.tiers > 1:
                move = (f'Promoted to {C.TIER_NAMES[mine_tier-1]}!' if mine_tier > 0 and place <= C.MOVERS else
                        f'Relegated to {C.TIER_NAMES[mine_tier+1]}.' if mine_tier < c.tiers-1 and place > len(table)-C.MOVERS else '')
                if move: text(move, (796, 558), 15, T.GOOD if 'Promoted' in move else T.AMBER, 'head')
        elif own is None:
            text('No match for your club this matchday.' if r_cup is None else
                 f'No cup match for your club today: {c.cup_status(c.control).lower()}', (796, 500), 15, T.MUTED, 'head')
        else:
            fx = c.fixtures[own]
            side = 0 if fx['left'] == c.control else 1
            opponent = c.name_of(fx['right'] if side == 0 else fx['left'])
            text(f'vs {opponent}', (796, 496), 20, T.INK, 'head')
            if c.is_cup(fx): text(c.fixture_label(fx).split(' - ', 1)[1], (1368, 500), 13, T.AMBER, 'head', 'topright')
            text(f'{MAPS[fx["arena"]][0]}  /  you play on the {"left" if side == 0 else "right"}', (796, 530), 13, T.MUTED, 'head')
            busy = self.runner.busy(self.key(own))
            if fx['result'] is not None:
                r = fx['result']
                verdict = 'Draw' if r['winner'] is None else ('Won' if r['winner'] == side else 'Lost')
                text(f'{verdict}  {self.result_text(fx)}', (796, 556), 16, T.GOOD if verdict == 'Won' else T.AMBER, 'head')
                parts = (fx.get('income') or [{}, {}])[side]
                if parts:
                    detail = ', '.join(f'{k} {money(v)}' for k, v in parts.items() if v)
                    text(f'+{money(sum(parts.values()))}  ({detail})', (1368, 556), 12, T.MUTED, 'mono', 'topright')
            elif busy:
                text('Playing in the background...', (796, 556), 14, T.AMBER, 'head')
            note = injury_note(c, c.control, fx['matchday'])          # v0.58
            if note and fx['result'] is None: text(note[:84], (796, 572), 12, T.DANGER, 'head')
            if fx['result'] is None and not busy:
                canvas.button(self.watch, 'Watch match', 'primary', size=15, align='center')
                canvas.button(self.instant, 'Play instantly', size=15, align='center')
        if not over:
            canvas.button(self.squad_button, 'Squad', size=15, align='center')
            canvas.button(self.market_button, 'Market', size=15, align='center')
            canvas.button(self.report_button, 'Scout report', size=12, align='center',      # v0.69
                          enabled=SC.next_opponent(c)[0] is not None)
        # Next.
        if over:
            canvas.button(self.next_button, f'Close season {c.data["season"]}: prize money, contracts end', 'primary',
                          size=17, align='center')
        elif c.day_done():
            last = c.matchday >= c.matchdays-1
            canvas.button(self.next_button, 'See the final table' if last else f'Next matchday ({c.matchday+2})',
                          'primary', size=17, align='center', enabled=not last)
        else:
            left = sum(c.fixtures[i]['result'] is None for i in c.day_fixtures())
            failed = len(self.failed_today())
            if failed:                                      # v1.14.1
                canvas.button(self.next_button, f'Try {failed} failed match{"es" if failed > 1 else ""} again', 'primary',
                              size=15, align='center')
                return
            canvas.button(self.next_button, f'{left} match{"es" if left != 1 else ""} still to play', size=15,
                          align='center', enabled=False)

    def draw_market(self, canvas):
        c, text = self.c, canvas.text
        mine = c.club(c.control)
        size = len(c.squad(c.control))
        listed = len(self.transfer_list())
        offers = sum(len(c.offers.get(x, [])) for x in c.squad(c.control))
        labels = dict(free='Free agents', list=f'Transfer list ({listed})',
                      mine=f'Your players'+(f' ({offers} offers)' if offers else ''))
        for k, rect in self.tab_buttons.items():
            canvas.button(rect, labels[k], active=k == self.market_tab, size=13, align='center')
        text(f'cash {money(mine["cash"])}   squad {size}/{C.SQUAD_MAX}', (1384, 113), 16,
             T.DANGER if mine['cash'] < 0 else T.GOOD, 'mono', 'topright')
        getattr(self, 'draw_market_'+self.market_tab)(canvas)

    def draw_market_free(self, canvas):
        c, text = self.c, canvas.text
        agents = self.market_list()
        pages = max(1, -(-len(agents)//MARKET_ROWS))
        self.market_page = min(self.market_page, pages-1)
        d = c.draft if c.drafting else None
        title = (f'Draft round {d["round"]}: your pick ({d["pos"]+1} of {len(d["order"])})  /  free agents ({len(agents)})'
                 if d else f'Free agents ({len(agents)})')
        canvas.panel((56, 140, 860, 620), title=title)
        for k, rect in self.sort_buttons.items():
            canvas.button(rect, k.capitalize(), active=k == self.market_sort, size=12, align='center')
        canvas.input(self.search_box, self.market_query, 'Search name or series', self.search_focus)     # v0.69
        canvas.button(self.mclass_button, f'Class: {self.market_class or "all"}', active=bool(self.market_class), size=12,
                      align='center')
        canvas.button(self.race_button, f'Race: {self.market_race or "all"}', active=bool(self.market_race), size=12,
                      align='center')
        cols = (('Name', 107, 'midleft'), ('Best class', 296, 'midleft'), ('2nd best', 426, 'midleft'), ('Strength', 600, 'midright'),
                ('Charisma', 680, 'midright'), ('Value', 750, 'midright'), ('Fee / season', 890, 'midright'))
        for name, x, anchor in cols:
            text(name, (x, 206), 11, T.MUTED, 'head', anchor)
        if not agents: text('Nobody matches the search and filters.', (80, 240), 14, T.FAINT, 'head')
        days = c.season_days
        shown = agents[self.market_page*MARKET_ROWS:(self.market_page+1)*MARKET_ROWS]
        for ch, rect in zip(shown, self.market_rows):
            on = ch.character_id == self.market_pick
            canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if canvas.hover(rect) else T.RAISED), rect, border_radius=6)
            y = rect.centery
            best, second = top_classes(ch)[:2]
            final = c.final_season(ch.character_id)                    # v0.69: retires after the coming season
            self.portrait_name(canvas, ch, 71, y, 27, 254 if final else 286, 14)
            if final: text('final', (288, y), 10, T.AMBER, 'head', 'midright')
            text(f'{best} {fit(ch, best):.0f}', (296, y), 13, CLASS_COLORS[best], 'head', 'midleft')
            text(f'{second} {fit(ch, second):.0f}', (426, y), 13, CLASS_COLORS[second], 'head', 'midleft')
            text(f'{C.strength(ch):.1f}', (600, y), 13, T.INK, 'mono', 'midright')
            text(str(ch.attributes.get('charisma', 50)), (680, y), 13, T.INK, 'mono', 'midright')
            text(f'{C.price_value(ch):.1f}', (750, y), 13, T.MUTED, 'mono', 'midright')
            text(money(C.season_fee(ch)), (890, y), 13, T.INK, 'mono', 'midright')
        canvas.button(self.page_prev, 'Previous', size=13, align='center', enabled=self.market_page > 0)
        canvas.button(self.page_next, 'Next', size=13, align='center', enabled=self.market_page < pages-1)
        text(f'page {self.market_page+1} of {pages}', (290, 736), 12, T.MUTED, 'head', 'midleft')
        # The chosen player.
        canvas.panel((932, 140, 452, 620), title='Player')
        if d: self.draw_draft_buttons(canvas)
        if self.market_pick is None or self.market_pick not in c.people:
            if d: return self.draw_draft_log(canvas)
            text('Click a free agent to see them and sign.', (948, 190), 14, T.MUTED, 'head')
            return
        ch = c.people[self.market_pick]
        best, second = top_classes(ch)[:2]
        self.portrait_name(canvas, ch, 948, 183, 36, 1258, 22)
        canvas.button(self.profile_button, 'Profile', size=13, align='center')
        text(f'{best} {fit(ch, best):.0f}, {second} {fit(ch, second):.0f}  /  strength {C.strength(ch):.1f}  /  '
             f'value {C.price_value(ch):.1f}', (948, 206), 12, T.MUTED, 'mono')
        y = 234
        for part in textwrap.wrap(ch.description, 58)[:10]:
            text(part, (948, y), 12, T.INK, 'head')
            y += 18
        y = max(y+8, 420)
        for k, a in enumerate(C.PRICE_ATTRIBUTES):
            x, yy = 948+(k % 2)*216, y+(k//2)*22
            text(a.replace('_', ' '), (x, yy), 12, T.MUTED, 'head')
            text(str(ch.attributes.get(a, 50)), (x+196, yy), 12, T.INK, 'mono', 'topright')
        text('CONTRACT LENGTH  (fee per season, lower for longer deals)', (948, 558), 11, T.MUTED, 'head')
        for n, rect in self.length_buttons.items():
            fee = C.season_fee(ch, n)
            canvas.button(rect, '', active=n == self.market_seasons, size=12, align='center')
            text(f'{n} season{"s" if n > 1 else ""}', (rect.centerx, rect.y+6), 12, T.INK, 'head', 'midtop')
            text(money(fee), (rect.centerx, rect.bottom-6), 12, T.INK, 'mono', 'midbottom')
        fee, now = c.signing_cost(ch, self.market_seasons)
        last = c.data['season']+self.market_seasons-1
        text(f'Pay now {money(now)}; then {money(fee)} at the start of each later season, to season {last}.',
             (948, 640), 12, T.INK, 'head')
        reason = c.can_sign(c.control, ch, self.market_seasons)
        if reason: text(reason, (948, 662), 12, T.DANGER, 'head')
        if d:
            canvas.button(self.draft_button, f'Draft {ch.name}'[:24], 'primary' if not reason else 'normal', size=15,
                          align='center', enabled=reason is None)
            return
        canvas.button(self.sign_button, f'Sign {ch.name}'[:40], 'primary' if not reason else 'normal', size=16,
                      align='center', enabled=reason is None)

    def draw_draft_buttons(self, canvas):
        canvas.button(self.pass_button, 'Pass', size=14, align='center')
        canvas.button(self.done_button, 'Done', size=14, align='center')

    def draw_draft_log(self, canvas):
        """v0.65.2: the right panel during the draft when no player is picked: how it works and the latest picks."""
        c, text, d = self.c, canvas.text, self.c.draft
        mine = len(c.squad(c.control))
        lines = [f'Every club takes one free agent a round, in a new random order each round. You have {mine} '
                 f'(computer clubs stop at {C.EMPTY_TARGET}, you may take up to {C.SQUAD_MAX}). Click a player, choose the '
                 f'contract, then Draft. Pass skips this round; Done takes no more.']
        y = 176
        for part in textwrap.wrap(lines[0], 60):
            text(part, (948, y), 12, T.MUTED, 'head')
            y += 17
        text('LATEST PICKS', (948, y+10), 11, T.MUTED, 'head')
        y += 30
        for e in reversed(d['log'][-20:]):
            if y > 664: break
            ch = c.people.get(e['player'])
            who = 'you' if e['club'] == c.control else c.name_of(e['club'])
            cls = best_fit(ch) if ch else 'Assault'
            text(f'R{e["round"]}.{e["pick"]:<2} {who[:16]}', (948, y), 12, T.ACCENT if e['club'] == c.control else T.INK, 'mono')
            portrait_label(canvas, e['player'], ch.name if ch else e['player'], 1140, y+7, 17, 1338, 12, T.INK)
            text(CLASS_SHORT[cls], (1360, y), 12, CLASS_COLORS[cls], 'head', 'topright')
            y += 19

    def draw_market_list(self, canvas):
        c, text = self.c, canvas.text
        players = self.transfer_list()
        canvas.panel((56, 140, 860, 620), title=f'Transfer list: other clubs\' players for sale ({len(players)})')
        cols = (('Name', 107, 'midleft'), ('Club', 270, 'midleft'), ('Best class', 450, 'midleft'), ('Strength', 640, 'midright'),
                ('Why', 666, 'midleft'), ('Price', 800, 'midright'), ('Standard', 890, 'midright'))
        for name, x, anchor in cols:
            text(name, (x, 196), 11, T.MUTED, 'head', anchor)
        if not players:
            text('Nobody is for sale right now. Clubs list players when short of money or out of form.', (80, 240), 13, T.MUTED, 'head')
        for ch, rect in zip(players[:MARKET_ROWS], self.market_rows):
            cid = ch.character_id
            l = c.listed[cid]
            seen = c.visible(cid)
            on = cid == self.list_pick
            canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if canvas.hover(rect) else T.RAISED), rect, border_radius=6)
            y = rect.centery
            self.portrait_name(canvas, ch, 71, y, 27, 260, 14)
            text(c.name_of(c.club_of(cid))[:21], (270, y), 12, T.MUTED, 'head', 'midleft')
            if seen:
                best = top_classes(ch)[0]
                text(f'{best} {fit(ch, best):.0f}', (450, y), 13, CLASS_COLORS[best], 'head', 'midleft')
                text(f'{C.strength(ch):.1f}', (640, y), 13, T.INK, 'mono', 'midright')
            else:
                text('?', (450, y), 13, T.FAINT, 'head', 'midleft')
                text('?', (640, y), 13, T.FAINT, 'mono', 'midright')
            text({'money': 'money', 'form': 'form'}.get(l['reason'], ''), (666, y), 11, T.MUTED, 'head', 'midleft')
            text(money(l['ask']), (800, y), 13, T.INK, 'mono', 'midright')
            text(money(c.standard_fee(cid)), (890, y), 12, T.MUTED, 'mono', 'midright')
        canvas.panel((932, 140, 452, 620), title='Player')
        if self.list_pick is None or self.list_pick not in c.listed:
            text('Click a player to see them and buy.', (948, 190), 14, T.MUTED, 'head')
            text('Computer clubs buy listed players too, at', (948, 230), 13, T.MUTED, 'head')
            text('every matchday: you get the first look.', (948, 250), 13, T.MUTED, 'head')
            return
        ch = c.people[self.list_pick]
        l = c.listed[self.list_pick]
        self.portrait_name(canvas, ch, 948, 183, 36, 1258, 22)
        canvas.button(self.profile_button, 'Profile', size=13, align='center')
        why = {'money': 'short of money', 'form': 'out of form'}.get(l['reason'], 'for sale')
        text(f'{c.name_of(l["club"])}  /  listed: {why}', (948, 206), 12, T.MUTED, 'head')
        y = 234
        for part in textwrap.wrap(ch.description, 58)[:8]:
            text(part, (948, y), 12, T.INK, 'head')
            y += 18
        if not c.visible(self.list_pick):
            text('Not scouted: fits and attributes hidden.', (948, y+10), 12, T.AMBER, 'head')
        text(f'Price {money(l["ask"])}  (standard fee {money(c.standard_fee(self.list_pick))})', (948, 600), 14, T.INK, 'head')
        text('You pick the contract length in the confirmation.', (948, 628), 12, T.MUTED, 'head')
        reason = c.can_buy(self.list_pick, 1)
        if reason: text(reason, (948, 660), 12, T.DANGER, 'head')
        canvas.button(self.sign_button, f'Buy {ch.name}...'[:40], 'primary' if not reason else 'normal', size=16,
                      align='center', enabled=reason is None)

    def draw_market_mine(self, canvas):
        c, text = self.c, canvas.text
        ids = c.squad(c.control)
        canvas.panel((56, 140, 860, 620), title='Your players: list them for sale, take offers, release')
        cols = (('Name', 107, 'midleft'), ('Strength', 380, 'midright'), ('Contract', 410, 'midleft'),
                ('Standard', 650, 'midright'), ('Status', 680, 'midleft'))
        for name, x, anchor in cols:
            text(name, (x, 196), 11, T.MUTED, 'head', anchor)
        for cid, rect in zip(ids, self.market_rows):
            ch = c.people[cid]
            k = c.contracts[cid]
            on = cid == self.mine_pick
            canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if canvas.hover(rect) else T.RAISED), rect, border_radius=6)
            y = rect.centery
            self.portrait_name(canvas, ch, 71, y, 27, 307, 14)
            text(f'{C.strength(ch):.1f}', (380, y), 13, T.INK, 'mono', 'midright')
            text(f'to season {k["until"]}, {money(k["fee"])}', (410, y), 12, T.MUTED, 'mono', 'midleft')
            text(money(c.standard_fee(cid)), (650, y), 13, T.INK, 'mono', 'midright')
            n = len(c.offers.get(cid, []))
            status = (f'listed {money(c.listed[cid]["ask"])}' + (f', {n} offer{"s" if n != 1 else ""}' if n else '')
                      if cid in c.listed else ('joined this season' if c.has_moved(cid) else ''))
            text(status, (680, y), 12, T.GOOD if n else T.MUTED, 'head', 'midleft')
        canvas.panel((932, 140, 452, 620), title='Player')
        cid = self.mine_pick
        if cid is None or c.club_of(cid) != c.control:
            text('Click one of your players.', (948, 190), 14, T.MUTED, 'head')
            return
        ch = c.people[cid]
        self.portrait_name(canvas, ch, 948, 183, 36, 1368, 22)
        text(f'Standard fee {money(c.standard_fee(cid))}: the fees still owed on the contract.', (948, 210), 12, T.MUTED, 'head')
        text('LIST FOR SALE  (asking price, % of the standard fee)', (948, 284), 11, T.MUTED, 'head')
        listed = c.listed.get(cid)
        for n, rect in self.pct_buttons.items():
            canvas.button(rect, '', active=bool(listed) and listed['pct'] == n, size=12, align='center',
                          enabled=c.can_list(cid, n) is None)
            text(f'{n}%', (rect.centerx, rect.y+6), 12, T.INK, 'head', 'midtop')
            text(money(round(c.standard_fee(cid)*n/100/1000)*1000), (rect.centerx, rect.bottom-6), 12, T.INK, 'mono', 'midbottom')
        if listed:
            canvas.button(self.unlist_button, 'Take off the transfer list', size=13, align='center')
        else:
            reason = c.can_list(cid, 100)
            text(reason or 'Clubs bid for listed players at each matchday (at once in the pre-season).',
                 (948, 376), 11, T.DANGER if reason else T.MUTED, 'head', 'midleft')
        text('OFFERS  (click one to accept; offers lapse at the next matchday)', (948, 410), 11, T.MUTED, 'head')
        offers = c.offers.get(cid, [])
        if not offers:
            text('None.' if listed else 'List the player to get offers.', (948, 444), 13, T.MUTED, 'head')
        for offer, rect in zip(offers, self.offer_rows):
            canvas.button(rect, '', size=12)
            text(c.name_of(offer['buyer'])[:24], (rect.x+12, rect.centery), 13, T.INK, 'head', 'midleft')
            text(money(offer['price']), (rect.right-12, rect.centery), 13, T.GOOD, 'mono', 'midright')
        cost = c.release_cost(cid)
        reason = c.can_release(cid)
        text(f'Release: pay the {money(cost)} still owed and let them go.', (948, 660), 12, T.MUTED, 'head')
        canvas.button(self.release_button, f'Release {ch.name}...'[:40], 'danger', size=15, align='center',
                      enabled=reason is None)

    def draw_squad(self, canvas):
        c, text = self.c, canvas.text
        club = c.club(c.control)
        by_id = c.people                  # v0.57: as grown in this career
        text(f'{club["name"]}: click a name for the profile; click a row, then another, to swap players. Click a role or class to '
             f'change it; right-click a Flank to pick its side.', (56, 113), 13, T.MUTED)
        roles = c.roles_of(c.control) if len(club['members']) == C.STARTERS else None      # v0.65
        canvas.panel((56, 140, 1328, 620), title='Squad')
        tip = self.draw_setups(canvas)
        five = club['members']
        chem = sum(c.chemistry(c.control, x) for x in five)/len(five) if five else 0       # v0.59
        text(f'Starting five chemistry {100*chem:.0f}', (1368, 156), 12, chem_color(chem), 'head', 'topright')
        ids = club['members']+club['bench']
        classes = club['classes']+club['bench_classes']
        for slot, rect in enumerate(self.squad_rows):
            if slot >= len(ids): break
            ch = by_id[ids[slot]]
            on = slot == self.selected
            canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if canvas.hover(rect) else T.RAISED), rect, border_radius=8)
            canvas.rect(T.ACCENT if on else T.BORDER, rect, 1, border_radius=8)
            text(f'Starter {slot+1}' if slot < C.STARTERS else f'Bench {slot-C.STARTERS+1}', (rect.x+16, rect.centery), 12,
                 T.MUTED if slot >= C.STARTERS else T.INK, 'head', 'midleft')
            if canvas.hover(self.name_rect(rect)): canvas.rect(T.HOVER, self.name_rect(rect), border_radius=6)
            self.portrait_name(canvas, ch, rect.x+84, rect.centery, 42, rect.x+356, 17)
            if roles and slot < C.STARTERS:
                side = c.sides_of(c.control)[slot]                                             # v1.13
                canvas.button(self.role_rect(rect), roles[slot]+({'Top': ' top', 'Bottom': ' low'}.get(side, '')), size=13,
                              align='center')
            cls = classes[slot]
            canvas.button(self.class_rect(rect), cls, size=14, align='center')
            text(CLASS_SHORT[cls], (self.class_rect(rect).x+14, rect.centery), 13, CLASS_COLORS[cls], 'head', 'center')
            text(f'fit {fit(ch, cls):.0f}', (rect.x+660, rect.centery-8), 13, T.INK, 'mono', 'midleft')
            k = c.chemistry(c.control, ids[slot])                                             # v0.59
            bond = ''.join(f' +{n} {BOND_SHORT[a]}' for a, n in c.bond_boost(ids[slot], club['members']).items())
            text(f'chem {100*k:.0f}{bond}', (rect.x+660, rect.centery+10), 11, chem_color(k), 'mono', 'midleft')
            best = best_fit(ch)
            hurt = c.injury(ids[slot])
            if hurt:                                           # v0.58
                text(f'injured: back on matchday {hurt["back"]+1}', (rect.x+780, rect.centery), 13, T.DANGER, 'head', 'midleft')
            else:
                text(f'best: {best} {fit(ch, best):.0f}', (rect.x+780, rect.centery), 13, T.MUTED, 'mono', 'midleft')
            text(f'strength {C.strength(ch):.1f}', (rect.right-16, rect.centery), 13, T.INK, 'mono', 'midright')
            k = c.contracts.get(ids[slot])
            camp = c.camp(ids[slot])
            if k:
                ending = k['until'] == c.data['season'] and c.phase == 'season'           # v0.69: highlight
                final = c.final_season(ids[slot])
                tag = 'final season' if final else ('ends this season' if ending else '')
                two = bool(tag or camp)          # v1.2: the tag goes under the contract (it ran into the strength)
                text(f'to season {k["until"]}  {money(k["fee"])}/season', (rect.x+990, rect.centery-(8 if two else 0)),
                     12, T.AMBER if final or ending else T.MUTED, 'mono', 'midleft')
                if tag: text(tag+('  /  ' if camp else ''), (rect.x+990, rect.centery+10), 11, T.AMBER, 'head', 'midleft')
            if camp: text(camp_label(camp), (rect.x+990+(canvas.text_width(tag+'  /  ', 11, 'head') if k and tag else 0),
                                             rect.centery+10), 11, T.AMBER, 'head', 'midleft')
            if slot == C.STARTERS-1:
                canvas.line(T.BORDER_HI, (rect.x, rect.bottom+4), (rect.right, rect.bottom+4), 1)
        canvas.button(self.action_button, 'Training camp', size=15, align='center')
        if roles:
            canvas.button(self.auto_roles_button, 'Auto roles (from the classes)' if club.get('roles') else
                          'Roles: Auto, from the classes', size=14, align='center', enabled=bool(club.get('roles')))
        rule = club.get('focus') if club.get('focus') in F.RULES else F.DEFAULT_RULE       # v1.13
        canvas.button(self.focus_button, 'Focus fire: '+F.LABELS[rule], size=14, align='center')
        balance = class_balance(club['classes']+club['bench_classes'])
        if balance: text(balance, (72, 776), 13, T.AMBER, 'head', 'bottomleft')
        if tip: self.draw_setup_tip(canvas, tip)

    # --- club and profile (v0.53, C2b) ----------------------------------------
    def draw_club(self, canvas):
        c, text = self.c, canvas.text
        club = c.club(self.club_view)
        row = next((r for r in self.table_rows_shown() if r['club'] == club['id']), None)
        record = f'{row["won"]}-{row["drawn"]}-{row["lost"]}, {row["points"]} points' if row else ''
        known = c.is_scouted(club['id'])
        report = ('your club' if club['id'] == c.control else
                  f'scout report for season {c.data["season"]}' if known else 'not scouted: attributes hidden')
        text(f'{club["name"]}  /  {record}  /  {report}  /  click a player for the profile', (56, 113), 14,
             T.MUTED if known else T.AMBER)
        canvas.panel((56, 140, 1328, 620), title='Squad')
        if not known:
            reason = c.can_scout(club['id'])
            canvas.button(self.action_button, f'Scout this club ({money(C.SCOUT_FEE)})', 'primary' if not reason else 'normal',
                          size=15, align='center', enabled=reason is None)
            if reason: text(reason, (1064, 768), 11, T.DANGER, 'head', 'bottomleft')
        classes = club['classes']+club['bench_classes']
        for slot, (cid, rect) in enumerate(zip(c.squad(club['id']), self.squad_rows)):
            ch = c.people.get(cid)
            if ch is None: continue
            canvas.rect(T.HOVER if canvas.hover(rect) else T.RAISED, rect, border_radius=8)
            canvas.rect(T.BORDER, rect, 1, border_radius=8)
            text(f'Starter {slot+1}' if slot < len(club['members']) else 'Bench', (rect.x+16, rect.centery), 12, T.MUTED, 'head', 'midleft')
            self.portrait_name(canvas, ch, rect.x+84, rect.centery, 42, rect.x+456, 17)
            cls = classes[slot]
            text(cls, (rect.x+470, rect.centery), 14, CLASS_COLORS[cls], 'head', 'midleft')
            k = c.contracts.get(cid)
            if not known:
                text('best: ?', (rect.x+620, rect.centery), 13, T.FAINT, 'mono', 'midleft')
                if k: text(f'to season {k["until"]}  ?/season', (rect.x+990, rect.centery), 12, T.FAINT, 'mono', 'midleft')
                text('strength ?', (rect.right-16, rect.centery), 13, T.FAINT, 'mono', 'midright')
                continue
            best, second = top_classes(ch)[:2]
            text(f'best: {best} {fit(ch, best):.0f}, {second} {fit(ch, second):.0f}', (rect.x+620, rect.centery), 13, T.MUTED, 'mono', 'midleft')
            if k: text(f'to season {k["until"]}  {money(k["fee"])}/season', (rect.x+990, rect.centery), 12, T.MUTED, 'mono', 'midleft')
            text(f'strength {C.strength(ch):.1f}', (rect.right-16, rect.centery), 13, T.INK, 'mono', 'midright')

    def draw_profile(self, canvas):
        c, text = self.c, canvas.text
        ch = c.people.get(self.profile_id)
        if ch is None:
            text('Unknown player.', (56, 113), 16, T.DANGER)
            return
        k = c.contracts.get(ch.character_id)
        shown = c.visible(ch.character_id)
        camp = c.camp(ch.character_id) if k and k['club'] == c.control else None
        width = text(ch.name, (56, 104), 22, T.INK, 'head')
        fee = money(k['fee']) if k and shown else '?'
        where = (f'{c.name_of(k["club"])}  /  contract to season {k["until"]}, {fee} a season' if k else
                 'Retired' if ch.character_id in c.retired else
                 'No club, not on the market now' if ch.character_id in c.data.get('waiting', ()) else      # v1.7
                 f'Free agent  /  {money(C.season_fee(ch))} a season on a 1-season deal')
        where += f'  /  {c.life_text(ch.character_id)}'                 # v0.69: seasons played of the career length
        if camp: where += f'  /  {camp_label(camp)}'
        hurt = c.injury(ch.character_id)
        if hurt: where += f'  /  injured, back on matchday {hurt["back"]+1}'
        text(where, (56+width+20, 113), 14, T.MUTED, 'head')
        text(f'strength {C.strength(ch):.1f}   value {C.price_value(ch):.1f}' if shown else 'strength ?   value ?',
             (1384, 113), 14, T.INK if shown else T.FAINT, 'mono', 'topright')
        # Aptitudes.
        canvas.panel((56, 140, 440, 620), title='Aptitudes')
        label = lambda value, y: text(value, (72, y), 11, T.MUTED, 'head')
        if not shown:
            club = k['club']
            text('Hidden until you scout this club.', (72, 186), 15, T.AMBER, 'head')
            for i, part in enumerate(textwrap.wrap(f'A scout report on {c.name_of(club)} shows its players\' class fits, '
                                                   f'ratings, attributes, values and fees for the rest of season '
                                                   f'{c.data["season"]}.', 52)):
                text(part, (72, 216+i*20), 12, T.MUTED, 'head')
            reason = c.can_scout(club)
            canvas.button(self.profile_scout, f'Scout {c.name_of(club)} ({money(C.SCOUT_FEE)})'[:44],
                          'primary' if not reason else 'normal', size=14, align='center', enabled=reason is None)
            if reason: text(reason, (72, 350), 12, T.DANGER, 'head')
        if k and c.control and k['club'] != c.control:          # v0.56: buy from the profile
            reason = c.can_buy(ch.character_id, 1)
            canvas.button(self.action_button, f'Make an offer: {money(c.asking_price(ch.character_id))}', 'primary' if not reason
                          else 'normal', size=15, align='center')     # the confirmation says why if it cannot happen
        if k and k['club'] == c.control and ch.character_id in c.expiring():      # v0.69
            reason = c.can_renew(ch.character_id)
            fee, now = c.renew_terms(ch.character_id)
            canvas.button(self.action_button, f'Renew 1 season: {money(now)} now', 'primary' if not reason else 'normal',
                          size=15, align='center', enabled=reason is None)
            if reason: text(reason, (1064, 768), 11, T.DANGER, 'head', 'bottomleft')
        ch = c.effective(ch.character_id) if camp else ch      # fits and ratings as they play today

        def bar(name, value, y, color):
            text(name, (72, y), 13, color, 'head')
            canvas.rect(T.RAISED, (196, y+4, 230, 10), border_radius=4)
            canvas.rect(color, (196, y+4, round(230*max(0, min(99, value))/99), 10), border_radius=4)
            text(f'{value:.0f}', (480, y), 13, T.INK, 'mono', 'topright')
        if shown: self.draw_aptitudes(canvas, ch, bar, label, camp)
        ch = c.people[self.profile_id]
        self.draw_profile_stats(canvas, ch, shown)

    def draw_aptitudes(self, canvas, ch, bar, label, camp):
        c, text = self.c, canvas.text
        base = c.people[ch.character_id]
        label('CLASS FIT'+('  (with camp, today)' if camp and ch is not base else ''), 172)
        for i, cls in enumerate(top_classes(ch)):
            bar(cls, fit(ch, cls), 192+i*21, CLASS_COLORS[cls])
        label('MATCH RATINGS', 366)
        for i, name in enumerate(C.STRENGTH_RATINGS):
            bar(name, ch.ratings[name], 386+i*21, T.ACCENT)
        label('PRICE ATTRIBUTES', 540)
        for i, a in enumerate(C.PRICE_ATTRIBUTES):
            x, y = 72+(i % 2)*212, 560+(i//2)*21
            trained = ch is not base and camp and a == camp['attribute']      # shown with the camp's boost
            grown = c.growth(ch.character_id).get(a)                          # v0.57: grown in this career
            color = T.AMBER if trained else (T.GOOD if grown else None)
            text(a.replace('_', ' '), (x, y), 12, color or T.MUTED, 'head')
            text(str(ch.attributes.get(a, 50)), (x+196, y), 12, color or T.INK, 'mono', 'topright')
        text(f'1-season fee {money(C.season_fee(base))}', (72, 656), 12, T.INK, 'mono')
        others = [a for a in ('stamina', 'speed', 'agility', 'resilience', 'courage', 'aggression') if a in ch.attributes]
        text('Also: '+', '.join(f'{a} {ch.attributes[a]}' for a in others[:3]), (72, 684), 12, T.MUTED, 'head')
        text('      '+', '.join(f'{a} {ch.attributes[a]}' for a in others[3:]), (72, 704), 12, T.MUTED, 'head')
        g = c.growth(ch.character_id)
        if g:
            parts = ', '.join(f'{a.replace("_", " ")} +{v}' for a, v in sorted(g.items(), key=lambda kv: (-kv[1], kv[0])))
            for i, part in enumerate(textwrap.wrap(f'Grown in this career: {parts}', 58)[:2]):
                text(part, (72, 726+i*18), 12, T.GOOD, 'head')

    def draw_profile_stats(self, canvas, ch, shown):
        c, text = self.c, canvas.text
        # Statistics.
        won = AW.honours(self.c, ch.character_id) if self.c is not None else []          # v0.67: awards won
        honours = '  /  ' + ', '.join(f'{t} (S{s})' for s, t in won) if won else ''
        canvas.panel((512, 140, 872, 330), title=('Statistics'+honours)[:110])
        cols = (('Season', 528, 'topleft'), ('Club', 588, 'topleft'), ('M', 744, 'topright'), ('Win%', 800, 'topright'),
                ('K', 840, 'topright'), ('D', 878, 'topright'), ('K:D', 930, 'topright'), ('Dmg/m', 1000, 'topright'),
                ('Heal/m', 1070, 'topright'), ('Hit%', 1122, 'topright'), ('Surv%', 1182, 'topright'),
                ('Blk/m', 1246, 'topright'), ('Saves', 1300, 'topright'), ('Min', 1366, 'topright'))
        for name, x, anchor in cols:
            text(name, (x, 172), 11, T.MUTED, 'head', anchor)
        seasons = c.player_seasons(ch.character_id)
        total = c.career_totals(ch.character_id)
        if not seasons:
            text('No matches in this career yet.', (528, 200), 14, T.MUTED, 'head')
        rows = [(f'S{n}', c.name_of(t['club']), t) for n, t in seasons[:9]]
        if total and len(seasons) > 0: rows.append(('Career', '', total))
        for i, (season, club, t) in enumerate(rows):
            y = 196+i*24
            last = season == 'Career'
            if last: canvas.rect(T.ACCENT_SOFT, (520, y-3, 856, 22), border_radius=5)
            values = (season, club[:16]) + stat_cells(t)
            for (name, x, anchor), v in zip(cols, values):
                text(v, (x, y), 13 if name != 'Club' else 12, T.INK if last or name != 'Club' else T.MUTED,
                     'head' if name in ('Season', 'Club') else 'mono', anchor)
        if total and total['classes']:
            played = ', '.join(f'{cls} {n}' for cls, n in sorted(total['classes'].items(), key=lambda kv: -kv[1]))
            text(f'Rounds by class: {played}'[:70], (528, 444), 12, T.MUTED, 'head')
        f = c.form().get(ch.character_id)        # v0.56: form within the player's class this season
        if f:
            text(f'Form: {f["value"]:.0f} a minute, better than {f["pct"]}% of the {f["n"]} {f["cls"]}s', (1368, 444), 12,
                 T.INK, 'head', 'topright')
        # Story and contracts.
        canvas.panel((512, 486, 872, 274), title='Story and contracts')
        frame = self.portrait_rect
        canvas.rect(T.RAISED, frame, border_radius=8)
        draw_portrait(canvas, ch.character_id, frame)
        canvas.rect(T.BORDER, frame, 1, border_radius=8)
        x = frame.right+16
        y = 518
        for part in textwrap.wrap(ch.description, 96)[:5]:
            text(part, (x, y), 12, T.INK, 'head')
            y += 18
        y = max(y+10, 616)
        text('PARTNERS (FAMILIARITY)', (x+430, y), 11, T.MUTED, 'head')                     # v0.59
        partners = c.best_partners(ch.character_id)
        if not partners: text('Has not played with anyone yet.', (x+430, y+20), 12, T.MUTED, 'head')
        for i, (other, k) in enumerate(partners):
            bond = chemistry.bond_attribute(ch.character_id, other).replace('_', ' ')
            label = f'{c.people[other].name if other in c.people else other}  {100*k:.0f}  ({bond})'
            portrait_label(canvas, other, label, x+430, y+27+i*20, 17, 1360, 12, chem_color(k))
        text('CONTRACTS', (x, y), 11, T.MUTED, 'head')
        log = list(reversed(c.data.get('contract_log', {}).get(ch.character_id, [])))
        if not log: text('Never under contract in this career.', (x, y+20), 12, T.MUTED, 'head')
        for i, entry in enumerate(log[:4]):
            n = entry['seasons']
            extra = '  (league fill-in)' if entry.get('fill_in') else '  (renewed)' if entry.get('renewal') else ''
            fee = money(entry['fee']) if shown else '?'
            text(f'Season {entry["start"]}-{entry["until"]}: {c.name_of(entry["club"])}, {n} season{"s" if n > 1 else ""}, '
                 f'{fee} a season{extra}', (x, y+20+i*20), 12, T.INK, 'head')

    # --- training camp (v0.55, C2d) ---------------------------------------------
    def draw_camp(self, canvas):
        c, text = self.c, canvas.text
        mine = c.club(c.control)
        share = round(100*C.CAMP_SHARE)
        text(f'Training camp: +{C.CAMP_BOOST} to one attribute for {c.camp_days()} matchdays (half a season); the player '
             f'still plays. Price: {share}% of the season fee, at least {money(C.CAMP_MIN)}.', (56, 113), 13, T.MUTED)
        text(f'cash {money(mine["cash"])}', (1384, 113), 16, T.DANGER if mine['cash'] < 0 else T.GOOD, 'mono', 'topright')
        canvas.panel((56, 140, 520, 620), title='Player')
        for cid, rect in zip(c.squad(c.control), self.camp_rows):
            ch = c.people[cid]
            on = cid == self.camp_pick
            canvas.rect(T.ACCENT_SOFT if on else (T.HOVER if canvas.hover(rect) else T.RAISED), rect, border_radius=6)
            self.portrait_name(canvas, ch, rect.x+8, rect.centery, 32, rect.x+260, 14)
            camp = c.camp(cid)
            if camp: text(camp_label(camp), (rect.right-12, rect.centery), 11, T.AMBER, 'head', 'midright')
            else: text(money(c.camp_price(cid)), (rect.right-12, rect.centery), 13, T.INK, 'mono', 'midright')
        canvas.panel((592, 140, 792, 620), title='Attribute')
        if self.camp_pick is None or self.camp_pick not in c.squad(c.control):
            text('Pick a player on the left.', (608, 190), 14, T.MUTED, 'head')
            return
        ch = c.people[self.camp_pick]
        for a, rect in self.attr_buttons.items():
            value = ch.attributes.get(a, 50)
            usable = a in C.CAMP_ATTRIBUTES and value < 99
            canvas.button(rect, '', active=a == self.camp_attr, size=12, enabled=usable)
            text(a.replace('_', ' '), (rect.x+10, rect.centery), 12, T.INK if usable else T.FAINT, 'head', 'midleft')
            text(str(value), (rect.x+156, rect.centery), 12, T.INK if usable else T.FAINT, 'mono', 'midright')
            effect = ', '.join(CAMP_EFFECTS[a]) or 'no effect in matches'
            text(effect[:44], (rect.x+166, rect.centery), 10, T.MUTED if usable else T.FAINT, 'head', 'midleft')
        start, end = c.camp_window()
        if self.camp_attr:
            value = ch.attributes.get(self.camp_attr, 50)
            text(f'{ch.name}: {self.camp_attr.replace("_", " ")} {value} -> {min(99, value+C.CAMP_BOOST)}, matchdays '
                 f'{start+1}-{end} ({end-start}). Price {money(c.camp_price(ch.character_id))}.', (608, 640), 13, T.INK, 'head')
            if end-start < c.camp_days():
                text('Cut short: the season ends first.', (608, 662), 12, T.AMBER, 'head')
            reason = c.can_camp(ch.character_id, self.camp_attr)
        else:
            text(f'Pick the attribute to train. What each one feeds is shown next to it.', (608, 640), 13, T.MUTED, 'head')
            reason = c.can_camp(ch.character_id, CAMP_ORDER[0]) if c.camp(ch.character_id) else 'Pick an attribute.'
        if reason and (self.camp_attr or c.camp(ch.character_id)): text(reason, (608, 684), 12, T.DANGER, 'head')
        canvas.button(self.book_button, f'Send {ch.name} to camp'[:40], 'primary' if not reason else 'normal', size=16,
                      align='center', enabled=reason is None)


BOND_SHORT = dict(coordination='coord', tactical_awareness='tact', composure='comp')   # v0.59


def chem_color(k):
    """v0.59: muted for strangers, amber when partly familiar, green when well familiar."""
    return T.GOOD if k >= .6 else (T.AMBER if k >= .2 else T.MUTED)


def injury_note(c, club_id, day):
    """v0.58: 'Injured: Igor (back on matchday 6); Aelyn plays instead.'"""
    hurt = c.club_injured(club_id, day)
    if not hurt: return ''
    cid = hurt[0]
    sub = c.stand_in(club_id, cid, day)
    tail = (f'; {c.people[sub].name} plays instead.' if sub else
            ' (on the bench).' if cid not in c.club(club_id)['members'] else '; nobody healthy on the bench, so they play.')
    return f'Injured: {c.people[cid].name} (back on matchday {c.injuries[cid]["back"]+1}){tail}'


def growth_text(c, ids):
    """v0.57: 'Growth from season 1: Hortense +4, Igor -1 (attributes on the profiles).' for the last season."""
    last = c.data.get('last_growth') or {}
    changes = last.get('changes', {})
    parts = []
    for cid in ids:
        d = changes.get(cid)
        if not d or cid not in c.people: continue
        parts.append(f'{c.people[cid].name} {sum(d.values()):+d}')
    return (f'Growth from season {last["season"]}: '+', '.join(parts)+' (attributes on the profiles).') if parts else ''


def camp_label(camp):
    """'camp +5 composure, md 4-10'."""
    return f'camp +{C.CAMP_BOOST} {camp["attribute"].replace("_", " ")}, md {camp["start"]+1}-{camp["end"]}'


def per_minute(value, seconds):
    return f'{60*value/seconds:.1f}' if seconds else '--'


def stat_cells(t):
    """Table cells for one stats line: M, Win%, K, D, K:D, Dmg/m, Heal/m, Hit%, Surv%, Blk/m, Saves, Min."""
    kd = f'{t["kills"]/t["deaths"]:.2f}' if t['deaths'] else f'{t["kills"]:.0f}.00'
    return (str(t['matches']), f'{100*t["won"]/t["matches"]:.0f}' if t['matches'] else '--',
            f'{t["kills"]:.0f}', f'{t["deaths"]:.0f}', kd, per_minute(t['damage'], t['seconds']),
            per_minute(t['healing'], t['seconds']), f'{100*t["hits"]/t["shots"]:.0f}' if t['shots'] else '--',
            f'{100*t["survived"]/t["rounds"]:.0f}' if t['rounds'] else '--', per_minute(t['blocked'], t['seconds']),
            f'{t["saves"]:.0f}', f'{t["seconds"]/60:.0f}')
