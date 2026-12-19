"""Shorts Growth Studio - desktop app entry point."""

from shortsbot import logsetup
from shortsbot.gui import run

if __name__ == "__main__":
    logsetup.setup()
    run()
