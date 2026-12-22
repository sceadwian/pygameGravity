"""Match report panel (v0.36, Stage 5d): draws a report from match_report.build() in any rectangle.

Tabs: Match (result, rounds, totals and every player over all rounds) and one tab per round (how it
was decided, substitutions before it, key moments, team calls and order changes, each fighter's
line). Used after a match in the arena (V) and for played tournament fixtures (click a result)."""
import pygame as pg
import theme as T
from fighter_classes import SHORT as CLASS_SHORT, COLORS as CLASS_COLORS
from match_report import headline
from portrait_manager import draw_portrait
from tactics import MENTALITIES, SPACING, SUPPORT

ORDER_NAMES = {'mentalities': ('Mentality', MENTALITIES, -1), 'spacing': ('Spacing', SPACING, 0),
               'support': ('Support', SUPPORT, 0), 'call_mode': ('Team call', ('Off', 'Auto'), 0)}


def clock(t):
    return f'{int(t)//60}:{int(t) % 60:02}'


def order_text(o):
    label, names, base = ORDER_NAMES.get(o['instruction'], (o['instruction'], None, 0))
    value = names[o['value']-base] if names and 0 <= o['value']-base < len(names) else o['value']
    return f'{label} set to {value}'


def player_label(canvas, player, x, y, size, color):
    draw_portrait(canvas, player.get('id'), pg.Rect(x, y+7-size//2, size, size), 4)
    name = player['name']
    room = 138-size
    if canvas.text_width(name, 13, 'head') > room:
        while name and canvas.text_width(name+'…', 13, 'head') > room:
            name = name[:-1]
        name += '…'
    canvas.text(name, (x+size+6, y), 13, color, 'head')


class ReportView:
    def __init__(self, report, colors=None):
        self.report = report
        self.colors = colors or T.TEAMS
        self.tab = 0                 # 0 = match, k = round k
        self.rects = {}

    def layout(self, rect):
        rect = pg.Rect(rect)
        r = {'box': rect}
        x = rect.x+24
        for k in range(len(self.report['rounds'])+1):
            r[('tab', k)] = pg.Rect(x, rect.y+80, 104 if k else 92, 28)
            x += r[('tab', k)].w+8
        r['close'] = pg.Rect(rect.right-24-150, rect.y+80, 150, 28)
        self.rects = r
        return r

    def click(self, mouse):
        """'close' or None (tab switches are handled here)."""
        if self.rects['close'].collidepoint(mouse): return 'close'
        for k in range(len(self.report['rounds'])+1):
            if self.rects[('tab', k)].collidepoint(mouse): self.tab = k
        return None

    def key(self, key):
        """Left/right switch tabs; returns 'close' for Esc or V."""
        if key in (pg.K_ESCAPE, pg.K_v): return 'close'
        n = len(self.report['rounds'])+1
        if key == pg.K_RIGHT: self.tab = (self.tab+1) % n
        if key == pg.K_LEFT: self.tab = (self.tab-1) % n
        return None

    # --- drawing ----------------------------------------------------------------
    def side_color(self, side):
        return self.colors[side] if side in (0, 1) else T.MUTED

    def draw(self, canvas, rect):
        r = self.layout(rect)
        box = r['box']
        rep = self.report
        w = rep['winner'] if rep['finished'] else None
        tint = self.side_color(w) if w is not None else T.BORDER_HI
        canvas.panel(box, color=T.BG_TOP, border=T.mix(T.BORDER_HI, tint, .5), radius=14)
        text = canvas.text
        text('MATCH REPORT', (box.x+24, box.y+16), 11, T.ACCENT, 'head')
        text(headline(rep), (box.x+24, box.y+32), 24, self.side_color(w) if w is not None else T.INK, 'head')
        sub = f'{rep["mode_label"]}  /  {rep["format_label"]}  /  {rep["map"]}  /  seed {rep["seed"]}'
        if rep['version']: sub += f'  /  v{rep["version"]}'
        text(sub, (box.right-24, box.y+18), 12, T.MUTED, 'head', 'topright')
        for k in range(len(rep['rounds'])+1):
            label = 'Match' if k == 0 else f'Round {k}'
            canvas.button(r[('tab', k)], label, active=self.tab == k, size=13, align='center')
        canvas.button(r['close'], 'Esc  Close report', 'ghost', size=13, align='center')
        body = pg.Rect(box.x+24, box.y+124, box.w-48, box.h-140)
        canvas.line(T.BORDER, (body.x, body.y-8), (body.right, body.y-8))
        if self.tab == 0: self.draw_match(canvas, body)
        else: self.draw_round(canvas, body, rep['rounds'][self.tab-1])

    def draw_match(self, canvas, body):
        rep, text = self.report, canvas.text
        names = rep['teams']
        y = body.y
        text('ROUNDS', (body.x, y), 11, T.MUTED, 'head')
        y += 20
        for rd in rep['rounds']:
            win = rd['winner']
            who = f'{names[win]} win' if win is not None else 'Drawn'
            line = f'R{rd["round"]}   {who}  /  {rd["how"].lower()}  /  {clock(rd["time"])}'
            if rep['mode'] == 'core': line += f'  /  Core {rd["core"][0]:.1f} : {rd["core"][1]:.1f} s'
            if rep['points'] is not None: line += f'  /  +{max(rd["points"])} points' if win is not None else '  /  0 : 0'
            subs = len(rd['subs'])
            if subs: line += f'  /  {subs} substitution{"s" if subs > 1 else ""} before it'
            text(line, (body.x, y), 13, self.side_color(win) if win is not None else T.MUTED, 'head')
            y += 22
        if rep['played'] < rep['total']:
            text(f'{rep["total"]-rep["played"]} round(s) still to play', (body.x, y), 12, T.FAINT, 'head')
            y += 22
        y += 8
        half = (body.w-24)//2
        for side in (0, 1):
            x = body.x+side*(half+24)
            self.draw_match_side(canvas, pg.Rect(x, y, half, body.bottom-y), side)

    def draw_match_side(self, canvas, area, side):
        rep, text = self.report, canvas.text
        color = self.side_color(side)
        tot = rep['totals'][side]
        text(rep['teams'][side][:26].upper(), (area.x, area.y), 15, color, 'head')
        parts = []
        if rep['points'] is not None: parts.append(f'{tot["points"]} points')
        parts += [f'{tot["kills"]} kills', f'{tot["damage"]:.0f} damage', f'{tot["accuracy"]:.0f}% hits']
        if tot['healing']: parts.append(f'{tot["healing"]:.0f} healed')
        if tot['blocked']: parts.append(f'{tot["blocked"]:.0f} blocked')
        if rep['mode'] == 'core': parts.append(f'Core {tot.get("core", 0):.1f} s')
        text('  /  '.join(parts), (area.x, area.y+24), 12, T.MUTED, 'head')
        y = area.y+50
        step = max(22, min(34, (area.h-102)//8))
        cols = (('Player', step+2, 'topleft'), ('Cl', 150, 'topleft'), ('Rnd', 210, 'topright'), ('K', 250, 'topright'),
                ('Dmg', 310, 'topright'), ('Heal', 370, 'topright'), ('Block', 430, 'topright'), ('Up', area.w-4, 'topright'))
        for label, dx, anchor in cols: text(label, (area.x+dx, y), 11, T.FAINT, 'head', anchor)
        y += 20+(step-18)//2
        for p in rep['players'][side][:8]:
            player_label(canvas, p, area.x, y, step-4, T.INK)
            text(CLASS_SHORT.get(p['cls'], '?'), (area.x+150, y), 12, CLASS_COLORS.get(p['cls'], T.INK), 'head')
            for value, (_, dx, anchor) in zip((p['rounds'], p['kills'], f'{p["damage"]:.0f}', f'{p["healing"]:.0f}',
                                                f'{p["blocked"]:.0f}', f'{p["survived"]}/{p["rounds"]}'), cols[2:]):
                text(str(value), (area.x+dx, y), 12, T.MUTED, 'mono', anchor)
            y += step
        if rep['best'][side]:
            text('BEST  /  '+rep['best'][side], (area.x, y+8), 12, color, 'head')

    def draw_round(self, canvas, body, rd):
        rep, text = self.report, canvas.text
        names = rep['teams']
        win = rd['winner']
        title = (f'{names[win]} win the round' + (f'  /  +{max(rd["points"])} points' if rep['points'] is not None else '')
                 if win is not None else 'Round drawn')
        text(title, (body.x, body.y), 17, self.side_color(win) if win is not None else T.INK, 'head')
        how = f'{rd["how"]}  /  {clock(rd["time"])}  /  survivors {rd["survivors"][0]} v {rd["survivors"][1]}'
        if rep['mode'] == 'core': how += f'  /  Core {rd["core"][0]:.1f} : {rd["core"][1]:.1f} s'
        text(how, (body.x, body.y+24), 12, T.MUTED, 'head')
        left = pg.Rect(body.x, body.y+52, int(body.w*.55), body.h-52)
        right = pg.Rect(left.right+28, left.y, body.right-left.right-28, left.h)
        y = left.y
        for side in (0, 1):
            step = max(21, min(33, (left.h-78)//10))
            y = self.draw_lines(canvas, left.x, y, left.w, side, rd['fighters'][side], step)+12
        self.draw_events(canvas, right, rd)

    def draw_lines(self, canvas, x, y, w, side, lines, step):
        text = canvas.text
        color = self.side_color(side)
        text(self.report['teams'][side][:26].upper(), (x, y), 12, color, 'head')
        cols = (('Cl', 150, 'topleft'), ('K', 200, 'topright'), ('Dmg', 256, 'topright'), ('Heal', 312, 'topright'),
                ('Block', 370, 'topright'), ('Hit%', 424, 'topright'), ('', w-4, 'topright'))
        for label, dx, anchor in cols: text(label, (x+dx, y+2), 11, T.FAINT, 'head', anchor)
        y += 22+(step-18)//2
        for f in lines:
            hits = f'{100*f["hits"]/f["shots"]:.0f}' if f['shots'] else '--'
            player_label(canvas, f, x, y, step-4, T.INK if f['alive'] else T.MUTED)
            text(CLASS_SHORT.get(f['cls'], '?'), (x+150, y), 12, CLASS_COLORS.get(f['cls'], T.INK), 'head')
            for value, (_, dx, anchor) in zip((f['kills'], f'{f["damage"]:.0f}', f'{f["healing"]:.0f}',
                                                f'{f["blocked"]:.0f}', hits), cols[1:]):
                text(str(value), (x+dx, y), 12, T.MUTED, 'mono', anchor)
            text('up' if f['alive'] else 'down', (x+w-4, y), 11, T.GOOD if f['alive'] else T.DANGER, 'head', 'topright')
            y += step
        return y

    def draw_events(self, canvas, area, rd):
        text = canvas.text
        names = self.report['teams']
        y = area.y
        def heading(label):
            nonlocal y
            text(label, (area.x, y), 11, T.MUTED, 'head')
            y += 18
        def row(t, value, color):
            nonlocal y
            text(clock(t) if t is not None else '', (area.x, y), 12, T.FAINT, 'mono')
            text(value[:58], (area.x+44, y), 12, color, 'head')
            y += 18
        if rd['round'] > 1:
            heading('SUBSTITUTIONS BEFORE THIS ROUND')
            if not rd['subs']: row(None, 'None', T.FAINT)
            for s in rd['subs']:
                row(None, f'{names[s["side"]][:14]}: {s["on"]} on for {s["off"]}', self.side_color(s['side']))
            y += 8
        heading('KEY MOMENTS')
        for m in rd['moments']:
            if y > area.bottom-60: break
            row(m['t'], m['text'], self.side_color(m['side']) if m['side'] is not None else T.AMBER)
        y += 8
        events = sorted([(c['t'], f'{names[c["side"]][:14]} call {c["call"]}  ({c["reason"]})', c['side']) for c in rd['calls']]
                        + [(o['t'], f'{names[o["side"]][:14]}: {order_text(o)}', o['side']) for o in rd['orders']])
        heading('TEAM CALLS AND ORDERS')
        if not events: row(None, 'No call changes or orders this round', T.FAINT)
        shown = 0
        for t, value, side in events:
            if y > area.bottom-18:
                text(f'... {len(events)-shown} more', (area.x+44, y), 11, T.FAINT, 'head')
                break
            row(t, value, self.side_color(side))
            shown += 1
