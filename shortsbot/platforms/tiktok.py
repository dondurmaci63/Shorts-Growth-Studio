"""TikTok Content Posting API (Direct Post, FILE_UPLOAD).

Set-up the user does once (TikTok's rules, not ours):
  1. developers.tiktok.com -> Manage apps -> create an app (Desktop), add Login Kit + Content Posting API
     (Direct Post), scopes user.info.basic and video.publish.
  2. Login Kit redirect URI: http://127.0.0.1:8899/callback/ (desktop apps use a local callback).
  3. Paste the Client key and Client secret in Settings -> Platforms.
Until TikTok audits the app, posts can only be private (SELF_ONLY) and the account must be private.
"""

from __future__ import annotations

import hashlib
import http.server
import secrets as pysecrets
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

from .base import FAILED, LIVE, PROCESSING, NotReady, PlatformError, Publisher as Base

API = "https://open.tiktokapis.com/v2"
AUTH = "https://www.tiktok.com/v2/auth/authorize/"
SCOPES = "user.info.basic,video.publish"
MAX_SINGLE = 64 * 1024 * 1024
CHUNK = 10 * 1024 * 1024


class Publisher(Base):
    name = "tiktok"
    max_title = 2200
    max_caption = 2200

    @property
    def keys(self) -> dict:
        return (self.cfg.get("platforms") or {}).get("tiktok") or {}

    def missing(self) -> list[str]:
        out = []
        if not self.keys.get("client_key") or not self.keys.get("client_secret"):
            out.append("tiktok_keys")
        if not self.load_token().get("refresh_token"):
            out.append("tiktok_login")
        return out

    # ------------------------------------------------------------ sign-in
    def _token_call(self, **form) -> dict:
        import requests
        r = requests.post(f"{API}/oauth/token/", timeout=30, data=dict(
            client_key=self.keys.get("client_key", ""), client_secret=self.keys.get("client_secret", ""), **form))
        data = r.json() if r.content else {}
        if r.status_code != 200 or "access_token" not in data:
            raise PlatformError(f"TikTok sign-in failed: {data.get('error_description') or data.get('error') or r.status_code}")
        data["expires_at"] = time.time() + int(data.get("expires_in", 86400)) - 120
        return data

    def connect(self, code_or_token: str = "") -> str:
        if not self.keys.get("client_key"):
            raise NotReady("TikTok client key missing")
        verifier = pysecrets.token_urlsafe(64)[:96]
        challenge = hashlib.sha256(verifier.encode()).hexdigest()  # TikTok desktop: hex, not base64url
        state = pysecrets.token_hex(8)
        got: dict = {}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                got.update({k: v[0] for k, v in q.items()})
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write("<h3>Shorts Growth Studio: TikTok connected. You can close this tab.</h3>".encode())

            def log_message(self, *a):
                pass

        try:  # the port registered in the TikTok developer portal (README); any free port as a fallback
            srv = http.server.HTTPServer(("127.0.0.1", 8899), H)
        except OSError:
            srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        redirect = f"http://127.0.0.1:{srv.server_port}/callback/"
        url = AUTH + "?" + urllib.parse.urlencode({
            "client_key": self.keys["client_key"], "response_type": "code", "scope": SCOPES,
            "redirect_uri": redirect, "state": state, "code_challenge": challenge,
            "code_challenge_method": "S256"})
        threading.Thread(target=lambda: webbrowser.open(url), daemon=True).start()
        srv.timeout = 5
        end = time.time() + 300
        while not got and time.time() < end:
            srv.handle_request()
        srv.server_close()
        if got.get("state") != state or not got.get("code"):
            raise PlatformError(f"TikTok sign-in cancelled: {got.get('error_description') or got.get('error') or 'timeout'}")
        tok = self._token_call(code=got["code"], grant_type="authorization_code", redirect_uri=redirect,
                               code_verifier=verifier)
        self.save_token(tok)
        return self.creator().get("creator_nickname", "TikTok")

    def access_token(self) -> str:
        tok = self.load_token()
        if not tok.get("refresh_token"):
            raise NotReady("TikTok not connected")
        if time.time() >= tok.get("expires_at", 0):
            tok = self._token_call(grant_type="refresh_token", refresh_token=tok["refresh_token"])
            self.save_token(tok)
        return tok["access_token"]

    def _post(self, path: str, body: dict) -> dict:
        import requests
        r = requests.post(f"{API}{path}", json=body, timeout=30, headers={
            "Authorization": f"Bearer {self.access_token()}", "Content-Type": "application/json; charset=UTF-8"})
        data = r.json() if r.content else {}
        err = (data.get("error") or {})
        if r.status_code != 200 or err.get("code") not in (None, "ok"):
            raise PlatformError(f"TikTok: {err.get('code') or r.status_code} {err.get('message', '')}".strip())
        return data.get("data") or {}

    def creator(self) -> dict:
        return self._post("/post/publish/creator_info/query/", {})

    # ------------------------------------------------------------ publish
    def publish(self, video: Path, meta: dict, publish_at: str = "") -> str:
        import requests
        info = self.creator()
        options = info.get("privacy_level_options") or ["SELF_ONLY"]
        privacy = self.ch.get("tiktok_privacy", "SELF_ONLY")
        if privacy not in options:
            privacy = "SELF_ONLY" if "SELF_ONLY" in options else options[0]
        size = video.stat().st_size
        chunk = size if size <= MAX_SINGLE else CHUNK
        count = 1 if chunk == size else size // chunk  # TikTok: the last chunk takes the remainder
        data = self._post("/post/publish/video/init/", {
            "post_info": {"title": self.caption(meta), "privacy_level": privacy,
                          "disable_comment": bool(info.get("comment_disabled")),
                          "video_cover_timestamp_ms": int(meta.get("cover_ms") or 1000),
                          "is_aigc": bool(self.ch.get("contains_synthetic_media", True))},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk,
                            "total_chunk_count": count}})
        url, pid = data["upload_url"], data["publish_id"]
        with video.open("rb") as f:
            for i in range(count):
                start = i * chunk
                end = size - 1 if i == count - 1 else start + chunk - 1
                f.seek(start)
                part = f.read(end - start + 1)
                r = requests.put(url, data=part, timeout=300, headers={
                    "Content-Type": "video/mp4", "Content-Length": str(len(part)),
                    "Content-Range": f"bytes {start}-{end}/{size}"})
                if r.status_code not in (200, 201, 206):
                    raise PlatformError(f"TikTok upload failed ({r.status_code})")
        return pid

    def status(self, remote_id: str) -> tuple[str, str]:
        data = self._post("/post/publish/status/fetch/", {"publish_id": remote_id})
        st = data.get("status", "")
        if st == "PUBLISH_COMPLETE":
            return LIVE, ""
        if st == "FAILED":
            return FAILED, data.get("fail_reason", "")
        return PROCESSING, st
