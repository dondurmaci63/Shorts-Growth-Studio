"""Small Windows power helpers: battery state and "don't sleep while working"."""
from __future__ import annotations

import sys


def on_battery() -> bool:
    """True when a laptop runs on battery (always False on desktops / other systems)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        class SPS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                        ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]

        s = SPS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
            return False
        no_battery = s.BatteryFlag == 128 or s.BatteryFlag == 255
        return s.ACLineStatus == 0 and not no_battery
    except Exception:
        return False


def keep_awake(on: bool) -> None:
    """Ask Windows not to sleep while a job runs (the screen may still turn off)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))
    except Exception:
        pass
