"""Drives the real window with generated mouse/keyboard events."""
import tkinter as tk
import unittest

import game
from game import CELL, App


class WindowTest(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.app = App(self.root)
        self.root.update()

    def tearDown(self):
        self.root.destroy()

    def key(self, k):
        self.root.focus_force()
        self.app.on_key(type("E", (), {"keysym": k})())
        self.root.update()

    def click(self, x, y, right=False):
        ev = type("E", (), {"x": x, "y": y})()
        (self.app.on_right if right else self.app.on_left)(ev)
        self.root.update()

    def test_menu_buttons_and_keys(self):
        self.assertEqual(self.app.screen, "menu")
        self.click(game.WIN_W / 2 - 120, 410)          # EASY button
        self.assertEqual(self.app.game.level, "easy")
        self.key("m")
        self.key("2")
        self.assertEqual(self.app.game.level, "hard")

    def test_mouse_places_turns_removes_mirror(self):
        self.key("1")
        g = self.app.game
        self.click(5 * CELL + 10, 5 * CELL + 10)
        self.assertEqual(g.grid[5][5], game.SLASH)
        self.click(5 * CELL + 10, 5 * CELL + 10)
        self.assertEqual(g.grid[5][5], game.BACKSLASH)
        self.click(5 * CELL + 10, 5 * CELL + 10, right=True)
        self.assertEqual(g.grid[5][5], game.EMPTY)
        self.click(game.BOARD_W + 50, 100)              # panel click does nothing
        self.assertEqual(g.mirrors_left, 8)

    def test_pause_result_and_restart(self):
        self.key("2")
        self.key("space")
        self.assertTrue(self.app.paused)
        self.key("space")
        g = self.app.game
        g.lives = 1
        g.direction = (1, 0)
        while g.state == "playing":
            g.step()
        self.app.loop()
        self.assertEqual(self.app.screen, "result")
        self.click(game.BOARD_W / 2 - 120, 370)         # RESTART button
        self.assertEqual(self.app.screen, "game")
        self.assertEqual(self.app.game.state, "playing")


if __name__ == "__main__":
    unittest.main()
