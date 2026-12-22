"""v0.51: the extra characters (100 made up, v0.51.1: 50 from Game of Thrones, Dune and Battlestar Galactica; v0.66.1: 264 more from series, sport,
science, philosophy, religion and myth) (gravity_extra_characters.csv) load after the master roster, look like it on
average (a little weaker), and never change random sides or sweeps."""
import csv
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import statistics as st
import tempfile
import unittest
from pathlib import Path
import characters
from characters import load_roster, master_only, EXTRA_PATH, ROSTER_PATH
import career as C
from teams import draft_teams


class ExtraRosterTests(unittest.TestCase):
    def test_extras_load_after_the_master(self):
        roster = load_roster()
        master = load_roster(extra_path=False)
        self.assertEqual(len(master), 123)
        self.assertEqual([c.character_id for c in roster[:len(master)]], [c.character_id for c in master])
        extras = [c for c in roster if c.extra]
        # v0.66.1: +264, v0.66.2: +45 (races), v1.3.1: +100 (books), v1.4.0: -64 fill-in humans, +72 (games, music)
        self.assertEqual(len(extras), 567)
        ids = [int(c.character_id[3:]) for c in extras]
        self.assertEqual(ids, sorted(set(ids)))                          # in order, none twice (gaps where rows left)
        self.assertEqual((ids[0] >= 1, ids[-1]), (True, 631))
        self.assertTrue(all(c.character_id.startswith('GAX') for c in extras))
        self.assertEqual(master_only(roster), [c for c in roster if not c.extra])
        self.assertEqual(len({c.name.casefold() for c in roster}), len(roster))       # no name twice

    def test_same_columns_and_ranges(self):
        with ROSTER_PATH.open(encoding='utf-8-sig', newline='') as a, EXTRA_PATH.open(encoding='utf-8-sig', newline='') as b:
            ra, rb = csv.DictReader(a), csv.DictReader(b)
            self.assertEqual(ra.fieldnames, rb.fieldnames)
            rows = list(rb)
        attrs = ra.fieldnames[ra.fieldnames.index('strength'):]
        for row in rows:
            for a in attrs: self.assertTrue(1 <= int(row[a]) <= 99, (row['character_id'], a))
            self.assertTrue(row['display_name'] and len(row['short_name']) == 3 and row['species'])

    def test_a_little_weaker_than_the_master_on_average(self):
        roster = load_roster()
        master = [C.strength(c) for c in roster if not c.extra]
        extra = [C.strength(c) for c in roster if c.extra]
        gap = st.mean(master)-st.mean(extra)
        self.assertTrue(1 <= gap <= 6, gap)
        # Up to v0.66.2 the extras stayed inside the master's range; v1.3.1's book characters are wider on purpose.
        early = [C.strength(c) for c in roster if c.extra and int(c.character_id[3:]) <= 459]
        self.assertLessEqual(max(early), max(master))
        self.assertGreaterEqual(min(early), min(master))

    def test_random_sides_never_take_extras(self):
        roster = load_roster()
        for seed in range(40):
            players, _ = draft_teams(roster, seed)
            self.assertFalse(any(p.extra for p in players))
        self.assertEqual([p.character_id for p in draft_teams(roster, 7)[0]],
                         [p.character_id for p in draft_teams(load_roster(extra_path=False), 7)[0]])

    def test_other_roster_files_load_without_extras_and_ids_stay_unique(self):
        with tempfile.TemporaryDirectory() as folder:
            master = Path(folder)/'m.csv'
            master.write_text(ROSTER_PATH.read_text(encoding='utf-8-sig'), encoding='utf-8-sig')
            self.assertEqual(len(load_roster(master)), 123)
            clash = Path(folder)/'x.csv'
            first = next(csv.DictReader(EXTRA_PATH.open(encoding='utf-8-sig')))['character_id']
            text = EXTRA_PATH.read_text(encoding='utf-8-sig').replace(first, 'CHR0001')
            clash.write_text(text, encoding='utf-8-sig')
            with self.assertRaises(ValueError): load_roster(master, clash)

    def test_careers_get_full_benches_and_many_free_agents(self):
        c = C.Career.create(load_roster(), [], 16, seed=2)
        rest = len(load_roster())-16*(C.STARTERS+C.BENCH)                   # v1.2: 5 + 5
        # v1.4: FA_START free agents at first, the rest wait to arrive season by season
        self.assertEqual((c.data['settings']['bench'], len(c.data['free_agents']), len(c.data['waiting'])),
                         (C.BENCH, C.FA_START, rest-C.FA_START))

    def test_franchise_characters_keep_their_signature_traits(self):
        by_name = {c.name: c for c in load_roster() if c.extra}
        self.assertGreaterEqual(by_name['Tyrion'].source_attributes['intelligence'], 90)
        self.assertLessEqual(by_name['Tyrion'].source_attributes['strength'], 30)
        self.assertGreaterEqual(by_name['The Mountain'].source_attributes['strength'], 90)
        self.assertGreaterEqual(by_name['Starbuck'].source_attributes['coordination'], 90)
        franchise = [C.strength(c) for c in load_roster() if c.extra and 100 < int(c.character_id[3:]) <= 459]
        master = [C.strength(c) for c in load_roster(extra_path=False)]
        self.assertLess(abs(st.mean(franchise)-st.mean(master)), 1.5)      # like the master on average


    def test_v0661_characters_have_backstories_and_fit_their_type(self):
        with EXTRA_PATH.open(encoding='utf-8-sig', newline='') as f: rows = list(csv.DictReader(f))
        self.assertTrue(all('Backstory:' in r['description'] for r in rows))      # every extra has one
        new = [r for r in rows if 150 < int(r['character_id'][3:]) <= 414]
        self.assertEqual(len(new), 264)
        by = {r['display_name']: r for r in new}
        self.assertTrue(by['Zoro']['description'].startswith('From One Piece'))
        for name in ('Mark Zuckerberg', 'Jeff Bezos', 'Bill Gates', 'Steve Jobs', 'Sam Altman'):      # tech: weak, bright
            self.assertLessEqual(int(by[name]['strength']), 40, name)
            self.assertGreaterEqual(int(by[name]['intelligence']), 80, name)
        self.assertLessEqual(int(by['Guy Fieri']['speed']), 35)
        self.assertGreaterEqual(int(by['Guy Fieri']['charisma']), 85)
        self.assertGreaterEqual(int(by['Gordon Ramsay']['aggression']), 80)
        self.assertLessEqual(int(by['Jamie Oliver']['strength']), 50)
        roster = {c.name: c for c in load_roster() if c.extra and 150 < int(c.character_id[3:]) <= 414}
        from fighter_classes import best_fit, CLASSES
        counts = {cls: sum(best_fit(c) == cls for c in roster.values()) for cls in CLASSES}
        self.assertGreaterEqual(min(counts.values()), 20, counts)                 # every class well covered
        self.assertLessEqual(max(counts.values()), 50, counts)


    def test_v0662_woopie_races_fifteen_each_and_every_class(self):
        with EXTRA_PATH.open(encoding='utf-8-sig', newline='') as f: rows = list(csv.DictReader(f))
        new = [r for r in rows if 414 < int(r['character_id'][3:]) <= 459]
        self.assertEqual({sp: sum(r['species'] == sp for r in new) for sp in ('dwarf', 'elf', 'mossfolk')},
                         dict(dwarf=15, elf=15, mossfolk=15))
        self.assertTrue(all('Woopie world' in r['description'] and 'Backstory:' in r['description'] for r in new))
        from fighter_classes import best_fit, CLASSES
        made = [c for c in load_roster() if c.extra and 414 < int(c.character_id[3:]) <= 459]
        self.assertEqual({best_fit(c) for c in made}, set(CLASSES))

    def test_v131_book_characters_same_average_wider_spread(self):
        # The user (2026-12-18): 100 characters from the Woopie Library books, similar quality to the earlier
        # extras on average but a much wider spread: some really poor, some really good.
        with EXTRA_PATH.open(encoding='utf-8-sig', newline='') as f: rows = list(csv.DictReader(f))
        new = [r for r in rows if 460 <= int(r['character_id'][3:]) <= 559]
        self.assertEqual(len(new), 100)
        self.assertTrue(all(r['description'].startswith('From the Woopie Library, ') and 'Backstory:' in r['description']
                            for r in new))
        names = {r['display_name'] for r in new}
        for name in ('Fifi', 'Vando the Frox', 'Captain Flippers', 'Princess Armpit Hair', 'Ilar Fen', 'Eyrethin',
                     'Borin Slateborn', 'Durni Goodstone', 'Aelthar', 'Alyosha', 'Wurmfather Grohl', 'Minister Sock'):
            self.assertIn(name, names)
        roster = load_roster()
        made = [c for c in roster if c.extra and 460 <= int(c.character_id[3:]) <= 559]
        early = [C.strength(c) for c in roster if c.extra and int(c.character_id[3:]) <= 459]
        s = [C.strength(c) for c in made]
        self.assertLess(abs(st.mean(s)-st.mean(early)), 1.5)               # same average (v1.4: the fill-in humans left) ...
        self.assertGreater(st.pstdev(s), 1.7*st.pstdev(early))              # ... much wider spread
        self.assertLess(min(s), 46)
        self.assertGreater(max(s), 86)
        from fighter_classes import best_fit, CLASSES
        counts = {cls: sum(best_fit(c) == cls for c in made) for cls in CLASSES}
        self.assertGreaterEqual(min(counts.values()), 8, counts)
        by = {c.name: c for c in made}
        self.assertGreaterEqual(by['Wurmfather Grohl'].source_attributes['strength'], 90)
        self.assertLessEqual(by['Minister Sock'].source_attributes['strength'], 10)
        self.assertLessEqual(characters.health_bonus(by['Malgrath']), 8)    # star health capped like the master's best

    def test_v140_fill_in_humans_out_and_games_and_music_in(self):
        # The user (2026-12-18): remove the made-up humans (the other races stay) and add characters from World of
        # Warcraft, Stardew Valley, Mario, Zelda, nu metal and 1980s-2000s music, on races the roster already has.
        # Seven made-up humans stay because the user's saved teams use them.
        with EXTRA_PATH.open(encoding='utf-8-sig', newline='') as f: rows = list(csv.DictReader(f))
        made_up = [r for r in rows if int(r['character_id'][3:]) <= 100]
        self.assertEqual(sorted(r['display_name'] for r in made_up if r['species'] == 'human'),
                         ['Dara Maraka', 'Dario Stavrin', 'Fabian Salik', 'Janek Dalsen', 'Lev Salmann', 'Oskar Gaross',
                          'Soren Wexwen'])
        self.assertEqual(len(made_up), 36)                                    # 29 other races + 7 humans
        new = [r for r in rows if int(r['character_id'][3:]) >= 560]
        self.assertEqual(len(new), 72)
        older = {r['species'] for r in rows if int(r['character_id'][3:]) < 560}
        with ROSTER_PATH.open(encoding='utf-8-sig', newline='') as f: older |= {r['species'] for r in csv.DictReader(f)}
        self.assertLessEqual({r['species'] for r in new}, older)               # no new races
        sources = ('From World of Warcraft: ', 'From Stardew Valley: ', 'From Super Mario: ', 'From The Legend of Zelda: ',
                   'Nu metal: ', 'Music of the 1980s-2000s: ')
        self.assertEqual({next(s for s in sources if r['description'].startswith(s)) for r in new}, set(sources))
        self.assertTrue(all('Backstory:' in r['description'] for r in new))
        names = {r['display_name'] for r in new}
        for name in ('Anduin Wrynn', 'Malfurion Stormrage', "Kel'Thuzad", 'Leah', 'Krobus', 'Luigi', 'Princess Peach',
                     'Princess Zelda', 'Ganondorf', 'Chester Bennington', 'Amy Lee', 'Freddie Mercury', 'Slash'):
            self.assertIn(name, names)
        roster = load_roster()
        batch = [c for c in roster if c.extra and int(c.character_id[3:]) >= 560]
        s = [C.strength(c) for c in batch]
        self.assertTrue(60 < st.mean(s) < 75 and min(s) < 46 and max(s) > 85, (st.mean(s), min(s), max(s)))
        from fighter_classes import best_fit, CLASSES
        counts = {cls: sum(best_fit(c) == cls for c in batch) for cls in CLASSES}
        self.assertGreaterEqual(min(counts.values()), 8, counts)

    def test_v150_longer_backstories_for_games_and_music(self):
        # The user (2026-12-18): background for the 72 new characters, so their profiles are not thin.
        import textwrap
        with EXTRA_PATH.open(encoding='utf-8-sig', newline='') as f: rows = list(csv.DictReader(f))
        new = [r for r in rows if int(r['character_id'][3:]) >= 560]
        for r in new:
            story = r['description'].split('Backstory: ')[1]
            self.assertGreaterEqual(len(story.split('. ')), 2, r['display_name'])        # at least two sentences
            self.assertGreater(len(story), 120, r['display_name'])
            self.assertLessEqual(len(textwrap.wrap(r['description'], 58)), 8, r['display_name'])   # fits the profile
            self.assertLessEqual(len(textwrap.wrap(r['description'], 96)), 5, r['display_name'])   # and the market


if __name__ == '__main__':
    unittest.main()
