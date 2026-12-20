"""'Start with Windows': a shortcut in the user's Startup folder that opens the app in the tray."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from . import config

NAME = "SG Studio"
OLD_NAMES = ("Shorts Growth Studio",)


def _startup_dir() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if os.name != "nt" or not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _link(name: str = NAME) -> Path | None:
    d = _startup_dir()
    return d / f"{name}.lnk" if d else None


def enabled() -> bool:
    return any((p := _link(n)) is not None and p.exists() for n in (NAME, *OLD_NAMES))


def set_enabled(on: bool) -> None:
    if os.name != "nt":
        return
    for n in OLD_NAMES:  # the 1.0-1.3 installer made one under the old name
        old = _link(n)
        if old and old.exists():
            old.unlink()
    link = _link()
    if not on:
        if link and link.exists():
            link.unlink()
        return
    pythonw = config.APP_DIR / ".venv" / "Scripts" / "pythonw.exe"
    target = pythonw if pythonw.exists() else Path(sys.executable)
    q = lambda p: str(p).replace("'", "''")  # noqa: E731 - PowerShell single-quote escape
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{q(link)}');"
          f"$s.TargetPath='{q(target)}';$s.Arguments='\"{q(config.APP_DIR / 'app.py')}\" --tray';"
          f"$s.WorkingDirectory='{q(config.APP_DIR)}';$s.IconLocation='{q(config.APP_DIR / 'icon.ico')}';$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
