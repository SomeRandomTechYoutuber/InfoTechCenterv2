"""Main car dashboard launcher."""
import sys
print(sys.executable)
import traceback

import welcome_screen
import home_screen
import fuel_monitor
import weather_screen
import navigation_screen
from home_screen import App
from tk_helpers import shutdown

APPS = [
    App("Weather", "\u2600", weather_screen.run_weather, "Current conditions"),
    App("Fuel", "\u26FD", fuel_monitor.run_fuel_gauge, "Gauge & gas stations"),
    App("Music", "\u266B"),
    App("Navigation", "\u27A4", navigation_screen.run_navigation, "Simulated GPS map"),
]


def main():
    try:
        welcome_screen.run_welcome()
        while True:
            app = home_screen.run_home(APPS, title=welcome_screen.CAR_BRAND)
            if app is None:
                break
            try:
                app.launch()
            except Exception:
                traceback.print_exc()
    finally:
        shutdown()


if __name__ == "__main__":
    main()
