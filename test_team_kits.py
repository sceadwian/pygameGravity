"""v0.26 team kits: trim colour and helmet pattern are saved, checked, carried into a match and drawn."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import json
import tempfile
import unittest
from pathlib import Path
import pygame as pg
import fighter_art as art
import theme as T
from characters import load_roster
from fighter_classes import COLORS
from teams import TeamStore


class TeamKitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.roster = load_roster()
        self.path = Path(self.temp.name)/'presets.json'
        self.store = TeamStore(self.path, self.roster)
        self.members = [c.character_id for c in self.roster[:5]]

    def tearDown(self):
        T.set_match_colors([None, None])
        self.temp.cleanup()

    def test_patterns_match_the_drawing_code(self):
        self.assertEqual(T.PATTERNS, art.PATTERNS)
        self.assertEqual(len(T.PATTERNS), 12)                          # v1.3.0: six more

    def test_v130_palette_keeps_the_first_ten(self):
        # Saved teams store colour names, so the first ten keep their names and values; fourteen are added.
        self.assertEqual(T.PALETTE_NAMES[:10], ('Cyan', 'Coral', 'Lime', 'Sky', 'Rose', 'Gold', 'Teal', 'Magenta',
                                                'Red', 'Ice'))
        self.assertEqual(T.color_of('Cyan'), (70, 223, 222))
        self.assertEqual(len(T.PALETTE_NAMES), 24)
        self.assertEqual(len(set(T.PALETTE_NAMES)), 24)
        self.assertEqual(len(set(rgb for _, rgb in T.PALETTE)), 24)
        self.assertEqual(len(T.TRIM_NAMES), 27)
        for name in T.PALETTE_NAMES:                                   # every colour has an away colour clear of it
            self.assertFalse(T.clash(name, T.default_away(name)), name)

    def test_away_colour_saved_kept_and_cleared(self):
        team = self.store.save('Orbit', self.members, color='Gold', away='Navy')
        self.assertEqual(team['away'], 'Navy')
        self.assertEqual(TeamStore(self.path, self.roster).get(team['id'])['away'], 'Navy')
        kept = self.store.save('Orbit', self.members, team['id'])               # left out: kept
        self.assertEqual((kept['away'], kept['revision']), ('Navy', 1))
        cleared = self.store.save('Orbit', self.members, team['id'], away='')   # '': back to automatic
        self.assertNotIn('away', cleared)
        self.assertEqual(T.away_of(cleared), T.default_away('Gold'))
        with self.assertRaises(ValueError): self.store.save('Orbit', self.members, team['id'], away='Lemon')
        with self.assertRaises(ValueError): self.store.save('Orbit', self.members, team['id'], away='Gold')
        again = self.store.save('Orbit', self.members, team['id'], away='Sky')
        moved = self.store.save('Orbit', self.members, team['id'], color='Cyan')  # Sky now too close: dropped
        self.assertNotIn('away', moved)
        self.assertEqual(again['away'], 'Sky')
        self.path.write_text(json.dumps(dict(schema=1, teams=[dict(
            id='x', name='X', members=self.members, revision=1, away='Lemon')])), encoding='utf-8')
        self.assertIn('away colour', TeamStore(self.path, self.roster).error)

    def test_away_kit_keeps_trim_and_pattern(self):
        a = dict(color='Navy', trim='Mint', pattern='chevron')
        b = dict(color='Navy', trim='White', pattern='ring', away='Orange')
        self.assertEqual(T.set_match_colors([a, b]), ['Navy', 'Orange'])
        self.assertEqual(T.TEAM_KITS, [('Mint', 'chevron'), ('White', 'ring')])
        c = dict(color='Navy', trim='Mint', pattern='cap')                   # automatic away = its trim colour
        self.assertEqual(T.set_match_colors([a, c]), ['Navy', 'Mint'])
        self.assertEqual(T.TEAM_KITS[1], ('Dark', 'cap'))                     # the trim would vanish on Mint

    def test_kit_saved_without_new_revision(self):
        team = self.store.save('Orbit', self.members, color='Coral')
        self.assertNotIn('trim', team)                      # old-style save: no kit fields
        again = self.store.save('Orbit', self.members, team['id'], color='Coral', trim='White', pattern='chevron')
        self.assertEqual((again['trim'], again['pattern'], again['revision']), ('White', 'chevron', 1))
        loaded = TeamStore(self.path, self.roster).get(team['id'])
        self.assertEqual((loaded['trim'], loaded['pattern']), ('White', 'chevron'))
        kept = self.store.save('Orbit', self.members, team['id'])   # leaving them out keeps them
        self.assertEqual((kept['trim'], kept['pattern']), ('White', 'chevron'))

    def test_bad_kits_refused(self):
        with self.assertRaises(ValueError): self.store.save('A', self.members, color='Gold', trim='Gold')
        with self.assertRaises(ValueError): self.store.save('A', self.members, color='Ice', trim='White')
        with self.assertRaises(ValueError): self.store.save('A', self.members, color='Gold', trim='Plaid')
        with self.assertRaises(ValueError): self.store.save('A', self.members, color='Gold', pattern='tartan')
        self.assertEqual(self.store.teams, [])
        self.path.write_text(json.dumps(dict(schema=1, teams=[dict(
            id='x', name='X', members=self.members, revision=1, pattern='tartan')])), encoding='utf-8')
        self.assertIn('helmet pattern', TeamStore(self.path, self.roster).error)

    def test_match_kits_follow_teams_and_clash_rule(self):
        a = dict(color='Cyan', trim='White', pattern='stripe')
        b = dict(color='Cyan', trim='Black', pattern='chevron')
        self.assertEqual(T.set_match_colors([a, b]), ['Cyan', 'Orange'])      # v1.3.0: b's automatic away colour
        self.assertEqual(T.TEAM_KITS, [('White', 'stripe'), ('Black', 'chevron')])
        # A trim that would vanish on the colour the clash rule moved the team to falls back to Dark.
        c = dict(color='Cyan', trim='Coral', pattern='dots')
        T.set_match_colors([a, c])
        self.assertEqual(T.TEAM_KITS[1], ('Dark', 'dots'))
        T.set_match_colors([None, {'color': 'Lime'}])     # random drafts and pre-v0.26 teams
        self.assertEqual(T.TEAM_KITS, [('Dark', 'stripe'), ('Dark', 'stripe')])
        self.assertIsNone(T.trim_rgb('Dark'))

    def test_tank_plates_stay_visible_on_gold_teams(self):
        pg.init()
        def tank(color):
            s = pg.Surface((80, 80)); s.fill((0, 0, 0))
            art.draw(s, (40, 40), -90, 3, 'Tank', art.kit_for(color), 'drifting', class_color=COLORS['Tank'])
            return [tuple(s.get_at((x, y)))[:3] for x in range(80) for y in range(80)]
        # Pixels close to the silver plate colour (the gun's highlight is close too, so compare counts).
        silver = lambda pixels: sum(sum(abs(p-q) for p, q in zip(px, art.PLATE_ALT)) < 30 for px in pixels)
        self.assertGreater(silver(tank(T.color_of('Gold'))), silver(tank(T.color_of('Cyan')))+40)


if __name__ == '__main__': unittest.main()
