"""YouTube Data API v3 + YouTube Analytics API."""

from __future__ import annotations

import datetime as dt
import logging
import re
import time
from pathlib import Path

from . import config

log = logging.getLogger("shortsbot")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
# What a status update must send back: a part that is left out is reset by YouTube.
STATUS_KEYS = ("privacyStatus", "selfDeclaredMadeForKids", "containsSyntheticMedia", "license", "embeddable",
               "publicStatsViewable")


class YouTubeError(RuntimeError):
    pass


ANALYTICS_LIBRARY = "https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com"


class PostsClosed(YouTubeError):
    """YouTube does not let this app publish community posts (yet)."""


class PostUnclear(YouTubeError):
    """The post was sent but no clear answer came back: it may be online, so it is never sent again."""


POSTS_URL = "https://youtube.googleapis.com/youtube/v3/posts"
POST_IMAGE_URL = "https://youtube.googleapis.com/upload/youtube/v3/posts/image"
# The channel settings YouTube lets an app write; one that is left out of an update is cleared.
BRANDING_KEYS = ("country", "defaultLanguage", "description", "keywords", "trackingAnalyticsAccountId",
                 "unsubscribedTrailer")
BRANDING_NAMES = {"language": "defaultLanguage", "trailer": "unsubscribedTrailer"}
BANNER_MAX, WATERMARK_MAX = 6 * 1024 * 1024, 1024 * 1024


def _image_type(path: Path, limit: int) -> str:
    kind = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(Path(path).suffix.lower())
    if not kind:
        raise YouTubeError("Only JPEG or PNG pictures can be sent to YouTube.")
    if Path(path).stat().st_size > limit:
        raise YouTubeError(f"Picture too large for YouTube (limit {limit // (1024 * 1024)} MB).")
    return kind


class AnalyticsDisabled(YouTubeError):
    """The YouTube Analytics API is not enabled in the user's Google Cloud project."""

    def __init__(self, url: str = ANALYTICS_LIBRARY):
        super().__init__("YouTube Analytics API is not enabled: " + url)
        self.url = url


def _analytics_call(request):
    """Run an Analytics request; turn 'API not enabled' into AnalyticsDisabled with the enable link."""
    from googleapiclient.errors import HttpError
    try:
        return request.execute()
    except HttpError as e:
        text = str(e)
        if "accessNotConfigured" in text or "has not been used in project" in text or "it is disabled" in text:
            m = re.search(r"https://console\.developers\.google\.com/apis/api/youtubeanalytics"
                          r"\.googleapis\.com/overview\?project=\d+", text)
            raise AnalyticsDisabled(m.group(0) if m else ANALYTICS_LIBRARY) from None
        raise


def _backoff(retries: int, err: Exception) -> int:
    retries += 1
    if retries > 5:
        raise YouTubeError(f"Upload failed after retries: {err}")
    wait = 2 ** retries
    log.warning("Upload hiccup (%s), retrying in %ss", err, wait)
    time.sleep(wait)
    return retries


def _reason(e) -> str:
    try:
        import json
        data = json.loads(e.content.decode())
        return data["error"]["errors"][0].get("reason") or data["error"]["message"]
    except Exception:
        return str(e)


def _iso_seconds(d: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def _expires_soon(creds, minutes: int = 10) -> bool:
    exp = getattr(creds, "expiry", None)
    return bool(exp) and exp - dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) < dt.timedelta(minutes=minutes)


class YouTube:
    """YouTube access for one channel (its own sign-in token)."""

    def __init__(self, token_path):
        self.token = token_path
        self.refresh_error = ""

    def _credentials(self, interactive: bool = False):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow

        cached = self.__dict__.get("_creds")
        if cached is not None and cached.valid and not _expires_soon(cached) and not interactive:
            return cached  # no disk read for every API call
        creds = None
        if self.token.exists():
            creds = Credentials.from_authorized_user_file(str(self.token), SCOPES)
            if not set(SCOPES).issubset(set(creds.scopes or [])):
                creds = None  # old token with fewer permissions: sign in again
        if creds and creds.refresh_token and (creds.expired or _expires_soon(creds)):
            # Refresh a few minutes early so a long upload never starts with a token about to die.
            try:
                creds.refresh(Request())
                self.token.write_text(creds.to_json(), encoding="utf-8")
                self.refresh_error = ""
            except Exception as e:
                self.refresh_error = str(e)
                if "invalid_grant" in str(e):
                    log.warning("YouTube sign-in expired or was revoked (%s). If the Google Cloud app is in "
                                "'Testing' mode, Google ends sign-ins after 7 days: set it to 'In production'.",
                                self.token.parent.name)
                creds = None
        if not creds or not creds.valid:
            if not interactive:
                raise YouTubeError("Not connected to YouTube. Click 'Connect YouTube'.")
            secret = config.find_client_secret()
            if not secret.exists():
                raise YouTubeError(
                    "client_secret.json not found. In Settings click 'client_secret.json seç' "
                    "and pick the file you downloaded from Google Cloud Console.")
            flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")
            self.token.write_text(creds.to_json(), encoding="utf-8")
        self._creds = creds
        return creds

    def is_connected(self) -> bool:
        try:
            self._credentials()
            return True
        except Exception:
            return False

    def connect(self) -> dict:
        self.__dict__.pop("_cid", None)  # another account may sign in
        self._credentials(interactive=True)
        return self.channel_info()

    def _service(self, name: str, version: str):
        """API clients are built once per thread (building one parses a large discovery file)."""
        import threading
        local = self.__dict__.setdefault("_local", threading.local())
        key = f"{name}_{version}"
        svc = getattr(local, key, None)
        creds = self._credentials()
        if svc is None or getattr(local, key + "_creds", None) is not creds.token:
            from googleapiclient.discovery import build
            svc = build(name, version, credentials=creds, cache_discovery=False)
            setattr(local, key, svc)
            setattr(local, key + "_creds", creds.token)
        return svc

    def _yt(self):
        return self._service("youtube", "v3")

    def _yta(self):
        return self._service("youtubeAnalytics", "v2")

    def update_video(self, video_id: str, title: str | None = None, description: str | None = None,
                     publish_at: str | None = None, privacy: str | None = None,
                     tags: list[str] | None = None) -> None:
        """Change title / description (A/B tests) or the planned publish time (50 units)."""
        yt = self._yt()
        cur = yt.videos().list(part="snippet,status", id=video_id).execute().get("items") or []
        if not cur:
            raise YouTubeError("video not found")
        item = cur[0]
        parts = []
        if title is not None or description is not None or tags is not None:
            sn = {k: item["snippet"][k] for k in ("title", "description", "categoryId", "tags",
                                                   "defaultLanguage", "defaultAudioLanguage")
                  if k in item["snippet"]}
            if title is not None:
                sn["title"] = title[:100]
            if description is not None:
                sn["description"] = description[:5000]
            if tags is not None:
                tg, total = [], 0
                for x in tags:  # YouTube allows about 500 characters of tags
                    x = str(x).strip().replace("<", "").replace(">", "")[:60]
                    if x and total + len(x) + 1 <= 480:
                        tg.append(x)
                        total += len(x) + 1
                sn["tags"] = tg
            item_body = {"id": video_id, "snippet": sn}
            parts.append("snippet")
        else:
            item_body = {"id": video_id}
        if publish_at is not None or privacy is not None:
            st = {k: v for k, v in item["status"].items()
                  if k in (*STATUS_KEYS, "publishAt")}
            if privacy:
                st["privacyStatus"] = privacy
                if privacy != "private":
                    st.pop("publishAt", None)
            if publish_at:
                st["privacyStatus"], st["publishAt"] = "private", publish_at
            item_body["status"] = st
            parts.append("status")
        yt.videos().update(part=",".join(parts), body=item_body).execute()

    def moderate(self, comment_ids: list[str], status: str = "heldForReview") -> None:
        """Hide comments for review (heldForReview) or reject them (50 units per call)."""
        for i in range(0, len(comment_ids), 50):
            self._yt().comments().setModerationStatus(
                id=",".join(comment_ids[i:i + 50]), moderationStatus=status).execute()

    # ------------------------------------------------------------ 1.5 account management
    def video_health(self, video_ids: list[str]) -> dict[str, dict]:
        """Problems YouTube shows on a video: rejected, blocked countries, age restriction (1 unit / 50)."""
        out: dict[str, dict] = {}
        yt = self._yt()
        for i in range(0, len(video_ids), 50):
            res = yt.videos().list(part="status,contentDetails", id=",".join(video_ids[i:i + 50])).execute()
            for item in res.get("items", []):
                st, cd = item.get("status", {}), item.get("contentDetails", {})
                rr = cd.get("regionRestriction", {})
                out[item["id"]] = {
                    "privacy": st.get("privacyStatus", ""), "publish_at": st.get("publishAt", ""),
                    "upload": st.get("uploadStatus", ""),
                    "rejected": st.get("rejectionReason") or st.get("failureReason") or "",
                    "blocked": rr.get("blocked") or [], "allowed": rr.get("allowed"),
                    "age": (cd.get("contentRating") or {}).get("ytRating") == "ytAgeRestricted",
                    "kids": st.get("madeForKids"),
                }
        return out

    def playlists(self) -> list[dict]:
        """The channel's own playlists (1 unit per 50)."""
        out, token = [], None
        while True:
            res = self._yt().playlists().list(part="snippet,contentDetails", mine=True, maxResults=50,
                                              pageToken=token).execute()
            for p in res.get("items", []):
                out.append({"id": p["id"], "title": p["snippet"]["title"],
                            "count": p.get("contentDetails", {}).get("itemCount", 0)})
            token = res.get("nextPageToken")
            if not token or len(out) >= 200:
                return out

    def create_playlist(self, title: str, description: str = "", privacy: str = "public",
                        language: str = "en") -> str:
        """New playlist (50 units)."""
        res = self._yt().playlists().insert(part="snippet,status", body={
            "snippet": {"title": title[:150], "description": description[:5000], "defaultLanguage": language},
            "status": {"privacyStatus": privacy}}).execute()
        return res["id"]

    def add_to_playlist(self, playlist_id: str, video_id: str) -> None:
        """Add a video to a playlist (50 units)."""
        self._yt().playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()

    def channel_info(self) -> dict:
        res = self._yt().channels().list(part="snippet,statistics", mine=True).execute()
        items = res.get("items") or []
        if not items:
            raise YouTubeError("This Google account has no YouTube channel.")
        c = items[0]
        s = c.get("statistics", {})
        thumbs = c["snippet"].get("thumbnails", {})
        thumb = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
        return {
            "id": c["id"],
            "title": c["snippet"]["title"],
            "subscribers": int(s.get("subscriberCount", 0)),
            "views": int(s.get("viewCount", 0)),
            "videos": int(s.get("videoCount", 0)),
            "thumbnail": thumb,
            "description": (c["snippet"].get("description") or "")[:600],
        }

    # ------------------------------------------------------------ channel profile
    def _my_channel(self, part: str) -> dict:
        items = self._yt().channels().list(part=part, mine=True).execute().get("items") or []
        if not items:
            raise YouTubeError("This Google account has no YouTube channel.")
        self._cid = items[0]["id"]
        return items[0]

    def _channel_id(self) -> str:
        return self.__dict__.get("_cid") or self._my_channel("id")["id"]

    def branding(self) -> dict:
        """What the channel page shows now (1 unit)."""
        c = self._my_channel("snippet,statistics,brandingSettings,status")
        sn, st = c.get("snippet", {}), c.get("status", {})
        brand = c.get("brandingSettings", {})
        ch = brand.get("channel", {})
        thumbs = sn.get("thumbnails", {})
        thumb = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
        handle = sn.get("customUrl", "")
        return {
            "id": c["id"], "title": sn.get("title", ""), "handle": handle,
            "url": "https://www.youtube.com/" + (handle if handle.startswith("@") else f"channel/{c['id']}"),
            "description": ch.get("description", ""), "keywords": ch.get("keywords", ""),
            "country": ch.get("country", ""), "language": ch.get("defaultLanguage", ""),
            "trailer": ch.get("unsubscribedTrailer", ""),
            "made_for_kids": bool(st.get("selfDeclaredMadeForKids", st.get("madeForKids", False))),
            "thumbnail": thumb, "banner": brand.get("image", {}).get("bannerExternalUrl", ""),
            "subscribers": int(c.get("statistics", {}).get("subscriberCount", 0)),
        }

    def update_branding(self, **changes) -> None:
        """Change channel settings (description, keywords, country, language, trailer): read, merge and
        send everything back, because a left out setting is cleared (50 units). "" clears one."""
        unknown = [k for k in changes if BRANDING_NAMES.get(k, k) not in BRANDING_KEYS]
        if unknown:
            raise YouTubeError("Unknown channel setting: " + ", ".join(unknown))
        c = self._my_channel("snippet,statistics,brandingSettings,status")
        cur = c.get("brandingSettings", {}).get("channel", {})
        merged = {k: cur[k] for k in BRANDING_KEYS if cur.get(k)}
        for key, value in changes.items():
            key = BRANDING_NAMES.get(key, key)
            if value:
                merged[key] = value
            else:
                merged.pop(key, None)
        self._yt().channels().update(part="brandingSettings", body={
            "id": c["id"], "brandingSettings": {"channel": merged}}).execute()

    def set_made_for_kids(self, value: bool) -> None:
        self._yt().channels().update(part="status", body={
            "id": self._channel_id(), "status": {"selfDeclaredMadeForKids": bool(value)}}).execute()

    def set_banner(self, path: Path) -> None:
        """Upload and set the banner (50 units)."""
        from googleapiclient.http import MediaFileUpload
        media = MediaFileUpload(str(path), mimetype=_image_type(path, BANNER_MAX))
        self._yt().channelBanners().insert(channelId=self._channel_id(), body={}, media_body=media).execute()

    def set_watermark(self, path: Path) -> None:
        """The small picture in the corner of every video, for its whole length (50 units)."""
        from googleapiclient.http import MediaFileUpload
        media = MediaFileUpload(str(path), mimetype=_image_type(path, WATERMARK_MAX))
        body = {"timing": {"type": "offsetFromStart", "offsetMs": "0", "durationMs": "86400000"}}
        self._yt().watermarks().set(channelId=self._channel_id(), body=body, media_body=media).execute()

    def sections(self) -> list[dict]:
        """The rows of the channel's home page (1 unit)."""
        res = self._yt().channelSections().list(part="snippet,contentDetails", mine=True).execute()
        return [{"id": s.get("id", ""), "type": s.get("snippet", {}).get("type", ""),
                 "title": s.get("snippet", {}).get("title", ""),
                 "playlists": s.get("contentDetails", {}).get("playlists") or []} for s in res.get("items", [])]

    def add_section(self, type: str, playlist_id: str | None = None) -> None:  # noqa: A002
        body: dict = {"snippet": {"type": type}}
        if playlist_id:
            body["contentDetails"] = {"playlists": [playlist_id]}
        part = "snippet,contentDetails" if playlist_id else "snippet"
        self._yt().channelSections().insert(part=part, body=body).execute()

    # --------------------------------------------------------------- posts
    def _post_request(self, url: str, **kw):
        """One call of the posts API (no discovery document for it). Raises what the answer means."""
        import requests
        try:
            token = self._credentials().token
        except YouTubeError:
            raise
        except Exception as e:  # noqa: BLE001 - nothing was sent yet
            raise YouTubeError(f"Sign-in: {e.__class__.__name__}") from None
        headers = {"Authorization": f"Bearer {token}", **kw.pop("headers", {})}
        try:
            r = requests.post(url, headers=headers, timeout=60, **kw)
        except requests.ConnectTimeout as e:  # nothing was sent
            raise YouTubeError(f"Network: {e.__class__.__name__}") from None
        except requests.RequestException as e:
            raise PostUnclear(f"Network: {e.__class__.__name__}") from None
        if r.status_code >= 500:
            raise PostUnclear(f"YouTube posts: HTTP {r.status_code}")
        if r.status_code >= 400:
            try:
                err = r.json()["error"]
                reason = (err.get("errors") or [{}])[0].get("reason") or err.get("status") or ""
            except (ValueError, KeyError, TypeError, AttributeError):
                reason = ""
            text = f"YouTube posts: HTTP {r.status_code} {reason}".strip()
            if r.status_code == 401:
                raise YouTubeError(text)
            raise PostsClosed(text)  # a closed API may also answer "limit reached"; uploads must go on
        try:
            return r.json()
        except ValueError:
            raise PostUnclear("YouTube posts: unreadable answer") from None

    def post(self, text: str, image: Path | None = None) -> str:
        """Publish a community post now; YouTube has no scheduling and no polls for apps."""
        try:  # everything up to the final call is safe to try again
            cid = self._channel_id()
            data = Path(image).read_bytes() if image else b""
        except YouTubeError:
            raise
        except Exception as e:  # noqa: BLE001
            raise YouTubeError(f"Post not sent: {_reason(e) if hasattr(e, 'resp') else e}") from None
        body: dict = {"snippet": {"channelId": cid, "textDisplay": text}}
        part = "snippet"
        if image:
            kind = _image_type(image, BANNER_MAX)
            try:
                token = self._post_request(POST_IMAGE_URL, params={"channelId": cid}, data=data,
                                           headers={"Content-Type": kind})["imageUploadToken"]
            except (PostUnclear, KeyError) as e:  # the picture alone shows nothing: safe to try again
                raise YouTubeError(f"Picture upload failed: {e}") from None
            body["attachments"] = {"imageAttachments": [{"uploadToken": token}]}
            part = "snippet,attachments"
        return self._post_request(POSTS_URL, params={"part": part}, json=body).get("id", "")

    def set_thumbnail(self, video_id: str, image: Path) -> None:
        """Custom thumbnail (50 quota units). Needs a phone-verified channel."""
        from googleapiclient.http import MediaFileUpload
        self._yt().thumbnails().set(videoId=video_id,
                                    media_body=MediaFileUpload(str(image), mimetype="image/jpeg")).execute()

    # --------------------------------------------------------------- community
    def post_comment(self, video_id: str, text: str) -> str:
        """Write a top-level comment as the channel (50 quota units). YouTube's API can't pin it."""
        res = self._yt().commentThreads().insert(part="snippet", body={"snippet": {
            "videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": text[:9000]}}}}).execute()
        return res.get("id", "")

    def reply_comment(self, parent_id: str, text: str) -> str:
        """Reply to a viewer's comment as the channel (50 quota units)."""
        res = self._yt().comments().insert(part="snippet", body={"snippet": {
            "parentId": parent_id, "textOriginal": text[:9000]}}).execute()
        return res.get("id", "")

    def shorts_views(self, days: int = 90) -> dict:
        """Views of the channel's Shorts (and of everything) over the last N days, for the YPP gauge."""
        start = (dt.date.today() - dt.timedelta(days=days)).isoformat()
        end = dt.date.today().isoformat()
        yta = self._yta()
        total = _analytics_call(yta.reports().query(ids="channel==MINE", startDate=start, endDate=end,
                                                    metrics="views"))
        all_views = int(((total.get("rows") or [[0]])[0] or [0])[0])
        shorts = None
        try:
            res = yta.reports().query(ids="channel==MINE", startDate=start, endDate=end,
                                      metrics="views", dimensions="creatorContentType").execute()
            for row in res.get("rows") or []:
                if str(row[0]).upper() == "SHORTS":
                    shorts = int(row[1])
        except Exception as e:  # older accounts/regions may not support the dimension
            log.info("Shorts-only views not available: %s", e)
        return {"all": all_views, "shorts": all_views if shorts is None else shorts}

    def search_similar(self, query: str, region: str, language: str, category_id: str = "",
                       days: int = 30, limit: int = 10) -> list[dict]:
        """Successful recent Shorts about a topic (1 search + 1 unit)."""
        cat = {"videoCategoryId": str(category_id)} if category_id else {}
        since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        yt = self._yt()
        res = yt.search().list(part="id", q=query + " #shorts", type="video", videoDuration="short",
                               order="viewCount", publishedAfter=since, regionCode=region,
                               relevanceLanguage=language, maxResults=limit, **cat).execute()
        ids = [i["id"]["videoId"] for i in res.get("items", []) if i.get("id", {}).get("videoId")]
        if not ids:
            return []
        res = yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute()
        out = []
        for item in res.get("items", []):
            sn, st = item["snippet"], item.get("statistics", {})
            out.append({"title": sn.get("title", ""), "views": int(st.get("viewCount", 0)),
                        "likes": int(st.get("likeCount", 0)),
                        "tags": ",".join((sn.get("tags") or [])[:12])})
        out.sort(key=lambda r: r["views"], reverse=True)
        return out

    # ------------------------------------------------------------------ upload
    def upload(self, video_path: Path, title: str, description: str, tags: list[str], ycfg: dict,
               on_progress=None) -> str:
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": str(ycfg.get("category_id", "27")),
                "defaultLanguage": ycfg.get("content_language", "en"),
                "defaultAudioLanguage": ycfg.get("content_language", "en"),
            },
            "status": {
                "privacyStatus": ycfg.get("privacy_status", "public"),
                "selfDeclaredMadeForKids": bool(ycfg.get("made_for_kids", False)),
                "containsSyntheticMedia": bool(ycfg.get("contains_synthetic_media", True)),
                "embeddable": True,
                "publicStatsViewable": True,
                "license": "youtube",
            },
        }
        if ycfg.get("publish_at") and ycfg.get("privacy_status", "public") == "public":
            # Uploaded as private now, YouTube makes it public at the planned time (PC can be off).
            body["status"]["privacyStatus"] = "private"
            body["status"]["publishAt"] = ycfg["publish_at"]
        media = MediaFileUpload(str(video_path), mimetype="video/mp4",
                                chunksize=8 * 1024 * 1024, resumable=True)
        request = self._yt().videos().insert(part="snippet,status", body=body, media_body=media)
        response, retries = None, 0
        while response is None:
            try:
                status, response = request.next_chunk()
                if status and on_progress:
                    on_progress(int(status.progress() * 100))
            except HttpError as e:
                if e.resp.status < 500:
                    raise YouTubeError(f"YouTube refused the upload: {_reason(e)}") from e
                retries = _backoff(retries, e)
            except (ConnectionError, TimeoutError, OSError) as e:
                retries = _backoff(retries, e)
        return response["id"]

    # --------------------------------------------------------------- my stats
    def video_stats(self, video_ids: list[str]) -> dict[str, dict]:
        out: dict[str, dict] = {}
        yt = self._yt()
        for i in range(0, len(video_ids), 50):
            chunk = video_ids[i:i + 50]
            res = yt.videos().list(part="statistics,status", id=",".join(chunk)).execute()
            for item in res.get("items", []):
                s = item.get("statistics", {})
                out[item["id"]] = {
                    "views": int(s.get("viewCount", 0)),
                    "likes": int(s.get("likeCount", 0)),
                    "comments": int(s.get("commentCount", 0)),
                    "privacy": item.get("status", {}).get("privacyStatus"),
                    "publish_at": item.get("status", {}).get("publishAt", ""),
                }
        return out

    def analytics_per_video(self, video_ids: list[str], since: dt.date) -> dict[str, dict]:
        """Watch time metrics from the YouTube Analytics API (may lag ~2 days)."""
        if not video_ids:
            return {}
        out: dict[str, dict] = {}
        yta = self._yta()
        for i in range(0, len(video_ids), 200):
            chunk = video_ids[i:i + 200]
            res = yta.reports().query(
                ids="channel==MINE",
                startDate=since.isoformat(),
                endDate=dt.date.today().isoformat(),
                metrics="views,averageViewDuration,averageViewPercentage,subscribersGained",
                dimensions="video",
                filters="video==" + ",".join(chunk),
                sort="-views",
                maxResults=200,
            )
            res = _analytics_call(res)
            cols = [h["name"] for h in res.get("columnHeaders", [])]
            for row in res.get("rows", []) or []:
                d = dict(zip(cols, row))
                out[d["video"]] = {
                    "avg_view_duration": float(d.get("averageViewDuration", 0)),
                    "avg_view_pct": float(d.get("averageViewPercentage", 0)),
                    "subs_gained": int(d.get("subscribersGained", 0)),
                }
        return out

    def _threads(self, video_id: str, max_results: int, order: str) -> list[dict]:
        """One page of top-level comments (1 unit)."""
        from googleapiclient.errors import HttpError
        try:
            res = self._yt().commentThreads().list(
                part="snippet", videoId=video_id, maxResults=max_results,
                order=order, textFormat="plainText").execute()
        except HttpError as e:
            if e.resp.status in (403, 404):  # comments disabled / video gone
                return []
            raise
        out = []
        for item in res.get("items", []):
            top = item["snippet"]["topLevelComment"]
            s = top["snippet"]
            out.append({
                "comment_id": top["id"],
                "author": s.get("authorDisplayName", ""),
                "text": s.get("textDisplay", "")[:1000],
                "likes": int(s.get("likeCount", 0)),
                "published_at": s.get("publishedAt", ""),
            })
        return out

    def comments(self, video_id: str, max_results: int = 50) -> list[dict]:
        return self._threads(video_id, max_results, "relevance")

    def new_comments(self, video_id: str, known_ids) -> list[dict]:
        """Comments not seen yet, newest first: stops at the first known id or the end of the page (100)."""
        known, out = set(known_ids), []
        for c in self._threads(video_id, 100, "time"):
            if c["comment_id"] in known:
                break
            out.append(c)
        return out

    # ----------------------------------------------------------------- trends
    def search_channels(self, query: str, region: str, language: str = "en", category_id: str = "",
                        days: int = 14) -> list[str]:
        """Channels whose recent Shorts about this subject did well (1 of the 100 daily searches)."""
        cat = {"videoCategoryId": str(category_id)} if category_id else {}
        since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        res = self._yt().search().list(
            part="snippet", q=query + " #shorts", type="video", videoDuration="short", order="viewCount",
            publishedAfter=since, regionCode=region, relevanceLanguage=language, maxResults=50, **cat).execute()
        return list(dict.fromkeys(i["snippet"]["channelId"] for i in res.get("items", [])
                                  if i.get("snippet", {}).get("channelId")))

    def channels_by_id(self, ids: list[str]) -> list[dict]:
        """Name, size and upload list of channels (1 unit per 50)."""
        out = []
        for i in range(0, len(ids), 50):
            res = self._yt().channels().list(part="snippet,statistics,contentDetails", maxResults=50,
                                             id=",".join(ids[i:i + 50])).execute()
            for c in res.get("items", []):
                uploads = c.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", "")
                if uploads:
                    out.append({"id": c["id"], "title": c["snippet"]["title"], "uploads": uploads,
                                "subscribers": int(c.get("statistics", {}).get("subscriberCount", 0))})
        return out

    def upload_ids(self, playlist_id: str, n: int = 20) -> list[str]:
        """Ids of a channel's latest uploads (1 unit)."""
        res = self._yt().playlistItems().list(part="contentDetails", playlistId=playlist_id,
                                              maxResults=min(50, n)).execute()
        return [i["contentDetails"]["videoId"] for i in res.get("items") or []]

    def videos_public(self, ids: list[str]) -> dict[str, dict]:
        """Public numbers of any videos (1 unit per 50)."""
        out = {}
        for i in range(0, len(ids), 50):
            res = self._yt().videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()
            for v in res.get("items", []):
                sn, st = v["snippet"], v.get("statistics", {})
                out[v["id"]] = {"youtube_id": v["id"], "title": sn.get("title", ""),
                                "published_at": sn.get("publishedAt", ""), "category": str(sn.get("categoryId", "")),
                                "seconds": _iso_seconds(v.get("contentDetails", {}).get("duration", "")),
                                "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                                "comments": int(st.get("commentCount", 0)), "tags": ",".join((sn.get("tags") or [])[:15])}
        return out

    # ----------------------------------------------------------- finished numbers
    def daily_views(self, days: int = 60) -> dict[str, int]:
        """Views of the whole channel per day as YouTube Analytics counts them (the last days are not final)."""
        today = dt.date.today()
        res = _analytics_call(self._yta().reports().query(
            ids="channel==MINE", startDate=(today - dt.timedelta(days=days)).isoformat(), endDate=today.isoformat(),
            metrics="views", dimensions="day", sort="day"))
        return {str(r[0]): int(r[1]) for r in res.get("rows") or []}

    def retention_curve(self, video_id: str, since: dt.date) -> list[tuple[float, float]]:
        """How many viewers are still there at each point of a video: [(share of the length, share of viewers)]."""
        res = _analytics_call(self._yta().reports().query(
            ids="channel==MINE", startDate=since.isoformat(), endDate=dt.date.today().isoformat(),
            metrics="audienceWatchRatio", dimensions="elapsedVideoTimeRatio", filters=f"video=={video_id}"))
        return [(float(r[0]), float(r[1])) for r in res.get("rows") or []]
