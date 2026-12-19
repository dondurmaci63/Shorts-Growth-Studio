"""Installs a downloaded update after the app has closed, then restarts it.

Runs on its own (standard library only). Never touches the user data folder,
the app's .venv, or MoneyPrinterTurbo's config.toml and storage.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

SKIP_APP = {".venv", "MoneyPrinterTurbo", "data", "config.json", ".git", "__pycache__", "tools", "kurulum_log.txt"}
SKIP_MPT = {".venv", "config.toml", "storage", ".git"}


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line)
    with open(ARGS.log, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def wait_for_exit(pid: int, timeout: int = 120) -> None:
    if sys.platform == "win32":
        import ctypes
        k32 = ctypes.windll.kernel32
        handle = k32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if handle:
            k32.WaitForSingleObject(handle, timeout * 1000)
            k32.CloseHandle(handle)
    else:
        import os
        end = time.time() + timeout
        while time.time() < end:
            try:
                os.kill(pid, 0)
            except OSError:
                return
            time.sleep(0.5)
    time.sleep(1)


def copy_tree(src: Path, dst: Path, skip: set) -> None:
    for item in src.iterdir():
        if item.name in skip or item.name.startswith("client_secret"):
            continue
        target = dst / item.name
        if item.is_dir():
            target.mkdir(exist_ok=True)
            copy_tree(item, target, set())
        else:
            for attempt in range(10):
                try:
                    shutil.copy2(item, target)
                    break
                except PermissionError:
                    time.sleep(1)
            else:
                raise RuntimeError(f"Cannot replace {target}")


def venv_python(folder: Path) -> Path:
    return folder / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def pip_install(folder: Path, app: Path | None = None) -> None:
    py = venv_python(folder)
    if not py.exists():
        return
    log(f"Installing packages in {folder.name}...")
    req = str(folder / "requirements.txt")
    uv = (app or folder) / "tools" / ("uv.exe" if sys.platform == "win32" else "uv")
    if uv.exists():  # much faster, same result
        r = subprocess.run([str(uv), "pip", "install", "--python", str(py), "-r", req], cwd=str(folder))
        if r.returncode == 0:
            return
        core = (app or folder) / "mpt_core_requirements.txt"
        if folder.name == "MoneyPrinterTurbo" and core.exists():
            r = subprocess.run([str(uv), "pip", "install", "--python", str(py), "-r", str(core)], cwd=str(folder))
            if r.returncode == 0:
                return
    subprocess.run([str(py), "-m", "pip", "install", "-r", req], check=True, cwd=str(folder))


def update_moneyprinter(app: Path, sha: str) -> None:
    mpt = app / "MoneyPrinterTurbo"
    if not (mpt / "main.py").exists():
        return
    log(f"Updating MoneyPrinterTurbo to {sha[:7]}...")
    work = Path(tempfile.mkdtemp(prefix="sgs-mpt-"))
    zpath = work / "mpt.zip"
    urllib.request.urlretrieve(
        f"https://github.com/harry0703/MoneyPrinterTurbo/archive/{sha}.zip", zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(work)
    root = next(p for p in work.iterdir() if p.is_dir())
    copy_tree(root, mpt, SKIP_MPT)
    pip_install(mpt, app)
    shutil.rmtree(work, ignore_errors=True)


def main() -> None:
    src, app = Path(ARGS.src), Path(ARGS.app)
    log(f"Waiting for the app to close (pid {ARGS.pid})...")
    wait_for_exit(ARGS.pid)

    old_req = (app / "requirements.txt").read_text(encoding="utf-8") if (app / "requirements.txt").exists() else ""
    old_mpt = (app / "mpt_version.txt").read_text().strip() if (app / "mpt_version.txt").exists() else ""

    log("Copying new files...")
    copy_tree(src, app, SKIP_APP)

    if (app / "requirements.txt").read_text(encoding="utf-8") != old_req:
        pip_install(app)
    new_mpt = (app / "mpt_version.txt").read_text().strip() if (app / "mpt_version.txt").exists() else ""
    if new_mpt and new_mpt != old_mpt:
        try:
            update_moneyprinter(app, new_mpt)
        except Exception as e:  # the app still works with the old engine
            log(f"MoneyPrinterTurbo update failed (old version kept): {e}")

    (app / "VERSION").write_text(json.dumps({"sha": ARGS.sha, "date": ARGS.date}), encoding="utf-8")
    log(f"Updated to {ARGS.sha[:7]}. Restarting...")
    shutil.rmtree(src.parent.parent, ignore_errors=True)


def relaunch() -> None:
    app = Path(ARGS.app)
    py = venv_python(app)
    if sys.platform == "win32":
        pyw = py.with_name("pythonw.exe")
        py = pyw if pyw.exists() else py
    subprocess.Popen([str(py if py.exists() else sys.executable), str(app / "app.py")], cwd=str(app))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for a in ("--pid", "--src", "--app", "--sha", "--date", "--log"):
        p.add_argument(a, required=True)
    ARGS = p.parse_args()
    ARGS.pid = int(ARGS.pid)
    try:
        main()
    except Exception as e:
        log(f"UPDATE FAILED: {e}")
    relaunch()
