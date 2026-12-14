"""Home screen: a grid of big touch-friendly tiles that open the other screens.

The home screen doesn't know anything about weather or fuel. It just shows
whatever list of App entries it is given (see car_dashboard.py), so adding a
new feature later means adding one line to that list.

Uses only the Python standard library (tkinter).
Try it on its own with:  python home_screen.py
"""

import math
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Optional

from tk_helpers import run_window

# =====================================================================
# Settings you can customize
# =====================================================================
FULLSCREEN = True       # True = fill the whole display, like a car's screen

BG = "#0f141e"          # dark navy, matches the other screens
TILE = "#1c2535"        # tile color
TILE_HOVER = "#26344a"  # tile color under the mouse / finger
TILE_OFF = "#151b27"    # tile color for "coming soon" tiles
DIVIDER = "#2a3446"
TEXT = "#ffffff"
MUTED = "#aab4c3"
DIM = "#5d6878"
ACCENT = "#00c8ff"      # cyan

COLUMNS = 3             # tiles per row
GAP = 30                # space between tiles
MARGIN = 40             # space around the edges
HEADER_H = 120          # height of the clock area at the top
TILE_W, TILE_H = 260, 190             # tile size when NOT fullscreen
MAX_TILE_W, MAX_TILE_H = 420, 300     # biggest tile size when fullscreen
MIN_WIDTH, MIN_HEIGHT = 1024, 600     # smallest window when NOT fullscreen


@dataclass
class App:
    """One tile on the home screen."""
    name: str                                  # shown under the icon
    icon: str                                  # any text symbol, e.g. "\u2600"
    launch: Optional[Callable[[], None]] = None  # function to run; None = coming soon
    subtitle: str = ""                         # small text under the name


class HomeScreen:
    def __init__(self, root, apps, title):
        self.root = root
        self.apps = apps
        self.choice = None      # the App the user picked (None = exit)
        self.tiles = []         # canvas id of each tile's background

        cols = max(1, min(COLUMNS, len(apps)))
        rows = max(1, math.ceil(len(apps) / COLUMNS))

        # Window size, and the biggest tiles we're willing to draw
        root.title(f"{title} Home")
        if FULLSCREEN:
            root.attributes("-fullscreen", True)
            self.width, self.height = root.winfo_screenwidth(), root.winfo_screenheight()
            max_w, max_h = MAX_TILE_W, MAX_TILE_H
        else:
            max_w, max_h = TILE_W, TILE_H
            self.width = max(MIN_WIDTH, cols * max_w + (cols - 1) * GAP + 2 * MARGIN)
            self.height = max(MIN_HEIGHT, HEADER_H + rows * (max_h + GAP) + MARGIN)
            root.geometry(f"{self.width}x{self.height}")
            root.resizable(False, False)

        # Make the tiles as big as fits, then center the grid under the header
        area_w = self.width - 2 * MARGIN
        area_h = self.height - HEADER_H - MARGIN
        self.tile_w = max(120, min(max_w, (area_w - (cols - 1) * GAP) // cols))
        self.tile_h = max(80, min(max_h, (area_h - (rows - 1) * GAP) // rows))
        grid_w = cols * self.tile_w + (cols - 1) * GAP
        grid_h = rows * self.tile_h + (rows - 1) * GAP
        self.x0 = (self.width - grid_w) // 2
        self.y0 = HEADER_H + (area_h - grid_h) // 2
        self.scale = self.tile_h / TILE_H      # makes text grow with the tiles

        root.configure(bg=BG)
        root.bind("<Escape>", lambda e: root.destroy())   # exits the dashboard

        self.canvas = tk.Canvas(root, width=self.width, height=self.height,
                                bg=BG, highlightthickness=0)
        self.canvas.pack()

        # Header: clock on the left, car name on the right
        self.time_text = self.canvas.create_text(
            MARGIN, 45, text="", fill=TEXT, anchor="w", font=("Helvetica", 40, "bold"))
        self.date_text = self.canvas.create_text(
            MARGIN, 92, text="", fill=MUTED, anchor="w", font=("Helvetica", 16))
        self.canvas.create_text(
            self.width - MARGIN, 45, text=title.upper(), fill=ACCENT, anchor="e",
            font=("Helvetica", 22, "bold"))
        self.canvas.create_text(
            self.width - MARGIN, 92, text="Esc to exit", fill=DIM, anchor="e",
            font=("Helvetica", 12))

        for i, app in enumerate(apps):
            self.draw_tile(i, app)

        self.update_clock()

    # ---------- Layout ----------
    def tile_origin(self, i):
        """Top-left corner of tile number i."""
        col, row = i % COLUMNS, i // COLUMNS
        return (self.x0 + col * (self.tile_w + GAP),
                self.y0 + row * (self.tile_h + GAP))

    def draw_tile(self, i, app):
        x, y = self.tile_origin(i)
        w, h = self.tile_w, self.tile_h
        tag = f"tile{i}"
        enabled = app.launch is not None

        rect = self.canvas.create_rectangle(
            x, y, x + w, y + h, width=2, tags=tag,
            fill=TILE if enabled else TILE_OFF,
            outline=DIVIDER if enabled else TILE_OFF)
        cx = x + w / 2
        self.canvas.create_text(
            cx, y + 0.33 * h, text=app.icon, tags=tag,
            fill=ACCENT if enabled else DIM,
            font=("Helvetica", max(20, int(52 * self.scale))))
        self.canvas.create_text(
            cx, y + 0.67 * h, text=app.name, tags=tag,
            fill=TEXT if enabled else DIM,
            font=("Helvetica", max(12, int(22 * self.scale)), "bold"))
        self.canvas.create_text(
            cx, y + 0.825 * h, tags=tag, font=("Helvetica", max(9, int(13 * self.scale))),
            text=app.subtitle if enabled else "Coming soon",
            fill=MUTED if enabled else DIM)
        self.tiles.append(rect)

        if enabled:   # "coming soon" tiles don't react
            self.canvas.tag_bind(tag, "<Button-1>", lambda e, i=i: self.select(i))
            self.canvas.tag_bind(tag, "<Enter>", lambda e, i=i: self.hover(i, True))
            self.canvas.tag_bind(tag, "<Leave>", lambda e, i=i: self.hover(i, False))

    # ---------- Interaction ----------
    def hover(self, i, on):
        self.canvas.itemconfig(self.tiles[i],
                               fill=TILE_HOVER if on else TILE,
                               outline=ACCENT if on else DIVIDER)
        self.canvas.config(cursor="hand2" if on else "")

    def select(self, i):
        """A tile was tapped: remember it and close the home screen."""
        if self.apps[i].launch is None:
            return
        self.choice = self.apps[i]
        self.root.destroy()

    def update_clock(self):
        now = datetime.now()
        self.canvas.itemconfig(self.time_text, text=now.strftime("%I:%M %p").lstrip("0"))
        self.canvas.itemconfig(self.date_text, text=now.strftime("%A, %B %d"))
        self.root.after(1000, self.update_clock)


def run_home(apps, title="Home"):
    """Show the home screen. Returns the App that was tapped, or None if the
    person pressed Escape or closed the window."""
    screen = run_window(lambda root: HomeScreen(root, apps, title))
    return screen.choice


def main():
    """Demo: tapping a tile just prints its name."""
    demo = [App("Demo", "\u2605", lambda: print("Demo opened"), "Tap me"),
            App("Later", "\u2699")]
    app = run_home(demo, "Demo")
    if app:
        app.launch()


if __name__ == "__main__":
    main()
