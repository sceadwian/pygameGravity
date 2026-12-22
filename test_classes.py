"""Stage 2a: fighter classes, class fit, preset storage and random-side class modes."""
import json
import random
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
from pathlib import Path
import tempfile
import unittest
import pygame as pg
from characters import load_roster
from fighter_classes import CLASSES, ATTACK_CLASSES, fit, best_fit, mixed_classes, lineup_classes
from teams import TeamStore, preset_classes
from team_builder import TeamBuilder, class_chip
from simulation import World


class ClassTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.roster = load_roster()
        self.ids = [c.character_id for c in self.roster]
        self.store = TeamStore(self.folder/'presets.json', self.roster)

    def test_fit_comes_from_attributes_and_differs_between_characters(self):
        for c in self.roster:
            for cls in CLASSES: self.assertTrue(1 <= fit(c, cls) <= 99)
        # The roster should contain natural candidates for each class.
        self.assertEqual({best_fit(c) for c in self.roster}, set(CLASSES))

    def test_classes_saved_with_revision_and_old_presets_load_as_assault(self):
        team = self.store.save('Medics', self.ids[:5], classes=['Healer', 'Assault', 'Tank', 'Assault', 'Assault'])
        self.assertEqual(team['revision'], 1)
        loaded = TeamStore(self.store.path, self.roster)
        self.assertEqual(preset_classes(loaded.get(team['id']))[:3], ['Healer', 'Assault', 'Tank'])
        same = loaded.save('Medics 2', self.ids[:5], team['id'], classes=preset_classes(team))
        self.assertEqual(same['revision'], 1)  # rename only
        changed = loaded.save('Medics 2', self.ids[:5], team['id'], classes=['Tank']*5)
        self.assertEqual(changed['revision'], 2)
        with self.assertRaises(ValueError): loaded.save('Bad', self.ids[5:10], classes=['Wizard']*5)
        # A v0.16 file without classes or random_classes keeps working, with no spurious revision.
        old = dict(schema=1, teams=[dict(id='abc', name='Old', members=self.ids[5:10], revision=3)],
                   assignments=['abc', None])
        path = self.folder/'old.json'
        path.write_text(json.dumps(old), encoding='utf-8')
        legacy = TeamStore(path, self.roster)
        self.assertFalse(legacy.error)
        self.assertEqual(legacy.random_classes, 'assault')
        self.assertEqual(preset_classes(legacy.get('abc')), ['Assault']*5)
        self.assertEqual(legacy.save('Old', self.ids[5:10], 'abc', classes=['Assault']*5)['revision'], 3)

    def test_random_class_mode_persists_and_mixed_is_deterministic(self):
        self.store.set_random_classes('mixed')
        self.assertEqual(TeamStore(self.store.path, self.roster).random_classes, 'mixed')
        with self.assertRaises(ValueError): self.store.set_random_classes('chaos')
        five = self.roster[:5]
        classes = mixed_classes(five)
        self.assertEqual((classes.count('Healer'), classes.count('Tank')), (1, 1))
        healer = classes.index('Healer')
        self.assertEqual(fit(five[healer], 'Healer'), max(fit(c, 'Healer') for c in five))
        self.assertEqual(lineup_classes(None, five, 'assault'), ['Assault']*5)
        self.assertEqual(lineup_classes(None, five, 'mixed'), classes)

    def test_mixed_by_fit_uses_every_class(self):
        # v0.43: one Healer, one Tank, the other three their best attack class, at most one of each but Assault.
        seen = set()
        for seed in range(200):
            five = random.Random(seed).sample(self.roster, 5)
            classes = mixed_classes(five)
            self.assertEqual(mixed_classes(five), classes)                       # deterministic
            self.assertEqual((classes.count('Healer'), classes.count('Tank')), (1, 1))
            for cls in set(classes) - {'Assault'}: self.assertEqual(classes.count(cls), 1, classes)
            others = [i for i, c in enumerate(classes) if c not in ('Healer', 'Tank')]
            tank = classes.index('Tank')
            self.assertEqual(fit(five[tank], 'Tank'), max(fit(five[i], 'Tank') for i in others+[tank]))
            best = max(others, key=lambda i: max(fit(five[i], c) for c in ATTACK_CLASSES))
            self.assertEqual(fit(five[best], classes[best]), max(fit(five[best], c) for c in ATTACK_CLASSES))
            seen.update(classes)
        self.assertEqual(seen, set(CLASSES))

    def test_world_applies_preset_and_random_classes(self):
        team = self.store.save('Shield wall', self.ids[:5], classes=['Tank', 'Tank', 'Healer', 'Assault', 'Assault'])
        w = World(42, teams=[team, None], random_classes='mixed')
        self.assertEqual([f.fighter_class for f in w.fighters[:5]], ['Tank', 'Tank', 'Healer', 'Assault', 'Assault'])
        random_side = [f.fighter_class for f in w.fighters[5:]]
        self.assertEqual((random_side.count('Healer'), random_side.count('Tank')), (1, 1))
        self.assertTrue(set(random_side) <= set(CLASSES))                  # v0.43: any class may be drafted
        plain = World(42)
        self.assertEqual({f.fighter_class for f in plain.fighters}, {'Assault'})

    def test_assault_classes_replay_like_a_pre_class_preset_and_tanks_differ(self):
        # Class machinery never touches the RNG: an old preset without classes and an all-Assault
        # preset of the same five play identically; a Tank lineup (v0.19 shield) plays differently.
        ids = [f.character_id for f in World(44, map_index=5).fighters[:5]]
        team = dict(id='t', name='T', revision=1, members=ids)
        worlds = [World(44, map_index=5, teams=[dict(team, **extra), None])
                  for extra in ({}, dict(classes=['Assault']*5), dict(classes=['Tank']*5))]
        for _ in range(1200):
            for w in worlds: w.step()
        old, assault, tanks = [[(f.pos, f.health, f.shots) for f in w.fighters] for w in worlds]
        self.assertEqual(old, assault)
        self.assertNotEqual(assault, tanks)

    def test_builder_cycles_class_and_requires_save(self):
        pg.init()
        builder = TeamBuilder(self.folder/'presets.json', self.folder/'history.sqlite3')
        builder.name = 'Cycle'
        for cid in self.ids[:5]: builder.add_member(cid)
        builder.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=class_chip(0).center), class_chip(0).center)
        self.assertEqual(builder.classes[0], 'Healer')
        self.assertEqual(len(builder.members), 5)  # the chip click did not remove the player
        builder.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=builder.buttons['save'].center),
                       builder.buttons['save'].center)
        self.assertEqual(preset_classes(builder.store.get(builder.team_id))[0], 'Healer')
        builder.cycle_class(0)
        with self.assertRaises(ValueError): builder.saved_draft()
        builder.remove_member(0)
        self.assertEqual(len(builder.classes), 4)


if __name__ == '__main__': unittest.main()
