"""Create the SG Studio Desktop shortcut (and a Startup shortcut that opens it in the tray at login)."""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def remove_old(folder: str, name: str = "Shorts Growth Studio") -> None:
    """1.0-1.3 shortcuts had the old name."""
    ps = (f"$p=[Environment]::GetFolderPath('{folder}') + '\\{name}.lnk';"
          "if (Test-Path $p) { Remove-Item $p }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False)


def shortcut(folder: str, name: str, args: str = "") -> None:
    pythonw = HERE / ".venv" / "Scripts" / "pythonw.exe"
    target = pythonw if pythonw.exists() else Path(sys.executable)
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
        f"[Environment]::GetFolderPath('{folder}') + '\\{name}.lnk');"
        f"$s.TargetPath='{target}';"
        f"$s.Arguments='\"{HERE / 'app.py'}\"{args}';"
        f"$s.WorkingDirectory='{HERE}';"
        f"$s.IconLocation='{HERE / 'icon.ico'}';"
        "$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    print(f"Shortcut created in {folder}: {name}")


if __name__ == "__main__":
    if os.name != "nt":
        sys.exit("Shortcuts are only created on Windows.")
    for place in ("Desktop", "Startup"):
        remove_old(place)
    shortcut("Desktop", "SG Studio")
    if "--no-startup" not in sys.argv:
        shortcut("Startup", "SG Studio", " --tray")
