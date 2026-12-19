"""Create a Desktop shortcut (and a Startup shortcut so autopilot runs at login)."""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def shortcut(folder: str, name: str) -> None:
    pythonw = HERE / ".venv" / "Scripts" / "pythonw.exe"
    target = pythonw if pythonw.exists() else Path(sys.executable)
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
        f"[Environment]::GetFolderPath('{folder}') + '\\{name}.lnk');"
        f"$s.TargetPath='{target}';"
        f"$s.Arguments='\"{HERE / 'app.py'}\"';"
        f"$s.WorkingDirectory='{HERE}';"
        f"$s.IconLocation='{HERE / 'icon.ico'}';"
        "$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    print(f"Shortcut created in {folder}: {name}")


if __name__ == "__main__":
    if os.name != "nt":
        sys.exit("Shortcuts are only created on Windows.")
    shortcut("Desktop", "Shorts Growth Studio")
    if "--no-startup" not in sys.argv:
        shortcut("Startup", "Shorts Growth Studio")
