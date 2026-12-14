"""Car dashboard: welcome screen first, then a home screen that opens the others.

Keep these files in the same folder:
    welcome_screen.py   (sensor check + greeting)
    home_screen.py      (the tile menu)
    fuel_monitor.py     (fuel gauge + gas stations)
    weather_screen.py   (weather)
    tk_helpers.py       (shared window helper used by all of the above)

Each screen keeps its own settings inside its own file, so their names
can never clash. Closing a screen (Escape) brings you back to the home screen.
On the home screen, Escape exits the whole dashboard.

Run with:  python car_dashboard.py

TO ADD A NEW FEATURE LATER:
  1. Write it in its own file with a run_something() function that opens its
     window with run_window() (copy the run_weather() pattern in weather_screen.py).
  2. Import that file below and add one App(...) line to APPS.
"""

import traceback

import welcome_screen
import home_screen
import fuel_monitor
import weather_screen
from home_screen import App

# The tiles on the home screen, in order. A tile with no function after the
# icon shows as "Coming soon". Icons can be any text symbol.
APPS = [
    App("Weather", "\u2600", weather_screen.run_weather, "Current conditions"),
    App("Fuel", "\u26FD", fuel_monitor.run_fuel_gauge, "Gauge & gas stations"),
    App("Music", "\u266B"),
    App("Navigation", "\u27A4"),
]


def main():
    welcome_screen.run_welcome()                 # 1) sensor check + greeting

    while True:                                  # 2) home screen, over and over
        app = home_screen.run_home(APPS, title=welcome_screen.CAR_BRAND)
        if app is None:                          # Escape on the home screen
            break
        try:
            app.launch()                         # runs until that screen closes
        except Exception:
            # A broken screen shouldn't take the whole dashboard down:
            # print the details in the terminal and go back to the home screen.
            traceback.print_exc()


if __name__ == "__main__":
    main()