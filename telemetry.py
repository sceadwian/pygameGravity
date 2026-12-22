"""Local JSONL telemetry; no network or simulation RNG use."""
import atexit
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid
from version import VERSION
from career_stats import CareerStore
from arena_maps import POLYGONS

DIRECTORY = Path(__file__).resolve().parent / 'telemetry_runs'


def fighter_state(f):
    return dict(id=f.character_id, name=f.name, team=f.team, fighter_class=f.fighter_class, alive=f.alive,
                health=f.health, max_health=f.max_health, x=round(f.pos.x, 3), y=round(f.pos.y, 3),
                speed=round(f.vel.length(), 2), state=f.state, intention=f.intention,
                reason=f.reason, human=f.human, ammo=f.ammo, reload=round(f.reload, 3),
                shots=f.shots, hits=f.hits, damage=f.damage, kills=f.kills,
                launches=f.launches, catches=f.catches,
                exposed=f.exposed, isolated=f.isolated,
                partner=(f.support_target or f.regroup_target).character_id if (f.support_target or f.regroup_target) else None,
                route=[[round(p.x, 2), round(p.y, 2)] for p in f.planned_route], tactical=dict(f.tactical),
                weapon=f.weapon, magazine=f.magazine, heal_pool=round(f.heal_pool, 1),
                healing_done=round(f.healing_done, 1), healing_received=round(f.healing_received, 1),
                beam=f.beam_target.character_id if f.beam_target is not None else None,
                shield_hp=round(f.shield_hp, 1), shield_up=f.shield_up,
                damage_blocked=round(f.damage_blocked, 1), shield_breaks=f.shield_breaks,
                damage_taken=round(f.damage_taken, 1), healing_self=round(f.healing_self, 1),
                heal_saves=f.heal_saves, shots_blocked=f.shots_blocked, restocking=f.medkit_restocking,
                role=f.role, desperate=f.desperate, trait_note=f.trait_note)


HISTORY_SECONDS = 5      # the character history is saved this often in a match, and when it ends


class Recorder:
    def __init__(self, directory=DIRECTORY, enabled=True):
        self.directory = Path(directory)
        self.enabled = enabled
        self.file = None
        self.world = None
        self.error = ''
        self.path = None
        self.career = None
        atexit.register(self.close)

    def write(self, record):
        if not self.file:
            return
        try:
            self.file.write(json.dumps(record, ensure_ascii=False)+'\n')
            self.file.flush()
        except OSError as exc:
            self.error = str(exc)
            print('Telemetry disabled:', exc)
            self.file.close()
            self.file = None
            self.enabled = False

    def start(self, world):
        self.close('restart')
        self.world = world
        self.previous = {}
        self.config = None
        self.next_sample = self.next_history = 0
        self.last_tick = -1
        self.manual_ids = set()
        self.calls_written = 0
        if not self.enabled:
            return
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
            self.path = self.directory / f'{stamp}_{uuid.uuid4().hex[:8]}.jsonl'
            self.file = self.path.open('w', encoding='utf-8')
            try:
                self.career = CareerStore(self.directory / 'character_history.sqlite3')
            except Exception as exc:
                self.error = f'{type(exc).__name__}: {exc}'
                print('Character history unavailable:', exc)
                self.career = None
        except OSError as exc:
            self.error = str(exc)
            print('Telemetry unavailable:', exc)
            self.enabled = False
            return
        self.write(dict(type='header', schema=1, version=VERSION, utc=stamp, seed=world.seed,
                        map=world.map_name, size=[world.width, world.height], sample_seconds=.5,
                        terrain_polygons=POLYGONS.get(world.map_index, ()),
                        teams=world.team_presets, random_classes=world.random_classes,
                        roles=[f.role for f in world.fighters], call_mode=world.call_mode[:], personality=world.personality,
                        series=world.series, mode=world.mode,
                        roster=[dict(id=f.character_id, name=f.name, fighter_class=f.fighter_class, ratings=f.ratings,
                                     source_attributes=f.source_attributes) for f in world.fighters]))
        self.record(world, 1)

    def record(self, world, speed=1):
        if not self.file or self.last_tick == world.ticks:
            return
        self.last_tick = world.ticks
        config = dict(settings=asdict(world.settings), mentalities=world.mentalities[:],
                      spacing=world.spacing[:], support=world.support[:], playback=speed)
        if config != self.config:
            self.write(dict(type='config', t=world.time, **config))
            self.config = config
        for change in world.call_history[self.calls_written:]:
            # v0.31: one line per team-call change (time, team, call, reason).
            self.write(dict(type='call', **change))
        self.calls_written = len(world.call_history)
        for f in world.fighters:
            if f.human: self.manual_ids.add(f.character_id)
            state = fighter_state(f)
            old = self.previous.get(f.character_id)
            if old:
                changes = {k: state[k] for k in ('alive', 'state', 'intention', 'human', 'shots', 'hits', 'kills', 'launches', 'catches', 'partner', 'beam', 'shield_up', 'shield_breaks') if state[k] != old[k]}
                if bool(old['reload']) != bool(state['reload']):
                    changes['reload'] = state['reload']
                if changes:
                    self.write(dict(type='change', t=world.time, id=f.character_id,
                                    changes=changes, reason=f.reason))
            self.previous[f.character_id] = state
        if world.time >= self.next_sample or world.round_over:
            self.write(dict(type='snapshot', t=world.time, fighters=list(self.previous.values()),
                            collisions=world.collisions, slips=world.slips,
                            terrain_hits=world.terrain_hits,
                            terrain=[[c.x, c.y, r] for c, r in world.islands],
                            terrain_cuts=[dict(bounds=list(k), cuts=rock.cuts) for k, rock in world.damaged_terrain.items()]))
            self.next_sample = world.time+.5
            if world.time >= self.next_history:      # v1.14.1: a save takes about 7 ms, so not with every snapshot
                self.save_history()
                self.next_history = world.time+HISTORY_SECONDS
        if world.round_over:
            self.close('round_finished')

    def close(self, reason='exit'):
        if self.file:
            self.save_history()
            self.write(dict(type='end', t=self.world.time, reason=reason,
                            result=self.world.result or 'Unfinished',
                            fighters=[fighter_state(f) for f in self.world.fighters],
                            collisions=self.world.collisions, slips=self.world.slips,
                            terrain_hits=self.world.terrain_hits,
                            # v0.35 Core mode: control seconds per team and each change of holder.
                            core=dict(control=[round(c, 2) for c in self.world.core_control],
                                      history=self.world.core_history) if self.world.mode == 'core' else None))
            if self.file:
                self.file.close()
                self.file = None

    def save_history(self):
        if self.career:
            try:
                self.career.update(self.path.name, self.world, VERSION, self.manual_ids)
                self.error = ''
            except Exception as exc:
                # v1.6: shown in the game (main.draw_save_error); the next round tries again.
                self.error = f'{type(exc).__name__}: {exc}'
                print('Character history not saved for this round:', self.error)
                self.career = None
