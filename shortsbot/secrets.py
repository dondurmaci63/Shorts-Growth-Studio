"""Encrypts API keys in config.json so they can't be read by copying the file.

On Windows the keys are protected with DPAPI: only the same Windows user on the
same computer can decrypt them. Elsewhere they stay as plain text.
"""
from __future__ import annotations

import base64
import logging
import sys

log = logging.getLogger("shortsbot")
PREFIX = "enc1:"
SECRET_NAMES = ("api_key", "github_token", "pixabay_api_key", "pexels_api_key", "coverr_api_key",
                "freesound_api_key", "elevenlabs_api_key", "telegram_token", "smtp_password", "client_secret", "app_secret",
                "web_token")


def _dpapi(data: bytes, encrypt: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(data, len(data))
    blob_in, blob_out = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), BLOB()
    entropy_raw = b"ShortsGrowthStudio"
    ebuf = ctypes.create_string_buffer(entropy_raw, len(entropy_raw))
    entropy = BLOB(len(entropy_raw), ctypes.cast(ebuf, ctypes.POINTER(ctypes.c_char)))
    fn = crypt32.CryptProtectData if encrypt else crypt32.CryptUnprotectData
    ok = (fn(ctypes.byref(blob_in), "sgs" if encrypt else None, ctypes.byref(entropy), None, None,
             0x01, ctypes.byref(blob_out)))  # CRYPTPROTECT_UI_FORBIDDEN
    if not ok:
        raise OSError("DPAPI failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def protect(value: str) -> str:
    if not value or value.startswith(PREFIX) or sys.platform != "win32":
        return value
    try:
        enc = _dpapi(value.encode("utf-8"), True)
        if _dpapi(enc, False).decode("utf-8") != value:  # never risk losing a key
            return value
        return PREFIX + base64.b64encode(enc).decode("ascii")
    except Exception as e:  # keep working even if encryption is unavailable
        log.warning("Could not encrypt a key: %s", e)
        return value


def reveal(value: str) -> str:
    if not value or not value.startswith(PREFIX):
        return value
    try:
        return _dpapi(base64.b64decode(value[len(PREFIX):]), False).decode("utf-8")
    except Exception:
        log.warning("A saved key could not be decrypted (another user or PC?); please enter it again.")
        return ""


def walk(obj, fn) -> None:
    """Apply fn to every secret field inside the config, in place."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and k in SECRET_NAMES:
                obj[k] = fn(v)
            elif isinstance(v, (dict, list)):
                walk(v, fn)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, fn)
