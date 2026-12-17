"""Mirror Garden - an original window game.

A bee flies on its own across a garden grid. The player never steers the bee:
the only tool is placing and turning mirrors that deflect its flight. Guide the
bee to every flower before its energy runs out, and keep it away from thorns.
"""

import tkinter as tk

COLS, ROWS = 14, 9
CELL = 56
BOARD_W, BOARD_H = COLS * CELL, ROWS * CELL
PANEL_W = 300
WIN_W, WIN_H = BOARD_W + PANEL_W, BOARD_H

EMPTY, ROCK, THORN, FLOWER = ".", "R", "T", "F"
SLASH, BACKSLASH = "/", "\\"

# Two hand-made gardens. "B" is the bee start (it always starts flying right).
MAPS = {
    "easy": [
        "..............",
        "..F.....R.....",
        "......T.......",
        ".R.........F..",
        ".....F........",
        "..........T...",
        "..F....R......",
        ".........F....",
        "B.............",
    ],
    "hard": [
        "...T......F...",
        "..F..R..T.....",
        "......T....R..",
        ".R..F......F..",
        "...T....T.....",
        ".....R.....T..",
        "..F.T...F.....",
        "....T......R..",
        "B..........T..",
    ],
}

DIFFICULTY = {
    #           step time (ms), mirrors, energy, lives
    "easy": {"step_ms": 420, "mirrors": 8, "energy": 260, "lives": 3},
    "hard": {"step_ms": 190, "mirrors": 5, "energy": 170, "lives": 1},
}


def reflect(direction, mirror):
    """Return the new flight direction after hitting a mirror (screen y goes down)."""
    dx, dy = direction
    if mirror == SLASH:      # "/" : right -> up, up -> right
        return (-dy, -dx)
    if mirror == BACKSLASH:  # "\" : right -> down, down -> right
        return (dy, dx)
    return direction


class Game:
    """All game rules, independent of the window (so it can be tested)."""

    def __init__(self, level="easy"):
        self.level = level
        cfg = DIFFICULTY[level]
        self.step_ms = cfg["step_ms"]
        self.mirrors_left = cfg["mirrors"]
        self.energy = cfg["energy"]
        self.lives = cfg["lives"]
        self.grid = []
        self.bee = (0, 0)
        for y, row in enumerate(MAPS[level]):
            line = []
            for x, ch in enumerate(row):
                if ch == "B":
                    self.bee = (x, y)
                    ch = EMPTY
                line.append(ch)
            self.grid.append(line)
        self.prev = self.bee
        self.direction = (1, 0)
        self.flowers_total = self.count(FLOWER)
        self.collected = 0
        self.steps = 0
        self.state = "playing"  # playing / won / lost
        self.lose_reason = ""
        self.events = []        # (kind, x, y) for visual feedback

    def count(self, kind):
        return sum(row.count(kind) for row in self.grid)

    def cell(self, x, y):
        return self.grid[y][x]

    def inside(self, x, y):
        return 0 <= x < COLS and 0 <= y < ROWS

    # ----- player actions -------------------------------------------------
    def click(self, x, y):
        """Left click: place "/" on an empty cell, or turn an existing mirror."""
        if self.state != "playing" or not self.inside(x, y):
            return "ignored"
        here = self.grid[y][x]
        if here == SLASH:
            self.grid[y][x] = BACKSLASH
            self.events.append(("turn", x, y))
            return "turned"
        if here == BACKSLASH:
            self.grid[y][x] = SLASH
            self.events.append(("turn", x, y))
            return "turned"
        if here != EMPTY or (x, y) == self.bee:
            self.events.append(("deny", x, y))
            return "blocked"
        if self.mirrors_left <= 0:
            self.events.append(("deny", x, y))
            return "no_mirrors"
        self.grid[y][x] = SLASH
        self.mirrors_left -= 1
        self.events.append(("place", x, y))
        return "placed"

    def remove(self, x, y):
        """Right click: take a mirror back so it can be used again."""
        if self.state != "playing" or not self.inside(x, y):
            return "ignored"
        if self.grid[y][x] in (SLASH, BACKSLASH):
            self.grid[y][x] = EMPTY
            self.mirrors_left += 1
            self.events.append(("remove", x, y))
            return "removed"
        return "ignored"

    # ----- automatic movement ---------------------------------------------
    def step(self):
        """Move the bee one cell. Called by the timer, never by the player."""
        if self.state != "playing":
            return
        self.steps += 1
        self.energy -= 1
        self.prev = self.bee
        x, y = self.bee
        dx, dy = self.direction
        nx, ny = x + dx, y + dy
        if not self.inside(nx, ny) or self.grid[ny][nx] == ROCK:
            # bounce back from the fence or a rock
            self.direction = (-dx, -dy)
            self.events.append(("bounce", x, y))
        else:
            self.bee = (nx, ny)
            here = self.grid[ny][nx]
            if here == FLOWER:
                self.grid[ny][nx] = EMPTY
                self.collected += 1
                self.events.append(("flower", nx, ny))
            elif here == THORN:
                self.lives -= 1
                self.direction = (-dx, -dy)
                self.events.append(("thorn", nx, ny))
            elif here in (SLASH, BACKSLASH):
                self.direction = reflect(self.direction, here)
        self.check_end()

    def check_end(self):
        if self.collected == self.flowers_total:
            self.state = "won"
        elif self.lives <= 0:
            self.state = "lost"
            self.lose_reason = "The bee was hurt by thorns."
        elif self.energy <= 0:
            self.state = "lost"
            self.lose_reason = "The bee ran out of energy."

    def score(self):
        bonus = self.energy * 2 + self.mirrors_left * 20 if self.state == "won" else 0
        return self.collected * 100 + bonus


# =========================================================================
# Window
# =========================================================================
BG = "#1f2a24"
GRASS_A, GRASS_B = "#cfe3b8", "#c3dbab"
PANEL = "#26342c"
TEXT = "#f2efe4"
MUTED = "#a9b8a6"
ACCENT = "#f2c14e"
FONT = "Segoe UI"

INSTRUCTIONS = (
    "GOAL: the bee flies by itself.\n"
    "Lead it to ALL flowers before\n"
    "its energy runs out.\n\n"
    "Left click  - place a mirror /\n"
    "Left click a mirror - turn it\n"
    "Right click - take mirror back\n"
    "Space - pause    R - restart\n"
    "M - back to menu\n\n"
    "Rocks bounce the bee back.\n"
    "Thorns cost one life."
)


class App:
    def __init__(self, root):
        self.root = root
        root.title("Mirror Garden")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIN_W, height=WIN_H, bg=BG,
                                highlightthickness=0)
        self.canvas.pack()
        self.game = None
        self.screen = "menu"
        self.paused = False
        self.anim = 1.0           # 0..1 progress between prev and bee cell
        self.effects = []         # [kind, x, y, frames_left]
        self.message = ""
        self.message_frames = 0
        self.timer_ms = 0
        self.canvas.bind("<Button-1>", self.on_left)
        self.canvas.bind("<Button-2>", self.on_right)   # macOS right click
        self.canvas.bind("<Button-3>", self.on_right)
        root.bind("<Key>", self.on_key)
        self.buttons = []
        self.loop()

    # ----- input -----------------------------------------------------------
    def start(self, level):
        self.game = Game(level)
        self.screen = "game"
        self.paused = False
        self.anim = 1.0
        self.effects = []
        self.timer_ms = 0
        self.flash("Level: " + level.upper() + ". Place mirrors!")

    def on_key(self, event):
        key = event.keysym.lower()
        if self.screen == "menu":
            if key in ("1", "e"):
                self.start("easy")
            elif key in ("2", "h"):
                self.start("hard")
            return
        if key == "r":
            self.start(self.game.level)
        elif key == "m":
            self.screen = "menu"
        elif key == "space" and self.screen == "game":
            self.paused = not self.paused

    def hit_button(self, x, y):
        for (x1, y1, x2, y2, action) in self.buttons:
            if x1 <= x <= x2 and y1 <= y <= y2:
                action()
                return True
        return False

    def on_left(self, event):
        if self.hit_button(event.x, event.y):
            return
        if self.screen != "game" or self.paused:
            return
        cx, cy = event.x // CELL, event.y // CELL
        if event.x >= BOARD_W:
            return
        result = self.game.click(cx, cy)
        texts = {
            "placed": "Mirror placed.",
            "turned": "Mirror turned.",
            "blocked": "Can't place a mirror here.",
            "no_mirrors": "No mirrors left - right click to take one back.",
        }
        if result in texts:
            self.flash(texts[result])

    def on_right(self, event):
        if self.screen != "game" or self.paused or event.x >= BOARD_W:
            return
        if self.game.remove(event.x // CELL, event.y // CELL) == "removed":
            self.flash("Mirror returned.")

    def flash(self, text):
        self.message = text
        self.message_frames = 70

    # ----- main loop -------------------------------------------------------
    def loop(self):
        frame = 30
        if self.screen == "game" and not self.paused and self.game.state == "playing":
            self.timer_ms += frame
            self.anim = min(1.0, self.timer_ms / self.game.step_ms)
            if self.timer_ms >= self.game.step_ms:
                self.timer_ms = 0
                self.anim = 0.0
                self.game.step()
        if self.screen == "game" and self.game.state != "playing":
            self.screen = "result"
        if self.game:
            for kind, x, y in self.game.events:
                self.effects.append([kind, x, y, 14])
                if kind == "flower":
                    self.flash("Flower collected!  +100")
                elif kind == "thorn":
                    self.flash("Ouch! Thorns - life lost.")
            self.game.events.clear()
        self.effects = [e for e in self.effects if e[3] > 0]
        for e in self.effects:
            e[3] -= 1
        if self.message_frames:
            self.message_frames -= 1
        self.draw()
        self.root.after(frame, self.loop)

    # ----- drawing ---------------------------------------------------------
    def draw(self):
        c = self.canvas
        c.delete("all")
        self.buttons = []
        if self.screen == "menu":
            self.draw_menu()
            return
        self.draw_board()
        self.draw_panel()
        if self.screen == "result":
            self.draw_result()
        elif self.paused:
            self.overlay("PAUSED", "Press Space to continue")

    def button(self, x, y, w, h, label, action, fill=ACCENT):
        c = self.canvas
        c.create_rectangle(x, y, x + w, y + h, fill=fill, outline="")
        c.create_text(x + w / 2, y + h / 2, text=label, fill=BG,
                      font=(FONT, 14, "bold"))
        self.buttons.append((x, y, x + w, y + h, action))

    def draw_menu(self):
        c = self.canvas
        c.create_text(WIN_W / 2, 60, text="MIRROR GARDEN", fill=ACCENT,
                      font=(FONT, 40, "bold"))
        c.create_text(WIN_W / 2, 118, fill=TEXT, font=(FONT, 14), justify="center",
                      text="The bee flies on its own. You cannot steer it -\n"
                           "only place mirrors that change its path.")
        c.create_text(WIN_W / 2, 160, text=INSTRUCTIONS, fill=MUTED, anchor="n",
                      font=(FONT, 11), justify="center")
        self.button(WIN_W / 2 - 230, 390, 210, 54, "1  EASY", lambda: self.start("easy"))
        self.button(WIN_W / 2 + 20, 390, 210, 54, "2  HARD", lambda: self.start("hard"),
                    fill="#e07a5f")
        c.create_text(WIN_W / 2 - 125, 462, fill=MUTED, font=(FONT, 10),
                      text="slow bee, 8 mirrors, 3 lives")
        c.create_text(WIN_W / 2 + 125, 462, fill=MUTED, font=(FONT, 10),
                      text="fast bee, 5 mirrors, 1 life, more thorns")

    def draw_board(self):
        c, g = self.canvas, self.game
        for y in range(ROWS):
            for x in range(COLS):
                x1, y1 = x * CELL, y * CELL
                c.create_rectangle(x1, y1, x1 + CELL, y1 + CELL,
                                   fill=GRASS_A if (x + y) % 2 else GRASS_B, outline="")
                self.draw_cell(g.cell(x, y), x1, y1)
        for kind, x, y, left in self.effects:
            cx, cy = x * CELL + CELL / 2, y * CELL + CELL / 2
            r = CELL / 2 + (14 - left) * 2
            color = {"flower": "#ffffff", "thorn": "#d62828", "deny": "#d62828",
                     "place": "#2a9d8f", "turn": "#2a9d8f", "remove": "#6c757d",
                     "bounce": "#8d99ae"}[kind]
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, width=3)
        self.draw_bee()

    def draw_cell(self, ch, x1, y1):
        c = self.canvas
        cx, cy, m = x1 + CELL / 2, y1 + CELL / 2, 8
        if ch == ROCK:
            c.create_polygon(x1 + m, y1 + CELL - m, x1 + 14, y1 + 16, cx, y1 + m,
                             x1 + CELL - 12, y1 + 18, x1 + CELL - m, y1 + CELL - m,
                             fill="#7d8491", outline="#4a4e57", width=2)
        elif ch == THORN:
            for i in range(3):
                bx = x1 + 8 + i * 14
                c.create_polygon(bx, y1 + CELL - 10, bx + 7, y1 + 12, bx + 14,
                                 y1 + CELL - 10, fill="#9d0208", outline="#370617")
        elif ch == FLOWER:
            for ox, oy in ((0, -11), (11, 0), (0, 11), (-11, 0)):
                c.create_oval(cx + ox - 9, cy + oy - 9, cx + ox + 9, cy + oy + 9,
                              fill="#ef476f", outline="")
            c.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, fill=ACCENT, outline="")
        elif ch in (SLASH, BACKSLASH):
            if ch == SLASH:
                c.create_line(x1 + 6, y1 + CELL - 6, x1 + CELL - 6, y1 + 6,
                              fill="#264653", width=7, capstyle="round")
            else:
                c.create_line(x1 + 6, y1 + 6, x1 + CELL - 6, y1 + CELL - 6,
                              fill="#264653", width=7, capstyle="round")

    def draw_bee(self):
        c, g = self.canvas, self.game
        t = self.anim
        px = (g.prev[0] + (g.bee[0] - g.prev[0]) * t) * CELL + CELL / 2
        py = (g.prev[1] + (g.bee[1] - g.prev[1]) * t) * CELL + CELL / 2
        dx, dy = g.direction
        # wings
        c.create_oval(px - 14, py - 22, px + 2, py - 6, fill="#e9f5f9", outline="#90a4ae")
        c.create_oval(px - 2, py - 22, px + 14, py - 6, fill="#e9f5f9", outline="#90a4ae")
        # body with stripes
        c.create_oval(px - 16, py - 11, px + 16, py + 11, fill=ACCENT, outline="#3d2c00",
                      width=2)
        c.create_line(px - 5, py - 10, px - 5, py + 10, fill="#3d2c00", width=4)
        c.create_line(px + 5, py - 10, px + 5, py + 10, fill="#3d2c00", width=4)
        # arrow shows where the bee is flying
        c.create_line(px, py, px + dx * 26, py + dy * 26, fill="#3d2c00", width=2,
                      arrow="last")

    def draw_panel(self):
        c, g = self.canvas, self.game
        x0 = BOARD_W
        c.create_rectangle(x0, 0, WIN_W, WIN_H, fill=PANEL, outline="")
        c.create_text(x0 + 20, 22, anchor="nw", text="MIRROR GARDEN", fill=ACCENT,
                      font=(FONT, 16, "bold"))
        c.create_text(x0 + 20, 50, anchor="nw", fill=MUTED, font=(FONT, 11),
                      text="Level: " + g.level.upper())
        stats = [
            ("Flowers", "%d / %d" % (g.collected, g.flowers_total)),
            ("Mirrors left", str(g.mirrors_left)),
            ("Lives", str(g.lives)),
            ("Score", str(g.score())),
        ]
        for i, (name, value) in enumerate(stats):
            y = 80 + i * 26
            c.create_text(x0 + 20, y, anchor="nw", text=name, fill=TEXT, font=(FONT, 12))
            c.create_text(WIN_W - 20, y, anchor="ne", text=value, fill=ACCENT,
                          font=(FONT, 12, "bold"))
        # energy bar
        full = DIFFICULTY[g.level]["energy"]
        ratio = max(0, g.energy) / full
        y = 190
        c.create_text(x0 + 20, y, anchor="nw", text="Energy  %d" % g.energy, fill=TEXT,
                      font=(FONT, 12))
        c.create_rectangle(x0 + 20, y + 24, WIN_W - 20, y + 38, outline=MUTED)
        color = "#52b788" if ratio > 0.4 else ("#f4a261" if ratio > 0.15 else "#d62828")
        c.create_rectangle(x0 + 21, y + 25, x0 + 21 + (PANEL_W - 42) * ratio, y + 37,
                           fill=color, outline="")
        c.create_text(x0 + 20, 245, anchor="nw", text=INSTRUCTIONS, fill=MUTED,
                      font=(FONT, 10))
        if self.message_frames:
            c.create_rectangle(x0 + 12, WIN_H - 58, WIN_W - 12, WIN_H - 12,
                               fill="#3a4d41", outline=ACCENT)
            c.create_text(x0 + PANEL_W / 2, WIN_H - 35, text=self.message, fill="#ffffff",
                          font=(FONT, 11, "bold"), width=PANEL_W - 40, justify="center")

    def overlay(self, title, sub):
        c = self.canvas
        c.create_rectangle(0, 0, BOARD_W, BOARD_H, fill="#000000", stipple="gray50",
                           outline="")
        c.create_text(BOARD_W / 2, BOARD_H / 2 - 20, text=title, fill="#ffffff",
                      font=(FONT, 34, "bold"))
        c.create_text(BOARD_W / 2, BOARD_H / 2 + 25, text=sub, fill="#ffffff",
                      font=(FONT, 13))

    def draw_result(self):
        g = self.game
        c = self.canvas
        won = g.state == "won"
        c.create_rectangle(BOARD_W / 2 - 260, 90, BOARD_W / 2 + 260, 420,
                           fill=PANEL, outline=ACCENT if won else "#e07a5f", width=3)
        c.create_text(BOARD_W / 2, 135, fill=ACCENT if won else "#e07a5f",
                      font=(FONT, 30, "bold"),
                      text="YOU WIN!" if won else "GAME OVER")
        lines = ("All flowers collected." if won else g.lose_reason,
                 "Flowers: %d / %d" % (g.collected, g.flowers_total),
                 "Steps flown: %d" % g.steps,
                 "Energy left: %d" % max(0, g.energy),
                 "FINAL SCORE: %d" % g.score())
        for i, line in enumerate(lines):
            c.create_text(BOARD_W / 2, 185 + i * 30, text=line, fill=TEXT,
                          font=(FONT, 14, "bold" if i == 4 else "normal"))
        self.button(BOARD_W / 2 - 220, 345, 200, 50, "R  RESTART",
                    lambda: self.start(g.level))
        self.button(BOARD_W / 2 + 20, 345, 200, 50, "M  MENU", self.to_menu, fill="#8ecae6")

    def to_menu(self):
        self.screen = "menu"


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
