CAR DASHBOARD - NAVIGATION STARTER

WHAT'S INCLUDED
- navigation_screen.py: OpenStreetMap display and manual movement controls.
- simulated_gps.py: shared simulated position model, starting near downtown Lansing.
- tk_helpers.py: persistent hidden Tk root with Toplevel screens; includes shutdown().
- car_dashboard.py: updated Navigation tile launch.
- requirements-navigation.txt: map widget dependency.

INSTALL
Open a terminal in your dashboard project folder and run:
    python -m pip install tkintermapview

BACK UP YOUR CURRENT FILES FIRST.
Then copy the included .py files into the same folder as your existing
welcome_screen.py, home_screen.py, fuel_monitor.py, and weather_screen.py.
The included car_dashboard.py and tk_helpers.py replace those two files.

RUN
    python car_dashboard.py

NOTES
- The map uses real OpenStreetMap tiles and requires internet access.
- Vehicle position and movement are simulated; no real GPS or device location
  is accessed.
- This first milestone adds manual movement. Automatic road-following will be
  added after the map display and shared GPS are tested.
- The existing Fuel screen still has its own GPS object in this starter. The
  next integration step is to make Fuel import the shared `gps` object from
  simulated_gps.py so both screens show exactly the same simulated position.
