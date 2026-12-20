"""Google Drive storage (1.5): every report, analysis, statistic and video in one Drive account.

The account is chosen freely (e.g. a second Google account with a lot of space): it has its own
sign-in (drive_token.json), separate from the YouTube channels. The scope is the smallest one,
drive.file: the app only sees the files and folders it made itself, never the rest of the Drive.
The Google Drive API must be enabled once in the Cloud project.

Folders:  SG Studio Veri / <channel> / Raporlar, Analizler, İstatistikler, Videolar, Gelen kutusu, Marka
"""

from __future__ import annotations

import io
import logging
import mimetypes
import re
import threading
from pathlib import Path

from . import config

log = logging.getLogger("shortsbot")
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
ROOT_NAME = "SG Studio Veri"
FOLDER = "application/vnd.google-apps.folder"
DRIVE_LIBRARY = "https://console.cloud.google.com/apis/library/drive.googleapis.com"
_lock = threading.RLock()
_cache: dict = {}


class DriveError(RuntimeError):
    pass


def _token_path():
    return config.USER_DIR / "drive_token.json"


def connected() -> bool:
    try:
        _creds()
        return True
    except Exception:
        return False


def _creds(interactive: bool = False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    cached = _cache.get("creds")
    if cached is not None and cached.valid and not interactive:
        return cached
    creds = None
    p = _token_path()
    if p.exists() and not interactive:
        creds = Credentials.from_authorized_user_file(str(p), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            p.write_text(creds.to_json(), encoding="utf-8")
        except Exception:
            creds = None
    if not creds or not creds.valid:
        if not interactive:
            raise DriveError("Google Drive is not connected")
        from google_auth_oauthlib.flow import InstalledAppFlow
        secret = config.find_client_secret()
        if not secret.exists():
            raise DriveError("client_secret.json not found")
        # select_account: the owner picks WHICH Google account keeps the data (e.g. the big one)
        creds = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES).run_local_server(
            port=0, prompt="select_account consent")
        p.write_text(creds.to_json(), encoding="utf-8")
    _cache["creds"] = creds
    return creds


def connect(cfg: dict | None = None) -> dict:
    """Sign in with the chosen account. A different account starts a fresh folder tree."""
    _cache.clear()
    _creds(interactive=True)
    info = account()
    if cfg is not None:
        st = cfg.setdefault("storage", {})
        if st.get("account_email") != info.get("email"):
            st["root_id"], st["folders"] = "", {}
        st["account_email"] = info.get("email", "")
        st["ask_account"] = False
        config.save(cfg)
    return info


def disconnect(cfg: dict | None = None) -> None:
    _token_path().unlink(missing_ok=True)
    _cache.clear()
    if cfg is not None:
        st = cfg.setdefault("storage", {})
        st["account_email"], st["root_id"], st["folders"] = "", "", {}
        config.save(cfg)


def _service():
    svc = _cache.get("svc")
    creds = _creds()
    if svc is None or _cache.get("svc_token") is not creds.token:
        from googleapiclient.discovery import build
        svc = build("drive", "v3", credentials=creds, cache_discovery=False)
        _cache["svc"], _cache["svc_token"] = svc, creds.token
    return svc


def _explain(e: Exception) -> Exception:
    text = str(e)
    if "accessNotConfigured" in text or "has not been used" in text or "SERVICE_DISABLED" in text:
        return DriveError(f"Google Drive API is off in your Cloud project. Enable it: {DRIVE_LIBRARY}")
    if "storageQuotaExceeded" in text:
        return DriveError("Google Drive is full")
    return e


def account() -> dict:
    """E-mail, name and free space of the storage account."""
    try:
        a = _service().about().get(fields="user(emailAddress,displayName),storageQuota").execute()
    except Exception as e:
        raise _explain(e) from e
    q = a.get("storageQuota", {})
    limit, used = int(q.get("limit") or 0), int(q.get("usage") or 0)
    return {"email": a.get("user", {}).get("emailAddress", ""), "name": a.get("user", {}).get("displayName", ""),
            "limit": limit, "used": used, "free": max(limit - used, 0) if limit else None}


def safe_name(text: str) -> str:
    return re.sub(r"[\\/:*?\"<>|']+", " ", text or "").strip()[:80] or "-"


def _find_or_make(svc, name: str, parent: str | None) -> str:
    q = f"name='{name}' and mimeType='{FOLDER}' and trashed=false"
    if parent:
        q += f" and '{parent}' in parents"
    found = svc.files().list(q=q, spaces="drive", fields="files(id)").execute().get("files") or []
    if found:
        return found[0]["id"]
    body = {"name": name, "mimeType": FOLDER}
    if parent:
        body["parents"] = [parent]
    return svc.files().create(body=body, fields="id").execute()["id"]


def _alive(svc, fid: str) -> bool:
    try:
        return not svc.files().get(fileId=fid, fields="id,trashed").execute().get("trashed")
    except Exception:
        return False


def root_id(cfg: dict, svc=None) -> str:
    st = cfg.setdefault("storage", {})
    svc = svc or _service()
    fid = st.get("root_id") or ""
    if fid and _alive(svc, fid):
        return fid
    fid = _find_or_make(svc, ROOT_NAME, None)
    st["root_id"], st["folders"] = fid, {}
    config.save(cfg)
    return fid


def folder(cfg: dict, parts: list[str] | tuple[str, ...], svc=None) -> str:
    """The folder ROOT/parts[0]/parts[1]/… (made when missing, ids remembered)."""
    with _lock:
        svc = svc or _service()
        st = cfg.setdefault("storage", {})
        known = st.setdefault("folders", {})
        key = "/".join(safe_name(p) for p in parts)
        fid = known.get(key)
        if fid and _cache.get("ok_" + fid):
            return fid
        if fid and _alive(svc, fid):
            _cache["ok_" + fid] = True
            return fid
        parent = root_id(cfg, svc)
        path = []
        for p in parts:
            path.append(safe_name(p))
            sub = "/".join(path)
            pid = known.get(sub) if sub != key else None
            if not pid or not _alive(svc, pid):
                pid = _find_or_make(svc, safe_name(p), parent)
                known[sub] = pid
            parent = pid
        known[key] = parent
        _cache["ok_" + parent] = True
        config.save(cfg)
        return parent


def folder_id(cfg: dict, svc=None) -> str:
    """Kept for older callers: the root folder."""
    return root_id(cfg, svc)


def link(fid: str) -> str:
    return f"https://drive.google.com/drive/folders/{fid}"


def upload(cfg: dict, name: str, content: str, mime: str = "text/markdown",
           parts: list[str] | tuple[str, ...] = ("Raporlar",)) -> str:
    """Create or replace a text file; returns its link."""
    from googleapiclient.http import MediaIoBaseUpload
    with _lock:
        try:
            svc = _service()
            fid = folder(cfg, parts, svc)
            safe = safe_name(name)
            existing = svc.files().list(q=f"name='{safe}' and '{fid}' in parents and trashed=false",
                                        fields="files(id)").execute().get("files") or []
            media = MediaIoBaseUpload(io.BytesIO(content.encode("utf-8")), mimetype=mime, resumable=False)
            if existing:
                f = svc.files().update(fileId=existing[0]["id"], media_body=media,
                                       fields="id,webViewLink").execute()
            else:
                f = svc.files().create(body={"name": safe, "parents": [fid]}, media_body=media,
                                       fields="id,webViewLink").execute()
            return f.get("webViewLink", "")
        except DriveError:
            raise
        except Exception as e:
            raise _explain(e) from e


def upload_file(cfg: dict, path: Path, parts: list[str] | tuple[str, ...], name: str = "",
                replace: bool = True) -> str:
    """Upload a file (videos in 8 MB pieces, so a slow line never times out). Returns its link."""
    from googleapiclient.http import MediaFileUpload
    path = Path(path)
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    try:
        svc = _service()
        fid = folder(cfg, parts, svc)
        safe = safe_name(name or path.name)
        existing = []
        if replace:
            existing = svc.files().list(q=f"name='{safe}' and '{fid}' in parents and trashed=false",
                                        fields="files(id)").execute().get("files") or []
        big = path.stat().st_size > 5 * 1024 * 1024
        media = MediaFileUpload(str(path), mimetype=mime, resumable=big, chunksize=8 * 1024 * 1024)
        if existing:
            req = svc.files().update(fileId=existing[0]["id"], media_body=media, fields="id,webViewLink")
        else:
            req = svc.files().create(body={"name": safe, "parents": [fid]}, media_body=media,
                                     fields="id,webViewLink")
        if not big:
            return req.execute().get("webViewLink", "")
        res = None
        while res is None:
            _status, res = req.next_chunk(num_retries=3)
        return res.get("webViewLink", "")
    except DriveError:
        raise
    except Exception as e:
        raise _explain(e) from e
