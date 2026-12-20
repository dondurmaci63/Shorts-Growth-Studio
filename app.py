"""SG Studio - desktop app entry point.  `app.py --tray` starts hidden in the system tray."""

import sys

from shortsbot import errors, lock, logsetup


def main() -> None:
    logsetup.setup()
    errors.install_hooks()
    errors.prune_on_update()
    try:
        lock.acquire("window")
    except lock.AlreadyRunning as e:  # a second copy would upload everything twice
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("SG Studio", f"SG Studio is already running ({e}).\n"
                            "SG Studio zaten çalışıyor: görev çubuğundaki / tepsideki simgeye bak.")
        return
    from shortsbot.gui import run
    run(start_hidden="--tray" in sys.argv)


if __name__ == "__main__":
    main()
