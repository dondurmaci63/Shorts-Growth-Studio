"""Shorts Growth Studio - desktop app entry point."""

from shortsbot import errors, logsetup
from shortsbot.gui import run

if __name__ == "__main__":
    logsetup.setup()
    errors.install_hooks()
    errors.prune_on_update()
    run()
