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
        self.assertEqual(T.set_match_colors([a, b]), ['Cyan', 'Coral'])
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
