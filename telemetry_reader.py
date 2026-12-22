"""Run directly for a local viewer, or --summary [run.jsonl] for a text report."""
import argparse
import json
from pathlib import Path
import time
from career_stats import career_report
from telemetry_trends import ANY, BOTH, CURRENT, SIMULATED, WATCHED, compilation_report

DIRECTORY = Path(__file__).resolve().parent / 'telemetry_runs'


def read_run(path):
    records, invalid = [], 0
    with Path(path).open(encoding='utf-8') as file:
        for line in file:
            try:
                record = json.loads(line)
                if isinstance(record, dict): records.append(record)
                else: invalid += 1
            except json.JSONDecodeError:
                invalid += 1  # A live writer can leave the last line temporarily incomplete.
    if not records or records[0].get('type') != 'header' or records[0].get('schema') != 1:
        raise ValueError('Not a supported telemetry run (expected schema 1)')
    return records, invalid


def report(path):
    records, invalid = read_run(path)
    header = records[0]
    frames = [r for r in records if r.get('type') in ('snapshot', 'end')]
    if not frames: return 'Run started; no samples yet.'
    latest = frames[-1]
    rows = [f'Gravity Arena {header["version"]} | {header["map"]} | seed {header["seed"]}',
            f'{latest["t"]:.1f} simulated seconds | {latest.get("result", "Live / incomplete")}',
            f'Body collisions: {latest["collisions"]} | Missed catches: {latest["slips"]} | Terrain hits: {latest.get("terrain_hits", 0)}', '',
            'Name                    HP       Shots  Hit%   Kills  Damage Launch Catch']
    for f in latest['fighters']:
        hit = f'{100*f["hits"]/f["shots"]:.0f}%' if f['shots'] else '--'
        rows.append(f'{f["name"][:22]:22} {f["health"]:3.0f}/{f["max_health"]:<3.0f}  {f["shots"]:5}  {hit:>4}   {f["kills"]:3}    {f["damage"]:4.0f}   {f["launches"]:4} {f["catches"]:5}')
    # Approximate occupancy from sampled intervals; event stream retains exact change times.
    times, reloads = {}, {}
    for a, b in zip(frames, frames[1:]):
        dt = max(0, b['t']-a['t'])
        for f in a['fighters']:
            if not f['alive']: continue
            times[f['intention']] = times.get(f['intention'], 0)+dt
            if f['reload'] > 0: reloads[f['name']] = reloads.get(f['name'], 0)+dt
    rows += ['', 'Intention occupancy (approximate fighter-seconds):']
    rows += [f'  {key}: {value:.1f}s' for key, value in sorted(times.items())]
    rows += ['', 'Reload downtime (approximate simulated seconds):']
    rows += [f'  {key}: {value:.1f}s' for key, value in sorted(reloads.items())]
    from tactical_metrics import summary
    rows += ['', 'TACTICAL MEASUREMENTS']+summary([
        {'context': {'tactical': f['tactical']}} for f in latest['fighters'] if 'tactical' in f])
    configs = [r for r in records if r.get('type') == 'config']
    if configs: rows += ['', 'Last configuration: '+json.dumps(configs[-1])]
    changes = [r for r in records if r.get('type') == 'change' and ('intention' in r['changes'] or 'alive' in r['changes'])]
    rows += ['', 'Recent intentions / eliminations:']
    rows += [f'{r["t"]:6.2f}s {r["id"]} {r["changes"]} — {r["reason"]}' for r in changes[-20:]]
    if invalid: rows.append(f'Ignored {invalid} malformed/incomplete lines; report may be incomplete.')
    return '\n'.join(rows)


def latest_run():
    files = list(DIRECTORY.glob('*.jsonl'))
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def gui():
    import tkinter as tk
    from tkinter import filedialog, ttk
    root = tk.Tk()
    root.title('Gravity Arena — Telemetry Reader')
    root.geometry('1120x750')
    selected = [None]
    auto = tk.BooleanVar(value=True)
    view = tk.StringVar(value='Compilation')
    engine = tk.StringVar(value='')
    arena_filter = tk.StringVar(value='')
    partial = tk.BooleanVar(value=False)
    manual = tk.BooleanVar(value=False)
    character = tk.StringVar(value='')
    engines = tk.StringVar(value=CURRENT)      # v1.6: this engine's records, or every engine's
    source = tk.StringVar(value=BOTH)          # v1.6: watched matches, simulated ones, or both
    bar = ttk.Frame(root); bar.pack(fill='x')
    filters = ttk.Frame(root); filters.pack(fill='x')
    label = ttk.Label(root, text=''); label.pack(fill='x')
    box = tk.Text(root, wrap='none', font=('Consolas', 10))
    horizontal = ttk.Scrollbar(root, orient='horizontal', command=box.xview)
    horizontal.pack(side='bottom', fill='x')
    box.configure(xscrollcommand=horizontal.set)
    scroll = ttk.Scrollbar(root, command=box.yview); scroll.pack(side='right', fill='y')
    box.configure(yscrollcommand=scroll.set); box.pack(fill='both', expand=True)

    took = [0.0]      # seconds the last refresh needed

    def refresh():
        started = time.perf_counter()
        path = latest_run() if auto.get() else selected[0]
        try:
            if view.get() == 'Single run':
                content = report(path) if path else 'No runs yet. Start main.py, then refresh.'
            else:
                reader = compilation_report if view.get() == 'Compilation' else career_report
                content = reader(DIRECTORY / 'character_history.sqlite3', version=engine.get().strip() or None,
                                 arena=arena_filter.get().strip() or None, include_partial=partial.get(),
                                 include_manual=manual.get(), character_id=character.get().strip() or None,
                                 engine=engines.get(), source=source.get())
        except (OSError, ValueError, KeyError, TypeError) as exc: content = f'Cannot read run: {exc}'
        label.configure(text=str(path or DIRECTORY) if view.get() == 'Single run' else str(DIRECTORY / 'character_history.sqlite3'))
        position = box.yview()[0]
        box.configure(state='normal'); box.delete('1.0', 'end'); box.insert('1.0', content)
        box.configure(state='disabled'); box.yview_moveto(position)
        took[0] = time.perf_counter()-started

    def choose():
        path = filedialog.askopenfilename(initialdir=str(DIRECTORY), filetypes=[('Telemetry runs', '*.jsonl')])
        if path: selected[0] = Path(path); auto.set(False); view.set('Single run'); refresh()

    def tick():
        # v1.6: a big simulation pool takes seconds to read, so those views then wait for Refresh.
        if auto.get() and (view.get() == 'Single run' or took[0] < .5): refresh()
        root.after(2000, tick)

    ttk.Button(bar, text='Open run', command=choose).pack(side='left')
    ttk.Button(bar, text='Refresh', command=refresh).pack(side='left')
    ttk.Checkbutton(bar, text='Follow newest run (2s)', variable=auto).pack(side='left')
    choice = ttk.Combobox(bar, textvariable=view, values=('Compilation', 'Character detail', 'Single run'), state='readonly')
    choice.pack(side='left'); choice.bind('<<ComboboxSelected>>', lambda e: refresh())
    ttk.Checkbutton(filters, text='Include partial runs', variable=partial, command=refresh).pack(side='left')
    ttk.Checkbutton(filters, text='Include manual play', variable=manual, command=refresh).pack(side='left')
    for title, variable in (('Character ID:', character), ('Version:', engine), ('Map:', arena_filter)):
        ttk.Label(filters, text=title).pack(side='left')
        entry = ttk.Entry(filters, textvariable=variable, width=13)
        entry.pack(side='left'); entry.bind('<Return>', lambda e: refresh())
    for title, variable, values in (('Engine:', engines, (CURRENT, ANY)), ('Matches:', source, (BOTH, WATCHED, SIMULATED))):
        ttk.Label(filters, text=title).pack(side='left')
        picker = ttk.Combobox(filters, textvariable=variable, values=values, state='readonly', width=10)
        picker.pack(side='left'); picker.bind('<<ComboboxSelected>>', lambda e: refresh())
    refresh(); root.after(2000, tick); root.mainloop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--summary', action='store_true')
    parser.add_argument('--careers', action='store_true')
    parser.add_argument('--trends', action='store_true')
    parser.add_argument('--include-partial', action='store_true')
    parser.add_argument('--include-manual', action='store_true')
    parser.add_argument('--version')
    parser.add_argument('--arena')
    parser.add_argument('--character')
    parser.add_argument('--all-engines', action='store_true', help='include records played with older fighting rules')
    parser.add_argument('--source', choices=(BOTH, WATCHED, SIMULATED), default=BOTH)
    parser.add_argument('path', nargs='?')
    args = parser.parse_args()
    chosen = dict(engine=ANY if args.all_engines else CURRENT, source=args.source)
    if args.trends:
        print(compilation_report(DIRECTORY / 'character_history.sqlite3', args.version, args.arena, args.include_partial, args.include_manual, args.character, **chosen))
    elif args.careers:
        print(career_report(DIRECTORY / 'character_history.sqlite3', args.version, args.arena, args.include_partial, args.include_manual, args.character, **chosen))
    elif args.summary:
        path = Path(args.path) if args.path else latest_run()
        if not path: parser.exit(1, 'No telemetry runs found. Run main.py first.\n')
        try: print(report(path))
        except (OSError, ValueError, KeyError, TypeError) as exc: parser.exit(1, f'Cannot read run: {exc}\n')
    else:
        gui()
