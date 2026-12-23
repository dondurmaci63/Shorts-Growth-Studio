"""2.0.1: animations are drawn in their own low-priority process, so the window never waits for the drawing.

`python -m shortsbot.drawproc job.json` draws one job; progress comes back as "P <percent>" lines.
"""

from __future__ import annotations

import atexit
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("shortsbot")
LOW = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0  # no console window, below normal priority
_running: set[subprocess.Popen] = set()


def _draw(job: dict, on_progress=None) -> None:
    from . import motion, pixel
    a = (job["ffmpeg"],)
    rest = (job["scenes"], job["starts"], job["dur"], Path(job["out"]), job["threads"], job["seed"])
    if job["look"] == "pixel":
        pixel.render(*a, *rest, on_progress, job["loop"], job["design"])
    else:
        motion.render(*a, job["look"], *rest, job["font"], on_progress, job["loop"], job["design"])


def render(job: dict, on_progress=None) -> None:
    """Draw in a separate process; inside this one only when Windows refuses to start it."""
    path = Path(job["out"]).with_suffix(".job.json")
    errors = path.with_suffix(".err")
    path.write_text(json.dumps(job), encoding="utf-8")
    root = str(Path(__file__).resolve().parents[1])
    try:
        with errors.open("wb") as err:
            try:
                p = subprocess.Popen([sys.executable, "-m", "shortsbot.drawproc", str(path)], cwd=root,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err, creationflags=LOW,
                                     env={**os.environ, "PYTHONPATH": root, "PYTHONIOENCODING": "utf-8"}, text=True, encoding="utf-8")
            except OSError as e:
                log.info("Drawing inside the app: %s", e)
                _draw(job, on_progress)
                return
            _running.add(p)
            try:
                for line in p.stdout:
                    if on_progress and line.startswith("P "):
                        on_progress(int(line[2:]))
                code = p.wait()
            finally:
                if p.poll() is None:
                    p.kill()
                _running.discard(p)
        if code:
            raise RuntimeError(f"Animation failed: {errors.read_text(encoding='utf-8', errors='replace')[-1500:] or code}")
    finally:
        path.unlink(missing_ok=True)
        errors.unlink(missing_ok=True)


@atexit.register
def _stop() -> None:
    for p in list(_running):
        p.kill()


if __name__ == "__main__":
    if hasattr(os, "nice"):
        os.nice(10)
    _draw(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), lambda n: print("P", n, flush=True))
