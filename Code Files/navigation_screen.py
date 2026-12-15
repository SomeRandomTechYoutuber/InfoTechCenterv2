"""Navigation screen: real OpenStreetMap tiles + simulated vehicle movement.

Install the map widget first:
    python -m pip install tkintermapview

The map is real; the vehicle position and movement are simulated. No real
GPS hardware, device location, or location tracking is used.
"""

import tkinter as tk
from tkinter import messagebox

from tk_helpers import run_window
from simulated_gps import gps

BG = "#0f141e"
PANEL = "#1c2535"
TEXT = "#ffffff"
MUTED = "#aab4c3"
ACCENT = "#00c8ff"
GREEN = "#3cc878"

MOVE_STEP_MILES = 0.02  # roughly 100 feet per button press
ZOOM_LEVEL = 16


class NavigationScreen:
    def __init__(self, root):
        self.root = root
        self.map_widget = None
        self.vehicle_marker = None
        self.status_job = None

        root.title("Navigation | Simulated GPS")
        root.configure(bg=BG)
        root.geometry("1200x760")
        root.minsize(900, 600)
        root.bind("<Escape>", lambda event: root.destroy())
        root.protocol("WM_DELETE_WINDOW", root.destroy)

        self.build_layout()
        self.load_map()
        self.refresh_readout()

    def build_layout(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=18, pady=(14, 8))

        tk.Label(header, text="NAVIGATION", bg=BG, fg=TEXT,
                 font=("Helvetica", 22, "bold")).pack(side="left")
        tk.Label(header, text="SIMULATED GPS  •  LANSING, MICHIGAN",
                 bg=BG, fg=ACCENT, font=("Helvetica", 11, "bold")).pack(side="right")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        self.map_frame = tk.Frame(body, bg=PANEL, highlightthickness=1,
                                  highlightbackground="#2a3446")
        self.map_frame.pack(side="left", fill="both", expand=True)

        side = tk.Frame(body, bg=PANEL, width=260)
        side.pack(side="right", fill="y", padx=(14, 0))
        side.pack_propagate(False)

        tk.Label(side, text="VEHICLE STATUS", bg=PANEL, fg=MUTED,
                 font=("Helvetica", 11, "bold")).pack(anchor="w", padx=16, pady=(18, 8))
        self.speed_value = self.make_value(side, "0 mph")
        self.heading_value = self.make_value(side, "North")
        self.distance_value = self.make_value(side, "0.00 mi")
        self.coords_value = self.make_value(side, "")

        tk.Frame(side, bg="#2a3446", height=1).pack(fill="x", padx=16, pady=14)
        tk.Label(side, text="MANUAL MOVEMENT", bg=PANEL, fg=MUTED,
                 font=("Helvetica", 11, "bold")).pack(anchor="w", padx=16, pady=(0, 10))

        pad = tk.Frame(side, bg=PANEL)
        pad.pack(pady=2)
        self.control_button(pad, "▲", "N", 0, 1)
        self.control_button(pad, "◀", "W", 1, 0)
        self.control_button(pad, "▼", "S", 1, 1)
        self.control_button(pad, "▶", "E", 1, 2)

        tk.Label(side, text="Each tap moves the simulated car a short distance.",
                 bg=PANEL, fg=MUTED, wraplength=215, justify="left",
                 font=("Helvetica", 9)).pack(anchor="w", padx=16, pady=(12, 8))

        tk.Button(side, text="STOP", command=self.stop_vehicle,
                  bg="#303b4d", fg=TEXT, activebackground="#40516a",
                  activeforeground=TEXT, relief="flat", padx=14, pady=8,
                  font=("Helvetica", 10, "bold")).pack(fill="x", padx=16, pady=5)
        tk.Button(side, text="RESET TO LANSING", command=self.reset_vehicle,
                  bg="#16465a", fg=TEXT, activebackground="#1c6079",
                  activeforeground=TEXT, relief="flat", padx=14, pady=8,
                  font=("Helvetica", 10, "bold")).pack(fill="x", padx=16, pady=5)

        self.message = tk.Label(side, text="Map loading…", bg=PANEL, fg=GREEN,
                                wraplength=220, justify="left",
                                font=("Helvetica", 9))
        self.message.pack(anchor="w", padx=16, pady=(14, 8))

        tk.Label(side, text="Map data © OpenStreetMap contributors",
                 bg=PANEL, fg=MUTED, font=("Helvetica", 8)).pack(side="bottom", pady=12)

    def make_value(self, parent, initial):
        value = tk.Label(parent, text=initial, bg=PANEL, fg=TEXT,
                         font=("Helvetica", 15, "bold"))
        value.pack(anchor="w", padx=16, pady=5)
        return value

    def control_button(self, parent, text, direction, row, column):
        button = tk.Button(
            parent, text=text, width=4, height=2,
            command=lambda d=direction: self.move_vehicle(d),
            bg="#26344a", fg=ACCENT, activebackground="#344760",
            activeforeground=TEXT, relief="flat", font=("Helvetica", 16, "bold"))
        button.grid(row=row, column=column, padx=4, pady=4)

    def load_map(self):
        try:
            from tkintermapview import TkinterMapView
        except ImportError:
            self.message.config(
                text="Map package not installed. Close this screen and run:\n"
                     "python -m pip install tkintermapview", fg="#ffbe3c")
            tk.Label(self.map_frame,
                     text="OpenStreetMap view needs tkintermapview.\n\n"
                          "Install it with:\npython -m pip install tkintermapview",
                     bg=PANEL, fg=TEXT, justify="center",
                     font=("Helvetica", 15)).pack(expand=True)
            return

        self.map_widget = TkinterMapView(self.map_frame, corner_radius=0)
        self.map_widget.pack(fill="both", expand=True)
        lat, lon = gps.position()
        self.map_widget.set_position(lat, lon, marker=False)
        self.map_widget.set_zoom(ZOOM_LEVEL)
        self.vehicle_marker = self.map_widget.set_marker(
            lat, lon, text="SIMULATED VEHICLE",
            marker_color_circle="#00c8ff", marker_color_outside="#ffffff",
            text_color="#17202b")
        self.message.config(text="OpenStreetMap loaded. Use the arrows to move.", fg=GREEN)

    def move_vehicle(self, direction):
        gps.move(direction, MOVE_STEP_MILES)
        self.refresh_readout()
        if self.map_widget is not None:
            lat, lon = gps.position()
            self.vehicle_marker.set_position(lat, lon)
            self.map_widget.set_position(lat, lon, marker=False)

    def stop_vehicle(self):
        gps.stop()
        self.refresh_readout()

    def reset_vehicle(self):
        gps.reset()
        self.refresh_readout()
        if self.map_widget is not None:
            lat, lon = gps.position()
            self.vehicle_marker.set_position(lat, lon)
            self.map_widget.set_position(lat, lon, marker=False)

    def refresh_readout(self):
        lat, lon = gps.position()
        self.speed_value.config(text=f"{gps.speed_mph:.0f} mph")
        self.heading_value.config(text=f"Heading: {gps.heading}")
        self.distance_value.config(text=f"Distance: {gps.distance_miles:.2f} mi")
        self.coords_value.config(text=f"{lat:.5f}\n{lon:.5f}")


def run_navigation():
    """Open Navigation and return to the home screen when it closes."""
    run_window(NavigationScreen)


def main():
    run_navigation()


if __name__ == "__main__":
    main()
