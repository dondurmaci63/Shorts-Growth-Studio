"""YouTube as a publishing plugin (Shorts and long videos use the same upload)."""

from __future__ import annotations

from pathlib import Path

from .. import config
from .base import LIVE, SCHEDULED, Publisher as Base


class Publisher(Base):
    name = "youtube"
    max_title = 100
    max_caption = 5000
    vertical_only = False

    def _yt(self):
        from ..youtube import YouTube
        return YouTube(config.channel_dir(self.ch["id"]) / "token.json")

    def missing(self) -> list[str]:
        return [] if self._yt().is_connected() else ["youtube_login"]

    def connect(self, code_or_token: str = "") -> str:
        return self._yt().connect().get("title", "YouTube")

    def publish(self, video: Path, meta: dict, publish_at: str = "") -> str:
        ycfg = dict(self.ch, publish_at=publish_at)
        if meta.get("privacy"):
            ycfg["privacy_status"] = meta["privacy"]
        return self._yt().upload(video, meta["title"][: self.max_title], meta.get("description", ""),
                                 meta.get("tags") or [], ycfg)

    def status(self, remote_id: str) -> tuple[str, str]:
        st = self._yt().video_status([remote_id]).get(remote_id) or {}
        if st.get("state") == "scheduled":
            return SCHEDULED, st.get("publish_at", "")
        return LIVE, st.get("state", "")
