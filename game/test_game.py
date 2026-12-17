import unittest

from game import (BACKSLASH, COLS, DIFFICULTY, EMPTY, FLOWER, MAPS, ROCK, ROWS, SLASH,
                  THORN, Game, reflect)


def blank_game(level="easy"):
    g = Game(level)
    g.grid = [[EMPTY] * COLS for _ in range(ROWS)]
    g.bee, g.prev, g.direction = (2, 2), (2, 2), (1, 0)
    g.flowers_total, g.collected = 1, 0
    g.grid[8][13] = FLOWER  # far away, so the game does not end by accident
    return g


class RulesTest(unittest.TestCase):
    def test_maps_have_right_size_and_one_bee(self):
        for name, rows in MAPS.items():
            self.assertEqual(len(rows), ROWS, name)
            self.assertTrue(all(len(r) == COLS for r in rows), name)
            self.assertEqual("".join(rows).count("B"), 1, name)

    def test_reflect(self):
        self.assertEqual(reflect((1, 0), SLASH), (0, -1))      # right -> up
        self.assertEqual(reflect((0, 1), SLASH), (-1, 0))      # down -> left
        self.assertEqual(reflect((1, 0), BACKSLASH), (0, 1))   # right -> down
        self.assertEqual(reflect((0, -1), BACKSLASH), (-1, 0)) # up -> left

    def test_bee_moves_by_itself(self):
        g = blank_game()
        g.step()
        self.assertEqual(g.bee, (3, 2))
        self.assertEqual(g.energy, DIFFICULTY["easy"]["energy"] - 1)

    def test_mirror_changes_path(self):
        g = blank_game()
        self.assertEqual(g.click(3, 2), "placed")
        g.step()
        self.assertEqual(g.direction, (0, -1))
        g.step()
        self.assertEqual(g.bee, (3, 1))

    def test_click_turns_and_right_click_returns(self):
        g = blank_game()
        start = g.mirrors_left
        g.click(5, 5)
        self.assertEqual(g.click(5, 5), "turned")
        self.assertEqual(g.grid[5][5], BACKSLASH)
        self.assertEqual(g.remove(5, 5), "removed")
        self.assertEqual(g.mirrors_left, start)

    def test_cannot_place_on_objects_or_bee(self):
        g = blank_game()
        g.grid[4][4] = ROCK
        self.assertEqual(g.click(4, 4), "blocked")
        self.assertEqual(g.click(2, 2), "blocked")

    def test_mirror_limit(self):
        g = blank_game()
        for i in range(g.mirrors_left):
            self.assertEqual(g.click(i, 0), "placed")
        self.assertEqual(g.click(0, 6), "no_mirrors")

    def test_rock_and_fence_bounce(self):
        g = blank_game()
        g.grid[2][3] = ROCK
        g.step()
        self.assertEqual(g.bee, (2, 2))
        self.assertEqual(g.direction, (-1, 0))
        g.bee = (0, 2)
        g.step()
        self.assertEqual(g.direction, (1, 0))

    def test_thorn_costs_life_and_can_lose(self):
        g = blank_game("hard")
        g.grid[2][3] = THORN
        g.step()
        self.assertEqual(g.lives, 0)
        self.assertEqual(g.state, "lost")

    def test_collect_all_flowers_wins(self):
        g = blank_game()
        g.grid[2][3] = FLOWER
        g.grid[8][13] = EMPTY
        g.step()
        self.assertEqual(g.state, "won")
        self.assertGreater(g.score(), 100)

    def test_energy_runs_out(self):
        g = blank_game()
        g.energy = 1
        g.step()
        self.assertEqual(g.state, "lost")
        self.assertIn("energy", g.lose_reason)

    def test_no_actions_after_end(self):
        g = blank_game()
        g.state = "lost"
        self.assertEqual(g.click(5, 5), "ignored")
        g.step()
        self.assertEqual(g.bee, (2, 2))

    def test_difficulties_really_differ(self):
        e, h = DIFFICULTY["easy"], DIFFICULTY["hard"]
        self.assertLess(h["step_ms"], e["step_ms"])
        self.assertLess(h["mirrors"], e["mirrors"])
        self.assertLess(h["lives"], e["lives"])
        self.assertGreater(Game("hard").count(THORN), Game("easy").count(THORN))

    def test_without_mirrors_bee_cannot_win_easy(self):
        # proves the player's actions decide the result
        g = Game("easy")
        while g.state == "playing":
            g.step()
        self.assertEqual(g.state, "lost")


if __name__ == "__main__":
    unittest.main()
