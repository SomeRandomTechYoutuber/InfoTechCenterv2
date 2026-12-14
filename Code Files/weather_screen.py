"""Weather screen: shows the current conditions (sunny, cloudy, snowing, etc.)
with an animated picture, the temperature, and a driving tip.

This is a standalone program. It does not depend on welcome_screen.py or
fuel_monitor.py. Uses only the Python standard library (tkinter).
Run with:  python weather_screen.py
"""

import math
import random
import tkinter as tk
from dataclasses import dataclass

from tk_helpers import run_window

# =====================================================================
# Settings you can customize
# =====================================================================
USE_FAHRENHEIT = True      # False shows Celsius instead

BG = "#0f141e"             # dark navy, matches the other screens
TEXT = "#ffffff"
MUTED = "#aab4c3"
AMBER = "#ffbe3c"
GREEN = "#3cc878"

WIDTH, HEIGHT = 640, 580
SKY_H = 340                # height of the picture area at the top
UPDATE_MS = 40             # animation speed (lower = faster)

# Each condition: how it looks and what a typical reading is like.
# "warn" conditions show their driving tip in amber with a warning symbol.
CONDITIONS = {
    "sunny": {
        "label": "Sunny", "sky": "#4aa3e8", "warn": False,
        "tip": "Clear skies. Sunglasses recommended.",
        "temp": (68, 88), "wind": (2, 10), "humidity": (25, 50)},
    "partly cloudy": {
        "label": "Partly Cloudy", "sky": "#6fb3e6", "warn": False,
        "tip": "Mostly pleasant conditions for driving.",
        "temp": (60, 78), "wind": (4, 14), "humidity": (35, 60)},
    "cloudy": {
        "label": "Cloudy", "sky": "#7e8b9b", "warn": False,
        "tip": "Overcast skies. Good driving conditions.",
        "temp": (50, 68), "wind": (5, 15), "humidity": (50, 75)},
    "rain": {
        "label": "Rainy", "sky": "#4a5a70", "warn": True,
        "tip": "Wet roads. Slow down and leave extra braking distance.",
        "temp": (45, 62), "wind": (6, 18), "humidity": (75, 95)},
    "snow": {
        "label": "Snowing", "sky": "#a9b8cc", "warn": True,
        "tip": "Snow on the road. Drive slowly and keep extra distance.",
        "temp": (15, 32), "wind": (4, 16), "humidity": (70, 90)},
    "thunderstorm": {
        "label": "Thunderstorm", "sky": "#3a3f56", "warn": True,
        "tip": "Storm ahead. Reduce speed and pull over if visibility is poor.",
        "temp": (62, 80), "wind": (12, 30), "humidity": (75, 95)},
    "fog": {
        "label": "Foggy", "sky": "#9aa3ad", "warn": True,
        "tip": "Low visibility. Use low-beam headlights and slow down.",
        "temp": (38, 54), "wind": (0, 6), "humidity": (85, 100)},
}
CONDITION_ORDER = list(CONDITIONS)

LIGHTNING_SKY = "#5a6080"  # sky color during a lightning flash (kept subtle)


# =====================================================================
# Part 1: Weather data
# =====================================================================

@dataclass
class Weather:
    condition: str       # one of the keys in CONDITIONS
    temp_f: float        # temperature in Fahrenheit
    wind_mph: float
    humidity: int        # percent


def feels_like_f(temp_f, wind_mph, humidity):
    """Estimate apparent temperature with wind chill or heat index."""
    if temp_f <= 50 and wind_mph > 3:
        v = wind_mph
        return (35.74 + 0.6215 * temp_f - 35.75 * (v ** 0.16)
                + 0.4275 * temp_f * (v ** 0.16))
    if temp_f >= 80:
        t, r = temp_f, humidity
        return (-42.379 + 2.04901523 * t + 10.14333127 * r
                - 0.22475541 * t * r - 0.00683783 * t * t
                - 0.05481717 * r * r + 0.00122874 * t * t * r
                + 0.00085282 * t * r * r - 0.00000199 * t * t * r * r)
    return temp_f


class WeatherService:
    """Provides the current weather."""

    def __init__(self, simulated=True):
        self.simulated = simulated
        self._index = random.randrange(len(CONDITION_ORDER))
        self._weather = self._make_weather(CONDITION_ORDER[self._index])

    def _make_weather(self, condition):
        c = CONDITIONS[condition]
        return Weather(condition,
                       random.uniform(*c["temp"]),
                       random.uniform(*c["wind"]),
                       random.randint(*c["humidity"]))

    def get_weather(self):
        """Return the current Weather.

        To use real weather, replace the body of this method with a lookup
        from a weather service for the car's location, and return a Weather
        object using one of the condition names in CONDITIONS.
        """
        if self.simulated:
            return self._weather
        raise NotImplementedError("Add your real weather lookup here.")

    def simulate_next(self):
        """(Simulation only) Jump to the next kind of weather."""
        if not self.simulated:
            raise RuntimeError("simulate_next only works in simulation mode.")
        self._index = (self._index + 1) % len(CONDITION_ORDER)
        self._weather = self._make_weather(CONDITION_ORDER[self._index])


# =====================================================================
# Part 2: Weather screen
# =====================================================================

class WeatherScreen:
    def __init__(self, root, service):
        self.root = root
        self.service = service
        self.frame = 0
        self.particles = []     # falling rain / snow / drifting fog
        self.rays = []          # the sun's rays
        self.bolt = None        # lightning bolt (thunderstorms only)
        self.flash = 0          # frames left in the current lightning flash
        self.cooldown = 0       # frames to wait before the next flash
        self.sky_color = BG

        root.title("Weather")
        root.configure(bg=BG)
        root.resizable(False, False)
        root.bind("<Escape>", lambda e: root.destroy())

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG,
                                highlightthickness=0)
        self.canvas.pack()

        self.sky = self.canvas.create_rectangle(0, 0, WIDTH, SKY_H, fill=BG, outline="")
        cx = WIDTH / 2
        self.label_text = self.canvas.create_text(
            cx, SKY_H + 40, text="", fill=TEXT, font=("Helvetica", 36, "bold"))
        self.temp_text = self.canvas.create_text(
            cx, SKY_H + 92, text="", fill=TEXT, font=("Helvetica", 30))
        self.detail_text = self.canvas.create_text(
            cx, SKY_H + 135, text="", fill=MUTED, font=("Helvetica", 16))
        self.tip_text = self.canvas.create_text(
            cx, SKY_H + 180, text="", fill=GREEN, width=WIDTH - 80,
            justify="center", font=("Helvetica", 16, "bold"))

        self.show_weather(service.get_weather())
        self.tick()

    # ---------- Setting up a new weather picture ----------
    def show_weather(self, weather):
        cfg = CONDITIONS[weather.condition]
        self.sky_color = cfg["sky"]
        self.canvas.itemconfig(self.sky, fill=self.sky_color)

        temp = weather.temp_f if USE_FAHRENHEIT else (weather.temp_f - 32) * 5 / 9
        unit = "F" if USE_FAHRENHEIT else "C"
        degree = chr(176)  # Build the degree symbol directly; avoids escape issues.
        self.canvas.itemconfig(self.label_text, text=cfg["label"])
        feels_f = feels_like_f(weather.temp_f, weather.wind_mph, weather.humidity)
        feels = feels_f if USE_FAHRENHEIT else (feels_f - 32) * 5 / 9
        self.canvas.itemconfig(self.temp_text, text=f"{temp:.0f}{degree}{unit}")
        self.canvas.itemconfig(
            self.detail_text,
            text=f"Feels like {feels:.0f}{degree}{unit} | "
                 f"Wind {weather.wind_mph:.0f} mph | Humidity {weather.humidity}%")
        if cfg["warn"]:
            self.canvas.itemconfig(self.tip_text, text="\u26A0 " + cfg["tip"], fill=AMBER)
        else:
            self.canvas.itemconfig(self.tip_text, text=cfg["tip"], fill=GREEN)

        # Clear the old picture, then draw the new one
        self.canvas.delete("icon")
        self.canvas.delete("particles")
        self.particles, self.rays = [], []
        self.bolt, self.flash, self.cooldown = None, 0, 0
        cx, cy = WIDTH / 2, 160

        kind = weather.condition
        if kind == "sunny":
            self.draw_sun(cx, cy, 55)
        elif kind == "partly cloudy":
            self.draw_sun(cx - 45, cy - 30, 42)
            self.draw_cloud(cx + 25, cy + 30, 1.2, "#ffffff")
        elif kind == "cloudy":
            self.draw_cloud(cx - 50, cy - 10, 1.0, "#cfd6de")
            self.draw_cloud(cx + 30, cy + 25, 1.3, "#e8edf2")
        elif kind == "rain":
            self.make_rain(70)
            self.draw_cloud(cx, cy - 20, 1.6, "#8a97a8")
        elif kind == "snow":
            self.make_snow(60)
            self.draw_cloud(cx, cy - 20, 1.6, "#e8edf2")
        elif kind == "thunderstorm":
            self.make_rain(45)
            self.draw_cloud(cx, cy - 40, 1.6, "#5b6070")
            self.draw_bolt(cx, cy + 20)
        elif kind == "fog":
            self.draw_cloud(cx, cy - 10, 1.5, "#d9dde2")
            self.make_fog()

        self.canvas.tag_raise("icon")   # keep clouds in front of rain and snow

    # ---------- Drawing pieces ----------
    def draw_cloud(self, cx, cy, s, color):
        """A cloud made of overlapping ovals. s = size multiplier."""
        for x1, y1, x2, y2 in [(-70, -5, -10, 35), (-40, -35, 30, 30),
                               (0, -15, 65, 35), (-70, 5, 65, 37)]:
            self.canvas.create_oval(cx + x1 * s, cy + y1 * s, cx + x2 * s, cy + y2 * s,
                                    fill=color, outline="", tags="icon")

    def draw_sun(self, cx, cy, radius):
        self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                                fill="#ffd23c", outline="#ffb300", width=3, tags="icon")
        self.sun_center = (cx, cy)
        self.sun_radii = (radius + 14, radius + 36)
        self.rays = [self.canvas.create_line(0, 0, 0, 0, fill="#ffd23c", width=5,
                                             capstyle="round", tags="icon")
                     for _ in range(12)]
        self.update_rays()

    def draw_bolt(self, cx, cy):
        points = [(12, 0), (-16, 48), (-1, 48), (-14, 98), (24, 38), (8, 38), (26, 0)]
        flat = [v for x, y in points for v in (cx + x, cy + y)]
        self.bolt = self.canvas.create_polygon(flat, fill="#ffe94a", outline="#fff6a0",
                                               state="hidden", tags="icon")

    def make_rain(self, count):
        for _ in range(count):
            x, y = random.uniform(0, WIDTH), random.uniform(0, SKY_H)
            item = self.canvas.create_line(x, y, x - 3, y + 14, fill="#9fc4ff",
                                           width=2, tags="particles")
            self.particles.append({"kind": "rain", "id": item, "x": x, "y": y,
                                   "speed": random.uniform(12, 20)})

    def make_snow(self, count):
        for _ in range(count):
            x, y = random.uniform(0, WIDTH), random.uniform(0, SKY_H)
            r = random.uniform(2, 4.5)
            item = self.canvas.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff",
                                           outline="", tags="particles")
            self.particles.append({"kind": "snow", "id": item, "x": x, "y": y, "r": r,
                                   "speed": random.uniform(1.5, 3.5),
                                   "phase": random.uniform(0, 6.28)})

    def make_fog(self):
        for i in range(6):
            x, y = random.uniform(-380, WIDTH), 60 + i * 45
            item = self.canvas.create_line(x, y, x + 380, y, fill="#d5d9de", width=16,
                                           capstyle="round", tags="particles")
            self.particles.append({"kind": "fog", "id": item, "x": x, "y": y,
                                   "speed": random.uniform(0.4, 1.0) * random.choice([-1, 1])})

    # ---------- Animation ----------
    def update_rays(self):
        cx, cy = self.sun_center
        r1, r2 = self.sun_radii
        spin = self.frame * 0.015
        for i, ray in enumerate(self.rays):
            a = spin + i * 2 * math.pi / len(self.rays)
            self.canvas.coords(ray, cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                               cx + r2 * math.cos(a), cy + r2 * math.sin(a))

    def update_particles(self):
        for p in self.particles:
            if p["kind"] == "rain":
                p["y"] += p["speed"]
                p["x"] -= 2
                if p["y"] > SKY_H - 14:
                    p["y"], p["x"] = random.uniform(-40, 0), random.uniform(0, WIDTH + 20)
                self.canvas.coords(p["id"], p["x"], p["y"], p["x"] - 3, p["y"] + 14)
            elif p["kind"] == "snow":
                p["y"] += p["speed"]
                p["phase"] += 0.05
                if p["y"] > SKY_H - 5:
                    p["y"] = random.uniform(-20, 0)
                x, r = p["x"] + math.sin(p["phase"]) * 14, p["r"]
                self.canvas.coords(p["id"], x - r, p["y"] - r, x + r, p["y"] + r)
            elif p["kind"] == "fog":
                p["x"] += p["speed"]
                if p["x"] > WIDTH:
                    p["x"] = -380
                elif p["x"] < -380:
                    p["x"] = WIDTH
                self.canvas.coords(p["id"], p["x"], p["y"], p["x"] + 380, p["y"])

    def update_lightning(self):
        """Occasional, brief flashes. The cooldown keeps them well spaced out."""
        if self.bolt is None:
            return
        if self.flash > 0:
            self.flash -= 1
            if self.flash == 0:
                self.canvas.itemconfig(self.bolt, state="hidden")
                self.canvas.itemconfig(self.sky, fill=self.sky_color)
                self.cooldown = 40
        elif self.cooldown > 0:
            self.cooldown -= 1
        elif random.random() < 0.03:
            self.flash = 4
            self.canvas.itemconfig(self.bolt, state="normal")
            self.canvas.itemconfig(self.sky, fill=LIGHTNING_SKY)

    def tick(self):
        self.frame += 1
        if self.rays:
            self.update_rays()
        self.update_particles()
        self.update_lightning()
        self.root.after(UPDATE_MS, self.tick)


def run_weather():
    """Open the weather screen. Returns when the window is closed."""
    run_window(lambda root: WeatherScreen(root, WeatherService()))


def main():
    run_weather()


if __name__ == "__main__":
    main()
