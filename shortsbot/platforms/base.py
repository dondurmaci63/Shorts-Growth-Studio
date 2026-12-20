"""Common interface of every publishing platform."""

from __future__ import annotations

import json
import time
from pathlib import Path

from .. import config


class PlatformError(RuntimeError):
    pass


class NotReady(PlatformError):
    """The platform is not set up (keys, sign-in or app review missing)."""


# Publication states shared by every platform.
QUEUED, UPLOADING, PROCESSING, LIVE, SCHEDULED, REJECTED, FAILED = (
    "queued", "uploading", "processing", "live", "scheduled", "rejected", "failed")


class Publisher:
    name = "base"
    max_title = 100
    max_caption = 2200
    max_tags = 30
    vertical_only = True

    def __init__(self, cfg: dict, ch: dict):
        self.cfg, self.ch = cfg, ch

    # ------------------------------------------------------------ tokens
    @property
    def token_path(self) -> Path:
        return config.channel_dir(self.ch["id"]) / f"{self.name}_token.json"

    def load_token(self) -> dict:
        try:
            return json.loads(self.token_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def save_token(self, data: dict) -> None:
        data = dict(data, saved_at=time.time())
        tmp = self.token_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(self.token_path)

    def disconnect(self) -> None:
        self.token_path.unlink(missing_ok=True)

    # ------------------------------------------------------------ API
    def missing(self) -> list[str]:
        """What the user still has to set up (empty = ready)."""
        return []

    def ready(self) -> bool:
        return not self.missing()

    def connect(self, code_or_token: str = "") -> str:
        """Sign in; returns the account name."""
        raise NotImplementedError

    def publish(self, video: Path, meta: dict, publish_at: str = "") -> str:
        """Upload one video. meta: title, description, tags, cover_ms. Returns the remote id."""
        raise NotImplementedError

    def status(self, remote_id: str) -> tuple[str, str]:
        """(state, detail) of an earlier publish."""
        return LIVE, ""

    def caption(self, meta: dict) -> str:
        """Title + description + hashtags squeezed into the platform's caption limit."""
        tags = " ".join("#" + t.replace(" ", "") for t in (meta.get("hashtags") or [])[: self.max_tags])
        text = (meta.get("title") or "").strip()
        body = (meta.get("caption") or meta.get("description") or "").strip()
        if body and body != text:
            text = f"{text}\n\n{body}" if text else body
        if tags and tags not in text:
            text = f"{text}\n\n{tags}"
        return text[: self.max_caption]
