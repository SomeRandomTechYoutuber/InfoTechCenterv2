"""Small helpers shared by all the screens.

Every screen opens its window with run_window(), which also tidies up when
the window closes. That tidy-up matters because the dashboard opens one
window after another: any timer (root.after) still waiting when a window
closes would otherwise go off later, while the NEXT window is open, and fail
with "invalid command name" errors.
"""

import tkinter as tk


def cancel_pending_jobs(root):
    """Cancel every timer (root.after) that is still waiting in this window."""
    try:
        for job in root.tk.splitlist(root.tk.call("after", "info")):
            root.tk.call("after", "cancel", job)
    except tk.TclError:
        pass


def run_window(build):
    """Open a window, run it until it closes, then clean up.

    `build` is a function that takes the new window and builds a screen in it,
    for example:  lambda root: WeatherScreen(root, WeatherService())
    Returns whatever `build` returned, so the caller can read results from it.
    """
    root = tk.Tk()
    try:
        screen = build(root)
        root.mainloop()
    finally:
        cancel_pending_jobs(root)
        try:
            root.destroy()      # also covers a screen that failed to build
        except tk.TclError:
            pass                # it had already closed normally
    return screen
