"""Instagram Reels (Instagram API with Instagram Login, resumable upload of a local file).

Set-up the user does once (Meta's rules, not ours):
  1. The Instagram account must be Business or Creator.
  2. developers.facebook.com -> create an app (Business) -> add "Instagram" -> API setup with Instagram login.
  3. Add the account as a tester / generate an access token with instagram_business_basic and
     instagram_business_content_publish, and paste it in Settings -> Platforms.
  4. For accounts other than your own, Meta App Review must approve instagram_business_content_publish.
The token lasts 60 days; the app refreshes it automatically while it is in use.
"""

from __future__ import annotations

import time
from pathlib import Path

from .base import FAILED, LIVE, PROCESSING, NotReady, PlatformError, Publisher as Base

GRAPH = "https://graph.instagram.com"
VERSION = "v21.0"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload"


class Publisher(Base):
    name = "instagram"
    max_caption = 2200
    max_tags = 30

    def missing(self) -> list[str]:
        return [] if self.load_token().get("access_token") else ["instagram_login"]

    def _get(self, path: str, **params) -> dict:
        import requests
        r = requests.get(f"{GRAPH}/{path}", params=params, timeout=30)
        data = r.json() if r.content else {}
        if r.status_code != 200:
            raise PlatformError(f"Instagram: {(data.get('error') or {}).get('message') or r.status_code}")
        return data

    def connect(self, code_or_token: str = "") -> str:
        token = (code_or_token or "").strip()
        if not token:
            raise NotReady("paste an Instagram access token")
        me = self._get(f"{VERSION}/me", fields="user_id,username", access_token=token)
        app = (self.cfg.get("platforms") or {}).get("instagram") or {}
        expires = time.time() + 3600
        if app.get("app_secret"):  # short-lived token -> 60-day token
            try:
                long = self._get("access_token", grant_type="ig_exchange_token",
                                 client_secret=app["app_secret"], access_token=token)
                token, expires = long["access_token"], time.time() + int(long.get("expires_in", 5184000))
            except PlatformError:
                expires = time.time() + 5184000  # it was already a long-lived token
        else:
            expires = time.time() + 5184000
        self.save_token({"access_token": token, "user_id": str(me.get("user_id") or me.get("id")),
                         "username": me.get("username", ""), "expires_at": expires})
        return me.get("username", "Instagram")

    def _token(self) -> dict:
        tok = self.load_token()
        if not tok.get("access_token"):
            raise NotReady("Instagram not connected")
        # Refresh weekly (allowed once the token is a day old; it must not lapse past 60 days).
        if time.time() - tok.get("saved_at", 0) > 7 * 86400 and tok.get("expires_at", 0) > time.time():
            try:
                new = self._get("refresh_access_token", grant_type="ig_refresh_token",
                                access_token=tok["access_token"])
                tok.update(access_token=new["access_token"],
                           expires_at=time.time() + int(new.get("expires_in", 5184000)))
                self.save_token(tok)
            except PlatformError:
                pass
        return tok

    def publish(self, video: Path, meta: dict, publish_at: str = "") -> str:
        import requests
        tok = self._token()
        h = {"Authorization": f"OAuth {tok['access_token']}"}
        r = requests.post(f"{GRAPH}/{VERSION}/{tok['user_id']}/media", headers=h, timeout=60, data={
            "media_type": "REELS", "upload_type": "resumable", "caption": self.caption(meta),
            "share_to_feed": "true", "thumb_offset": int(meta.get("cover_ms") or 1000)})
        data = r.json() if r.content else {}
        if r.status_code != 200 or "id" not in data:
            raise PlatformError(f"Instagram: {(data.get('error') or {}).get('message') or r.status_code}")
        cid = data["id"]
        size = video.stat().st_size
        with video.open("rb") as f:
            up = requests.post(f"{RUPLOAD}/{VERSION}/{cid}", data=f, timeout=600,
                               headers=dict(h, offset="0", file_size=str(size)))
        if up.status_code != 200:
            raise PlatformError(f"Instagram upload failed ({up.status_code})")
        # Publishing waits until Instagram has processed the video (checked by status()).
        return f"container:{cid}"

    def status(self, remote_id: str) -> tuple[str, str]:
        import requests
        tok = self._token()
        if remote_id.startswith("container:"):
            cid = remote_id.split(":", 1)[1]
            data = self._get(f"{VERSION}/{cid}", fields="status_code,status", access_token=tok["access_token"])
            code = data.get("status_code", "")
            if code == "FINISHED":
                r = requests.post(f"{GRAPH}/{VERSION}/{tok['user_id']}/media_publish", timeout=60,
                                  headers={"Authorization": f"OAuth {tok['access_token']}"},
                                  data={"creation_id": cid})
                pub = r.json() if r.content else {}
                if r.status_code == 200 and pub.get("id"):
                    return LIVE, f"media:{pub['id']}"
                return FAILED, (pub.get("error") or {}).get("message", str(r.status_code))
            if code in ("ERROR", "EXPIRED"):
                return FAILED, data.get("status", code)
            return PROCESSING, code
        return LIVE, ""
