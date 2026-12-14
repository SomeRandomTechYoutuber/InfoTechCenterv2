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