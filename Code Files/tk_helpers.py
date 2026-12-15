"""Shared Tkinter window manager: one hidden Tk root, many Toplevel screens."""

import tkinter as tk

_app_root = None


def get_app_root():
    global _app_root
    if _app_root is None:
        _app_root = tk.Tk()
        _app_root.withdraw()
    return _app_root


def cancel_pending_jobs():
    if _app_root is None:
        return
    try:
        jobs = _app_root.tk.splitlist(_app_root.tk.call("after", "info"))
        for job in jobs:
            _app_root.tk.call("after", "cancel", job)
    except tk.TclError:
        pass


def run_window(build):
    """Build a screen in a Toplevel and wait until that screen closes."""
    app_root = get_app_root()
    window = tk.Toplevel(app_root)
    screen = None
    try:
        screen = build(window)
        app_root.wait_window(window)
        return screen
    finally:
        cancel_pending_jobs()
        try:
            if window.winfo_exists():
                window.destroy()
        except tk.TclError:
            pass


def shutdown():
    """Destroy the shared Tk root after the dashboard exits."""
    global _app_root
    if _app_root is not None:
        cancel_pending_jobs()
        try:
            _app_root.destroy()
        except tk.TclError:
            pass
        _app_root = None
