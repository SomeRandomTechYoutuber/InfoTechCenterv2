"""Fuel monitor: fuel sensor, GPS gas station finder, and a visual gauge.

Part 1 is the FuelSensor (reads the tank level).
Part 2 is the GPS and gas station finder (suggests where to pull over,
with prices).
Part 3 is the FuelGauge (a dial with a moving needle and a list of nearby
stations that displays what the first two parts report).
This is separate from welcome_screen.py.

Uses only the Python standard library (tkinter), so nothing to install.
Run with:  python fuel_monitor.py
"""

import math
import random
import tkinter as tk
from collections import deque
from dataclasses import dataclass, replace

from tk_helpers import run_window

# =====================================================================
# Settings you can customize
# =====================================================================

# --- Sensor ---
TANK_CAPACITY_GALLONS = 13.0   # size of the fuel tank
MILES_PER_GALLON = 28.0        # used to estimate remaining range
LOW_FUEL_PERCENT = 15.0        # at or below this, status is "LOW"
CRITICAL_FUEL_PERCENT = 5.0    # at or below this, status is "CRITICAL"
SMOOTHING_READINGS = 5         # average this many readings (fuel sloshes!)

# --- GPS and gas stations ---
START_LAT, START_LON = 40.0, -100.0   # starting position (sample coordinates)
STATIONS_TO_SHOW = 3                  # how many nearby stations to list
RANGE_SAFETY_MARGIN = 0.8             # only suggest stations within 80% of the
                                      # estimated range, since the estimate is rough

# --- Gauge ---
BG = "#0f141e"        # dark navy, matches the welcome screen
TEXT = "#ffffff"
MUTED = "#aab4c3"
DIVIDER = "#2a3446"
RED = "#e63c3c"
AMBER = "#ffbe3c"
GREEN = "#3cc878"

WIDTH, HEIGHT = 600, 680
CX, CY = 300, 300     # center of the dial
RADIUS = 210          # radius of the colored arc
ARC_WIDTH = 26        # thickness of the colored arc
NEEDLE_LENGTH = 180

SENSOR_READ_MS = 500  # how often to read the sensor and GPS
ANIMATION_MS = 30     # how often to move the needle (smooth motion)
DRIVE_STEP_MILES = 25  # miles used by the "Drive" demo button


# =====================================================================
# Part 1: Fuel sensor
# =====================================================================

@dataclass
class FuelStatus:
    percent: float       # 0-100
    gallons: float       # gallons left in the tank
    range_miles: float   # estimated miles until empty
    level: str           # "OK", "LOW", or "CRITICAL"


class FuelSensor:
    """Reads the fuel level and turns it into a simple status report."""

    def __init__(self, simulated=True, start_percent=None):
        self.simulated = simulated
        # Only used in simulation: the "real" amount of fuel in the pretend tank.
        self._true_percent = (start_percent if start_percent is not None
                              else random.uniform(20, 100))
        self._readings = deque(maxlen=SMOOTHING_READINGS)

    def _read_raw_percent(self):
        """Get one raw fuel level reading, as a percent (0-100).

        This is the ONLY method you need to replace to use real hardware,
        for example by reading the fuel level sender through an analog-to-digital
        converter, or from the car's CAN bus.
        """
        if self.simulated:
            noise = random.uniform(-1.0, 1.0)   # real sensors are never perfectly steady
            return max(0.0, min(100.0, self._true_percent + noise))
        raise NotImplementedError("Add your real sensor reading here.")

    def read_percent(self):
        """Return the smoothed fuel level so the number doesn't jump around."""
        self._readings.append(self._read_raw_percent())
        return sum(self._readings) / len(self._readings)

    def status(self):
        """Take a reading and return a full FuelStatus report."""
        percent = self.read_percent()
        gallons = percent / 100 * TANK_CAPACITY_GALLONS
        if percent <= CRITICAL_FUEL_PERCENT:
            level = "CRITICAL"
        elif percent <= LOW_FUEL_PERCENT:
            level = "LOW"
        else:
            level = "OK"
        return FuelStatus(percent, gallons, gallons * MILES_PER_GALLON, level)

    def simulate_drive(self, miles):
        """(Simulation only) Use up fuel as if the car drove this many miles."""
        if not self.simulated:
            raise RuntimeError("simulate_drive only works in simulation mode.")
        gallons_used = miles / MILES_PER_GALLON
        self._true_percent = max(0.0, self._true_percent
                                 - gallons_used / TANK_CAPACITY_GALLONS * 100)

    def simulate_refuel(self):
        """(Simulation only) Fill the tank back up to full."""
        if not self.simulated:
            raise RuntimeError("simulate_refuel only works in simulation mode.")
        self._true_percent = 100.0


# =====================================================================
# Part 2: GPS and gas station finder
# =====================================================================

MILES_PER_DEGREE_LAT = 69.0
EARTH_RADIUS_MILES = 3958.8


@dataclass
class GasStation:
    name: str
    lat: float
    lon: float
    distance_miles: float = 0.0   # filled in by find_nearby_stations
    price: float = 0.0            # price per gallon, in dollars


def _offset_to_latlon(north_miles, east_miles):
    """Turn 'X miles north, Y miles east of the start' into coordinates."""
    lat = START_LAT + north_miles / MILES_PER_DEGREE_LAT
    lon = START_LON + east_miles / (MILES_PER_DEGREE_LAT * math.cos(math.radians(START_LAT)))
    return lat, lon


# Made-up sample stations and prices along the simulated route (not real places).
SAMPLE_STATIONS = [
    GasStation(name, *_offset_to_latlon(north, east), price=price)
    for name, north, east, price in [
        ("Maple Ave Fuel", 6, 1.5, 3.69),
        ("Riverside Gas & Go", 20, -2.0, 3.49),
        ("Hilltop Fuel Stop", 42, 2.5, 3.59),
        ("Route 9 Gas", 68, -1.0, 3.39),
        ("Lakeview Fuel", 95, 3.0, 3.45),
        ("Pinecrest Gas", 128, -2.5, 3.65),
        ("Union St Fuel", 160, 1.0, 3.35),
        ("Valley Gas Mart", 188, -3.0, 3.79),
        ("Crossroads Fuel", 215, 2.0, 3.29),
        ("Ridge Road Gas", 250, 0.5, 3.55),
    ]
]


class GPS:
    """Reports the car's position."""

    def __init__(self, simulated=True):
        self.simulated = simulated
        self._lat, self._lon = START_LAT, START_LON   # simulation only

    def position(self):
        """Return (latitude, longitude).

        To use a real GPS module, replace the body of this method with a read
        from it (for example, parsing NMEA data from a serial GPS receiver).
        """
        if self.simulated:
            return self._lat, self._lon
        raise NotImplementedError("Add your real GPS reading here.")

    def simulate_drive(self, miles):
        """(Simulation only) Move the car north by this many miles."""
        if not self.simulated:
            raise RuntimeError("simulate_drive only works in simulation mode.")
        self._lat += miles / MILES_PER_DEGREE_LAT


def distance_miles(lat1, lon1, lat2, lon2):
    """Straight-line distance between two coordinates, in miles (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def find_nearby_stations(lat, lon, count=STATIONS_TO_SHOW):
    """Return the closest gas stations to this position, nearest first.

    This is the function to replace with a real maps or places lookup. It
    just needs to return a list of GasStation objects with distance_miles set.
    """
    stations = [replace(s, distance_miles=distance_miles(lat, lon, s.lat, s.lon))
                for s in SAMPLE_STATIONS]
    stations.sort(key=lambda s: s.distance_miles)
    return stations[:count]


def station_in_range(station, status):
    """True if the station is safely within the car's estimated range."""
    return station.distance_miles <= status.range_miles * RANGE_SAFETY_MARGIN


def plan_stop(stations, status):
    """Decide what the gauge should suggest.

    Returns (headline, headline_color, suggested_station_or_None).
    """
    if status.level == "OK":
        return "NEARBY GAS STATIONS", MUTED, None
    if stations and station_in_range(stations[0], status):
        color = RED if status.level == "CRITICAL" else AMBER
        return "\u26A0 PULL OVER AT THE NEAREST STATION", color, stations[0]
    return "\u26A0 NO STATION WITHIN RANGE", RED, None


def cheapest_in_range(stations, status):
    """Return the lowest-priced station that is within range, or None."""
    reachable = [s for s in stations if station_in_range(s, status)]
    return min(reachable, key=lambda s: s.price) if reachable else None


# =====================================================================
# Part 3: Visual fuel gauge
# =====================================================================

def percent_to_radians(percent):
    """Map 0-100% onto a half circle: 0% = far left (E), 100% = far right (F)."""
    return math.radians(180 - percent * 1.8)


class FuelGauge:
    def __init__(self, root, sensor, gps):
        self.root = root
        self.sensor = sensor
        self.gps = gps
        self.displayed = 0.0   # where the needle is drawn right now
        self.target = 0.0      # where the sensor says it should be

        root.title("Fuel Gauge")
        root.configure(bg=BG)
        root.resizable(False, False)
        root.bind("<Escape>", lambda e: root.destroy())

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG,
                                highlightthickness=0)
        self.canvas.pack()

        self.draw_dial()
        self.needle = self.canvas.create_line(CX, CY, CX, CY - NEEDLE_LENGTH,
                                              width=6, fill=TEXT, capstyle="round")
        self.canvas.create_oval(CX - 12, CY - 12, CX + 12, CY + 12,
                                fill=TEXT, outline=BG, width=3)

        self.percent_text = self.canvas.create_text(
            CX, CY + 75, text="--%", fill=TEXT, font=("Helvetica", 44, "bold"))
        self.detail_text = self.canvas.create_text(
            CX, CY + 120, text="", fill=MUTED, font=("Helvetica", 16))
        self.status_text = self.canvas.create_text(
            CX, CY + 155, text="", fill=GREEN, font=("Helvetica", 18, "bold"))

        self.gps_text = self.canvas.create_text(
            20, 22, text="", fill=MUTED, anchor="w", font=("Helvetica", 12))
        self.draw_station_panel()

        self.create_buttons()
        self.poll_sensor()
        self.animate()

    # ---------- Drawing ----------
    def draw_dial(self):
        self.canvas.create_text(CX, 22, text="FUEL", fill=MUTED,
                                font=("Helvetica", 16, "bold"))

        # Colored zones: red (critical), amber (low), green (ok)
        box = (CX - RADIUS, CY - RADIUS, CX + RADIUS, CY + RADIUS)
        zones = [(0, CRITICAL_FUEL_PERCENT, RED),
                 (CRITICAL_FUEL_PERCENT, LOW_FUEL_PERCENT, AMBER),
                 (LOW_FUEL_PERCENT, 100, GREEN)]
        for low, high, color in zones:
            self.canvas.create_arc(box, start=180 - high * 1.8,
                                   extent=(high - low) * 1.8,
                                   style="arc", outline=color, width=ARC_WIDTH)

        # Tick marks and labels
        outer = RADIUS + ARC_WIDTH / 2
        for percent, label in [(0, "E"), (25, "1/4"), (50, "1/2"), (75, "3/4"), (100, "F")]:
            a = percent_to_radians(percent)
            x1, y1 = CX + (outer + 4) * math.cos(a), CY - (outer + 4) * math.sin(a)
            x2, y2 = CX + (outer + 16) * math.cos(a), CY - (outer + 16) * math.sin(a)
            self.canvas.create_line(x1, y1, x2, y2, fill=MUTED, width=3)
            lx, ly = CX + (outer + 36) * math.cos(a), CY - (outer + 36) * math.sin(a)
            self.canvas.create_text(lx, ly, text=label, fill=TEXT,
                                    font=("Helvetica", 16, "bold"))

    def draw_station_panel(self):
        """Create the (initially empty) gas station list under the dial."""
        self.canvas.create_line(60, CY + 190, WIDTH - 60, CY + 190, fill=DIVIDER, width=2)
        self.stations_title = self.canvas.create_text(
            CX, CY + 215, text="NEARBY GAS STATIONS", fill=MUTED,
            font=("Helvetica", 15, "bold"))
        self.station_names, self.station_prices, self.station_dists = [], [], []
        for i in range(STATIONS_TO_SHOW):
            y = CY + 250 + i * 32
            self.station_names.append(self.canvas.create_text(
                60, y, text="", fill=TEXT, anchor="w", font=("Helvetica", 16)))
            self.station_prices.append(self.canvas.create_text(
                WIDTH - 165, y, text="", fill=TEXT, anchor="e", font=("Helvetica", 16)))
            self.station_dists.append(self.canvas.create_text(
                WIDTH - 60, y, text="", fill=TEXT, anchor="e", font=("Helvetica", 16)))
        self.canvas.create_text(
            CX, CY + 250 + STATIONS_TO_SHOW * 32, text="\u2605 lowest price among reachable stations",
            fill=MUTED, font=("Helvetica", 12))

    def create_buttons(self):
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(pady=(0, 20))
        tk.Button(frame, text=f"Drive {DRIVE_STEP_MILES} miles",
                  font=("Helvetica", 14), padx=12, pady=4,
                  command=self.drive).pack(side="left", padx=8)
        tk.Button(frame, text="Refuel", font=("Helvetica", 14), padx=12, pady=4,
                  command=self.sensor.simulate_refuel).pack(side="left", padx=8)

    def drive(self):
        """Demo button: use fuel and move the car at the same time."""
        self.sensor.simulate_drive(DRIVE_STEP_MILES)
        self.gps.simulate_drive(DRIVE_STEP_MILES)

    # ---------- Updating ----------
    def poll_sensor(self):
        """Read the sensor and GPS, then update the numbers and station list."""
        status = self.sensor.status()
        self.target = status.percent

        if status.level == "CRITICAL":
            message, color = "\u26A0 CRITICAL: REFUEL NOW", RED
        elif status.level == "LOW":
            message, color = "\u26A0 LOW FUEL", AMBER
        else:
            message, color = "Fuel OK", GREEN

        self.canvas.itemconfig(self.percent_text, text=f"{status.percent:.0f}%")
        self.canvas.itemconfig(
            self.detail_text,
            text=f"{status.gallons:.1f} gal   \u2022   {status.range_miles:.0f} mi range")
        self.canvas.itemconfig(self.status_text, text=message, fill=color)

        lat, lon = self.gps.position()
        self.canvas.itemconfig(self.gps_text, text=f"GPS  {lat:.4f}, {lon:.4f}")
        self.update_stations(find_nearby_stations(lat, lon), status)

        self.root.after(SENSOR_READ_MS, self.poll_sensor)

    def update_stations(self, stations, status):
        """Show the nearest stations with prices, highlighting the suggested stop."""
        title, title_color, suggested = plan_stop(stations, status)
        cheapest = cheapest_in_range(stations, status)
        self.canvas.itemconfig(self.stations_title, text=title, fill=title_color)

        for i in range(STATIONS_TO_SHOW):
            if i < len(stations):
                s = stations[i]
                if not station_in_range(s, status):
                    color = RED                     # probably can't make it
                elif s is suggested:
                    color = GREEN                   # go here
                else:
                    color = TEXT
                marker = "\u25B6" if s is suggested else f"{i + 1}."
                star = "\u2605 " if s is cheapest else ""
                name = f"{marker}  {s.name}"
                price = f"{star}${s.price:.2f}/gal"
                dist = f"{s.distance_miles:.1f} mi"
            else:
                name, price, dist, color = "", "", "", TEXT
            self.canvas.itemconfig(self.station_names[i], text=name, fill=color)
            self.canvas.itemconfig(self.station_prices[i], text=price, fill=color)
            self.canvas.itemconfig(self.station_dists[i], text=dist, fill=color)

    def animate(self):
        """Ease the needle toward the target so it moves smoothly."""
        difference = self.target - self.displayed
        self.displayed = self.target if abs(difference) < 0.05 else self.displayed + difference * 0.12

        a = percent_to_radians(self.displayed)
        tip_x = CX + NEEDLE_LENGTH * math.cos(a)
        tip_y = CY - NEEDLE_LENGTH * math.sin(a)
        self.canvas.coords(self.needle, CX, CY, tip_x, tip_y)

        self.root.after(ANIMATION_MS, self.animate)


# =====================================================================
# Run it
# =====================================================================

def run_fuel_gauge():
    """Open the fuel gauge. Returns when the window closes."""
    run_window(lambda root: FuelGauge(root, FuelSensor(start_percent=60), GPS()))


def main():
    run_fuel_gauge()


if __name__ == "__main__":
    main()
