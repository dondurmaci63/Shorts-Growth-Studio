"""SG Studio - desktop app entry point.  `app.py --tray` starts hidden in the system tray."""

import logging
import sys

from shortsbot import errors, lock, logsetup


def safely(step) -> None:
    """Housekeeping must never keep the app from starting."""
    try:
        step()
    except Exception as e:  # noqa: BLE001
        logging.getLogger("shortsbot").warning("Start-up step %s failed: %s", step.__name__, e)


def message(text: str) -> None:
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo("SG Studio", text)
    root.destroy()


def main() -> None:
    safely(logsetup.setup)
    safely(errors.install_hooks)
    try:
        lock.acquire("window")  # first: a second copy would upload everything twice
    except lock.AlreadyRunning as e:
        message(f"SG Studio is already running ({e}).\nSG Studio zaten çalışıyor: görev çubuğundaki / tepsideki "
                "simgeye bak.")
        return
    except Exception as e:  # noqa: BLE001 - e.g. the lock file cannot be written
        logging.getLogger("shortsbot").warning("Lock: %s", e)
    safely(errors.prune_on_update)
    try:
        from shortsbot.ui import run
        run(start_hidden="--tray" in sys.argv)
    except Exception as e:
        logging.getLogger("shortsbot").exception("The window could not start")
        errors.record("start", e)
        message(f"SG Studio başlayamadı / could not start:\n{str(e)[:400]}")
        raise
    finally:
        lock.release()


if __name__ == "__main__":
    main()
