"""v1.14: three saved team setups on the career squad page. Every file written here lives in a temporary folder."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
from pathlib import Path
import tempfile
import types
import unittest
import pygame as pg
import career as C
import career_ui
import theme as T
from characters import load_roster
from paint import Painter

ROSTER = load_roster()


def league():
    c = C.Career.create(ROSTER, [], 8, seed=4)
    c.pick(c.clubs[0]['id'])
    return c


class SetupTests(unittest.TestCase):
    def test_save_change_and_load_back(self):
        c = league()
        c.set_class(1, 'Slinger')
        c.set_role(1, 'Flank')
        c.cycle_side(1)
        c.cycle_focus()
        c.save_setup(0)
        before = c.current_setup()
        self.assertEqual((before['roles'][1], before['sides'][1], before['classes'][1]), ('Flank', 'Top', 'Slinger'))
        c.swap(1, 6)
        c.swap(0, 2)
        c.set_class(1, 'Tank')
        c.set_class(6, 'Healer')
        c.set_role(3, 'Escort')
        c.cycle_focus()
        self.assertNotEqual(c.current_setup(), before)
        self.assertEqual(c.setups[0], before)                         # a copy: later tweaks do not touch it
        self.assertEqual(c.load_setup(0), [])
        self.assertEqual(c.current_setup(), before)
        self.assertEqual(c.preset(c.control)['roles'], before['roles'])

    def test_auto_roles_and_empty_slots(self):
        c = league()
        c.save_setup(2)
        self.assertIsNone(c.setups[2]['roles'])
        c.set_role(0, 'Hold')
        c.load_setup(2)
        self.assertNotIn('roles', c.club(c.control))                  # back on Auto roles
        with self.assertRaises(ValueError): c.load_setup(0)

    def test_players_who_left_or_joined(self):
        c = league()
        club = c.club(c.control)
        c.set_role(2, 'Advance')
        c.save_setup(0)
        gone, cls = club['members'][2], club['classes'][2]
        c._leave(club, gone)
        new = next(x for x in c.data['free_agents'])
        c._join(club, new)
        squad = set(c.squad(c.control))
        changes = c.load_setup(0)
        self.assertEqual([a for a, _ in changes], [gone])
        self.assertEqual(club['members'][2], changes[0][1])
        self.assertEqual((club['classes'][2], club['roles'][2]), (cls, 'Advance'))
        self.assertEqual(set(c.squad(c.control)), squad)              # nobody added, lost or doubled
        self.assertEqual(len(c.squad(c.control)), len(squad))
        self.assertEqual((len(club['members']), len(club['bench'])), (len(club['classes']), len(club['bench_classes'])))

    def test_saved_with_the_career_and_old_saves_open(self):
        c = league()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'career_x.json'
            c.save(path)
            old = C.Career.load(path, ROSTER)
            self.assertEqual(old.setups, [None]*C.SETUP_SLOTS)
            old.save_setup(1)
            old.save(path)
            self.assertEqual(C.Career.load(path, ROSTER).setups[1], old.current_setup())

    def test_buttons(self):
        with tempfile.TemporaryDirectory() as folder:
            scr = career_ui.CareerScreen(folder, types.SimpleNamespace(roster=ROSTER, teams=[], assignments=[None, None]))
            scr.runner.add = lambda *a, **k: None
            c = scr.c = league()
            c.path = Path(folder)/'c.json'
            scr.page = 'squad'
            click = lambda r: scr.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=r.center), r.center)
            click(scr.setup_load[0])                                  # empty: nothing happens
            self.assertEqual(c.setups[0], None)
            click(scr.setup_save[0])
            first = c.setups[0]
            c.set_class(0, 'Slinger' if first['classes'][0] != 'Slinger' else 'Shock')
            click(scr.setup_save[0])                                  # in use: asks first
            self.assertEqual((c.setups[0], scr.setup_sure), (first, 0))
            click(scr.setup_load[0])                                  # any other click calls it off
            self.assertEqual((c.current_setup(), scr.setup_sure), (first, None))
            c.set_class(0, 'Slinger' if first['classes'][0] != 'Slinger' else 'Shock')
            click(scr.setup_save[0]), click(scr.setup_save[0])
            self.assertNotEqual(c.setups[0], first)
            pg.font.init()
            canvas = Painter(pg.Surface(T.LOGICAL))
            canvas.mouse = scr.setup_load[0].center                   # with the hover box
            scr.draw(canvas)
            scr.runner.stop()


if __name__ == '__main__': unittest.main()
