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


class YouTubeError(RuntimeError):
    pass


ANALYTICS_LIBRARY = "https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com"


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


def _parse_dt(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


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

    # ------------------------------------------------------------ 1.4 helpers
    def video_status(self, video_ids: list[str]) -> dict[str, dict]:
        """Privacy and processing state: private / scheduled / public / unlisted (+ publish time)."""
        out: dict[str, dict] = {}
        yt = self._yt()
        for i in range(0, len(video_ids), 50):
            res = yt.videos().list(part="status", id=",".join(video_ids[i:i + 50])).execute()
            for item in res.get("items", []):
                st = item.get("status", {})
                priv = st.get("privacyStatus", "")
                state = "scheduled" if priv == "private" and st.get("publishAt") else priv
                out[item["id"]] = {"state": state, "publish_at": st.get("publishAt", ""),
                                   "upload": st.get("uploadStatus", ""),
                                   "rejected": st.get("rejectionReason") or st.get("failureReason") or ""}
        return out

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
                  if k in ("privacyStatus", "publishAt", "selfDeclaredMadeForKids", "containsSyntheticMedia")}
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

    def create_playlist(self, title: str, description: str = "", privacy: str = "public") -> str:
        """New playlist (50 units)."""
        res = self._yt().playlists().insert(part="snippet,status", body={
            "snippet": {"title": title[:150], "description": description[:5000]},
            "status": {"privacyStatus": privacy}}).execute()
        return res["id"]

    def add_to_playlist(self, playlist_id: str, video_id: str) -> None:
        """Add a video to a playlist (50 units)."""
        self._yt().playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()

    def branding(self) -> dict:
        """The channel's description, keywords and banner (1 unit)."""
        items = self._yt().channels().list(part="brandingSettings,snippet", mine=True).execute().get("items") or []
        if not items:
            raise YouTubeError("This Google account has no YouTube channel.")
        c = items[0]
        bs = c.get("brandingSettings", {})
        return {"id": c["id"], "title": c["snippet"]["title"],
                "description": bs.get("channel", {}).get("description", c["snippet"].get("description", "")),
                "keywords": bs.get("channel", {}).get("keywords", ""),
                "banner": bs.get("image", {}).get("bannerExternalUrl", ""), "raw": bs}

    def update_branding(self, description: str | None = None, keywords: str | None = None,
                        banner_url: str | None = None) -> None:
        """Change the channel description / keywords / banner; the other channel settings stay (50 units)."""
        cur = self.branding()
        channel = dict(cur["raw"].get("channel", {}))
        if description is not None:
            channel["description"] = description[:1000]
        if keywords is not None:
            channel["keywords"] = keywords[:500]
        body = {"id": cur["id"], "brandingSettings": {"channel": channel}}
        if banner_url:
            body["brandingSettings"]["image"] = {"bannerExternalUrl": banner_url}
        self._yt().channels().update(part="brandingSettings", body=body).execute()

    def upload_banner(self, image: Path) -> str:
        """Upload a banner picture (16:9, min 2048x1152, max 6 MB) and put it on the channel (100 units)."""
        from googleapiclient.http import MediaFileUpload
        mime = "image/png" if str(image).lower().endswith(".png") else "image/jpeg"
        res = self._yt().channelBanners().insert(media_body=MediaFileUpload(str(image), mimetype=mime)).execute()
        url = res.get("url", "")
        if not url:
            raise YouTubeError("YouTube did not accept the banner")
        self.update_branding(banner_url=url)
        return url

    def public_channels(self, refs: list[str]) -> list[dict]:
        """Public numbers of other channels (ids 'UC…' or '@handles'), 1 unit each."""
        out = []
        yt = self._yt()
        for ref in refs:
            ref = ref.strip()
            if not ref:
                continue
            kw = {"forHandle": ref} if ref.startswith("@") else {"id": ref}
            items = yt.channels().list(part="snippet,statistics,contentDetails", **kw).execute().get("items") or []
            for c in items:
                s = c.get("statistics", {})
                out.append({"id": c["id"], "ref": ref, "title": c["snippet"]["title"],
                            "subscribers": int(s.get("subscriberCount", 0)), "views": int(s.get("viewCount", 0)),
                            "videos": int(s.get("videoCount", 0)),
                            "uploads": c.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", "")})
        return out

    def recent_uploads(self, playlist_id: str, n: int = 10) -> list[dict]:
        """Latest public videos of a channel with their numbers (2 units)."""
        yt = self._yt()
        items = yt.playlistItems().list(part="contentDetails", playlistId=playlist_id,
                                        maxResults=min(50, n)).execute().get("items") or []
        ids = [i["contentDetails"]["videoId"] for i in items]
        if not ids:
            return []
        res = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()
        out = []
        for v in res.get("items", []):
            s = v.get("statistics", {})
            out.append({"youtube_id": v["id"], "title": v["snippet"]["title"],
                        "published_at": v["snippet"].get("publishedAt", ""),
                        "seconds": _iso_seconds(v.get("contentDetails", {}).get("duration", "")),
                        "views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                        "comments": int(s.get("commentCount", 0))})
        return out

    def captions_upload(self, video_id: str, srt_path: Path, language: str) -> None:
        """Upload subtitles (400 units) so long videos get searchable captions."""
        from googleapiclient.http import MediaFileUpload
        self._yt().captions().insert(part="snippet", body={"snippet": {
            "videoId": video_id, "language": language, "name": "", "isDraft": False}},
            media_body=MediaFileUpload(str(srt_path), mimetype="application/octet-stream")).execute()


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
        """Successful recent Shorts about a topic (101 quota units)."""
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


    def comments(self, video_id: str, max_results: int = 50) -> list[dict]:
        from googleapiclient.errors import HttpError
        try:
            res = self._yt().commentThreads().list(
                part="snippet", videoId=video_id, maxResults=max_results,
                order="relevance", textFormat="plainText").execute()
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


    # ----------------------------------------------------------------- trends
    def trending_shorts(self, queries: list[str], region: str, language: str = "en",
                        hours: int = 72, per_query: int = 25, category_id: str = "") -> list[dict]:
        """Find fast-growing recent Shorts in the channel's own YouTube category.

        Costs ~100 quota units per query. With category_id, only videos of that
        category are kept, so a tech channel never sees music or gaming trends."""
        cat = {"videoCategoryId": str(category_id)} if category_id else {}
        yt = self._yt()
        now = dt.datetime.now(dt.timezone.utc)
        since = (now - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
        found: dict[str, str] = {}
        for q in queries:
            res = yt.search().list(
                part="id", q=q + " #shorts", type="video", videoDuration="short",
                order="viewCount", publishedAfter=since, regionCode=region,
                relevanceLanguage=language, maxResults=per_query, **cat).execute()
            for item in res.get("items", []):
                vid = item.get("id", {}).get("videoId")
                if vid and vid not in found:
                    found[vid] = q
        # Also YouTube's own "most popular" chart (1 unit) for broad signals.
        try:
            res = yt.videos().list(part="id", chart="mostPopular", regionCode=region,
                                   maxResults=50, **cat).execute()
            for item in res.get("items", []):
                found.setdefault(item["id"], "(most popular)")
        except Exception as e:
            log.warning("mostPopular chart failed: %s", e)

        results = []
        ids = list(found)
        for i in range(0, len(ids), 50):
            res = yt.videos().list(part="snippet,statistics,contentDetails",
                                   id=",".join(ids[i:i + 50])).execute()
            for item in res.get("items", []):
                if _iso_seconds(item.get("contentDetails", {}).get("duration")) > 180:
                    continue  # not a Short
                sn, st = item["snippet"], item.get("statistics", {})
                if category_id and str(sn.get("categoryId", "")) != str(category_id):
                    continue  # another category: not relevant for this channel
                published = _parse_dt(sn["publishedAt"])
                age = max((now - published).total_seconds() / 3600, 1.0)
                views = int(st.get("viewCount", 0))
                results.append({
                    "youtube_id": item["id"],
                    "title": sn.get("title", ""),
                    "channel": sn.get("channelTitle", ""),
                    "query": found[item["id"]],
                    "views": views,
                    "likes": int(st.get("likeCount", 0)),
                    "comments": int(st.get("commentCount", 0)),
                    "published_at": sn["publishedAt"],
                    "age_hours": round(age, 1),
                    "views_per_hour": round(views / age, 1),
                    "tags": ",".join((sn.get("tags") or [])[:15]),
                })
        results.sort(key=lambda r: r["views_per_hour"], reverse=True)
        return results
    