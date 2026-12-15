
"""Main car dashboard launcher."""

import traceback

import welcome_screen
import home_screen
import fuel_monitor
import weather_screen

from home_screen import App
from tk_helpers import shutdown


APPS = [
    App("Weather", "\u2600", weather_screen.run_weather,
        "Current conditions"),

    App("Fuel", "\u26FD", fuel_monitor.run_fuel_gauge,
        "Gauge & gas stations"),

    App("Music", "\u266B"),

    App("Navigation", "\u27A4"),
]


def main():
    try:
        # 1. Welcome screen
        welcome_screen.run_welcome()

        # 2. Keep returning to the home screen.
        while True:
            app = home_screen.run_home(
                APPS,
                title=welcome_screen.CAR_BRAND
            )

            # Escape on the home screen exits the dashboard.
            if app is None:
                break

            try:
                # Open the selected screen.
                app.launch()

            except Exception:
                traceback.print_exc()

    finally:
        # Destroy the ONE main Tk root when everything is finished.
        shutdown()


if __name__ == "__main__":
    main()
