"""Private daily reports in the user's own Google Drive.

Uses the same Google Cloud client (client_secret.json) as YouTube but its own sign-in
(drive_token.json) with the smallest scope, drive.file: the app can only see files it made itself.
The Google Drive API must be enabled once in the Cloud project.
"""

from __future__ import annotations

import io
import logging
import threading

from . import config

log = logging.getLogger("shortsbot")
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
FOLDER_NAME = "SG Studio Reports"
DRIVE_LIBRARY = "https://console.cloud.google.com/apis/library/drive.googleapis.com"
_lock = threading.Lock()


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

    creds = None
    p = _token_path()
    if p.exists():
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
        creds = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES).run_local_server(
            port=0, prompt="consent")
        p.write_text(creds.to_json(), encoding="utf-8")
    return creds


def connect() -> None:
    _creds(interactive=True)


def disconnect() -> None:
    _token_path().unlink(missing_ok=True)


def _service():
    from googleapiclient.discovery import build
    return build("drive", "v3", credentials=_creds(), cache_discovery=False)


def _explain(e: Exception) -> Exception:
    text = str(e)
    if "accessNotConfigured" in text or "has not been used" in text or "SERVICE_DISABLED" in text:
        return DriveError(f"Google Drive API is off in your Cloud project. Enable it: {DRIVE_LIBRARY}")
    return e


def folder_id(cfg: dict, svc=None) -> str:
    """The reports folder (made once, its id is remembered in the config)."""
    fid = cfg["update"].get("drive_folder_id") or ""
    svc = svc or _service()
    if fid:
        try:
            meta = svc.files().get(fileId=fid, fields="id,trashed").execute()
            if not meta.get("trashed"):
                return fid
        except Exception:
            pass
    q = (f"name='{FOLDER_NAME}' and mimeType='application/vnd.google-apps.folder' and trashed=false")
    found = svc.files().list(q=q, spaces="drive", fields="files(id)").execute().get("files") or []
    fid = found[0]["id"] if found else svc.files().create(
        body={"name": FOLDER_NAME, "mimeType": "application/vnd.google-apps.folder"}, fields="id").execute()["id"]
    cfg["update"]["drive_folder_id"] = fid
    config.save(cfg)
    return fid


def upload(cfg: dict, name: str, content: str, mime: str = "text/markdown") -> str:
    """Create or replace a text file in the reports folder; returns its link."""
    from googleapiclient.http import MediaIoBaseUpload
    with _lock:
        try:
            svc = _service()
            fid = folder_id(cfg, svc)
            safe = name.replace("'", "")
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
