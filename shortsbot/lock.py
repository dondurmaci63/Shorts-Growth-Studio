"""One running copy at a time (window, `cli.py run` and `cli.py produce` must not fight over the same data).

The lock is an OS file lock on USER_DIR/app.lock: it is released automatically when the
process ends, even after a crash or power loss, so a stale lock never blocks the app.
"""

from __future__ import annotations

import os
import sys

from . import config

_handle = None


class AlreadyRunning(RuntimeError):
    pass


def _path():
    return config.USER_DIR / "app.lock"


def acquire(owner: str = "app") -> None:
    """Take the lock or raise AlreadyRunning (with the other copy's description)."""
    global _handle
    if _handle is not None:
        return
    config.USER_DIR.mkdir(parents=True, exist_ok=True)
    f = open(_path(), "a+", encoding="utf-8")
    try:
        if sys.platform == "win32":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        try:
            other = _path().with_suffix(".owner").read_text(encoding="utf-8").strip() or "?"
        except OSError:
            other = "?"
        raise AlreadyRunning(other)
    try:
        _path().with_suffix(".owner").write_text(f"{owner} pid {os.getpid()}", encoding="utf-8")
    except OSError:
        pass
    _handle = f


def release() -> None:
    global _handle
    if _handle is None:
        return
    try:
        if sys.platform == "win32":
            import msvcrt
            _handle.seek(0)
            msvcrt.locking(_handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(_handle.fileno(), fcntl.LOCK_UN)
        _handle.close()
    except OSError:
        pass
    _handle = None


def held_by_other() -> str:
    """'' when free, otherwise who holds it (does not keep the lock)."""
    if _handle is not None:
        return ""
    try:
        acquire("probe")
    except AlreadyRunning as e:
        return str(e)
    release()
    return ""
