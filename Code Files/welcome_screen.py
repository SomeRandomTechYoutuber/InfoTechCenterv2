"""Car welcome screen: runs a (simulated) sensor check popup, then greets
the passenger with a fade-in message and a short safety reminder.

Uses only the Python standard library (tkinter), so nothing to install.
Run with:  python welcome_screen.py
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime

from tk_helpers import run_window

# ---- Easy settings to customize ----
CAR_BRAND = "ThisCar"
PASSENGER_NAME = "David"      # later: load this from a profile or key fob
DISPLAY_SECONDS = 10          # how long the greeting stays up
FULLSCREEN = True             # set True on the real car display
BG_COLOR = (15, 20, 30)       # dark navy (RGB)
POPUP_COLOR = (28, 36, 50)    # slightly lighter navy for the popup (RGB)
TEXT_COLOR = (255, 255, 255)  # white (RGB)
ACCENT_COLOR = (0, 200, 255)  # cyan (RGB)
WARNING_COLOR = (255, 190, 60)  # amber (RGB) for safety messages

# Sensor check popup (SIMULATED: see check_next for where to plug in real data)
SENSOR_CHECKS = [
    "tire pressure",
    "brake system",
    "door sensors",
    "seat belt sensors",
    "battery level",
]
CHECK_DELAY_MS = 700          # time spent on each simulated check

# Safety reminders shown on the welcome screen
ALWAYS_WARNINGS = [
    "Please obey all traffic laws and avoid distractions while driving.",
]
SEATBELT_WARNING = "Please fasten your seat belt."


def get_greeting():
    """Pick a greeting based on the time of day."""
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 18:
        return "Good afternoon"
    return "Good evening"


def get_safety_warnings(seatbelt_fastened=False):
    """Build the list of safety messages to show.

    In a real car, `seatbelt_fastened` should come from the vehicle's
    seat belt sensor so the reminder only appears when it's needed.
    """
    warnings = []
    if not seatbelt_fastened:
        warnings.append(SEATBELT_WARNING)
    warnings.extend(ALWAYS_WARNINGS)
    return warnings


def blend(start, end, t):
    """Blend two RGB colors; t=0 gives start, t=1 gives end. Returns hex."""
    r, g, b = (int(s + (e - s) * t) for s, e in zip(start, end))
    return f"#{r:02x}{g:02x}{b:02x}"


class WelcomeScreen:
    def __init__(self, root, name, seatbelt_fastened=False):
        self.root = root
        self.root.title(f"{CAR_BRAND} Welcome")
        self.root.geometry("1024x600")
        self.bg = blend(BG_COLOR, BG_COLOR, 0)
        self.root.configure(bg=self.bg)
        if FULLSCREEN:
            self.root.attributes("-fullscreen", True)
        self.root.bind("<Escape>", lambda e: self.root.destroy())

        # Labels start invisible (text color = background) until the fade-in.
        self.brand = tk.Label(root, text=CAR_BRAND.upper(), bg=self.bg, fg=self.bg,
                              font=("Helvetica", 22, "bold"))
        self.greeting = tk.Label(root, text=f"{get_greeting()}, {name}",
                                 bg=self.bg, fg=self.bg, font=("Helvetica", 44, "bold"))
        self.subtitle = tk.Label(root, text="Welcome aboard.",
                                 bg=self.bg, fg=self.bg, font=("Helvetica", 20))
        self.safety = tk.Label(
            root,
            text="\u26A0  " + "\n\u26A0  ".join(get_safety_warnings(seatbelt_fastened)),
            bg=self.bg, fg=self.bg, font=("Helvetica", 18, "bold"), justify="center")

        self.brand.place(relx=0.5, rely=0.22, anchor="center")
        self.greeting.place(relx=0.5, rely=0.42, anchor="center")
        self.subtitle.place(relx=0.5, rely=0.56, anchor="center")
        self.safety.place(relx=0.5, rely=0.78, anchor="center")

        # Step 1: sensor check popup. Step 2 (greeting) starts when it finishes.
        self.show_sensor_popup()

    # ---------- Sensor check popup ----------
    def show_sensor_popup(self):
        popup_bg = blend(POPUP_COLOR, POPUP_COLOR, 0)
        # The popup is a frame placed inside the main window (not a separate
        # window), so it always appears centered, whatever the operating system.
        self.popup = tk.Frame(self.root, bg=popup_bg, highlightthickness=2,
                              highlightbackground=blend(ACCENT_COLOR, ACCENT_COLOR, 0))
        self.popup.pack_propagate(False)
        self.popup.place(relx=0.5, rely=0.5, anchor="center", width=460, height=200)
        self.popup.lift()

        tk.Label(self.popup, text="VEHICLE CHECK", bg=popup_bg,
                 fg=blend(ACCENT_COLOR, ACCENT_COLOR, 0),
                 font=("Helvetica", 14, "bold")).pack(pady=(24, 4))

        self.status = tk.Label(self.popup, text="Starting up...", bg=popup_bg,
                               fg=blend(TEXT_COLOR, TEXT_COLOR, 0),
                               font=("Helvetica", 18))
        self.status.pack(pady=8)

        style = ttk.Style()
        style.theme_use("clam")                    # "clam" lets us change the colors
        style.configure("Car.Horizontal.TProgressbar",
                        troughcolor=self.bg,
                        background=blend(ACCENT_COLOR, ACCENT_COLOR, 0),
                        bordercolor=popup_bg, lightcolor=blend(ACCENT_COLOR, ACCENT_COLOR, 0),
                        darkcolor=blend(ACCENT_COLOR, ACCENT_COLOR, 0))
        self.progress = ttk.Progressbar(self.popup, length=360, maximum=100,
                                        style="Car.Horizontal.TProgressbar")
        self.progress.pack(pady=16)

        self.root.focus_force()
        self.root.after(600, self.check_next, 0)

    def check_next(self, index):
        """Run one simulated check, then schedule the next one."""
        total = len(SENSOR_CHECKS)
        if index < total:
            # TODO: in a real car, read the actual sensor here and show its real result.
            self.status.config(text=f"Checking {SENSOR_CHECKS[index]}...")
            self.progress["value"] = index / total * 100
            self.root.after(CHECK_DELAY_MS, self.check_next, index + 1)
        else:
            self.status.config(text="Checks complete")
            self.progress["value"] = 100
            self.root.after(800, self.finish_check)

    def finish_check(self):
        self.popup.destroy()
        self.fade_in(step=0, total_steps=30)
        self.root.after(DISPLAY_SECONDS * 1000, self.close)

    # ---------- Greeting ----------
    def fade_in(self, step, total_steps):
        """Gradually move each label's color from the background to its final color."""
        t = step / total_steps
        self.brand.config(fg=blend(BG_COLOR, ACCENT_COLOR, t))
        self.greeting.config(fg=blend(BG_COLOR, TEXT_COLOR, t))
        self.subtitle.config(fg=blend(BG_COLOR, (170, 180, 195), t))
        self.safety.config(fg=blend(BG_COLOR, WARNING_COLOR, t))
        if step < total_steps:
            self.root.after(40, self.fade_in, step + 1, total_steps)

    def close(self):
        # In the real car, start your main dashboard here instead of quitting.
        self.root.destroy()


def run_welcome():
    """Open the welcome screen. Returns when the screen closes."""
    run_window(lambda root: WelcomeScreen(root, PASSENGER_NAME, seatbelt_fastened=False))


def main():
    run_welcome()


if __name__ == "__main__":
    main()
