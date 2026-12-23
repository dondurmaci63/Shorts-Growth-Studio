"""Jobs YouTube leaves to the owner (logo, channel name, posts, polls), one after the other. No tkinter.

Every page is opened by channel id, so it works from the owner's account and from a manager's.
"""

from __future__ import annotations

import re
import time

from . import community, db, languages, profile, topics

STUDIO = "https://studio.youtube.com"
KINDS = ("logo", "name", "post", "poll")

_ENGLISH = {"kimya": "Chemistry", "biyoloji": "Biology", "tarih": "History", "teknoloji": "Technology",
            "bilim": "Science", "dünya": "World", "kanal": "Channel", "uzay": "Space", "doğa": "Nature",
            "psikoloji": "Psychology", "coğrafya": "Geography", "okyanus": "Ocean", "mitoloji": "Mythology",
            "fizik": "Physics", "matematik": "Math"}
# "Kimya", "kimyası", "Dünyası", "Kanalı"...
_NAME = re.compile(r"\b(" + "|".join(_ENGLISH) + r")(?:s?[ıi]|lar[ıi]?)?\b", re.I)


def channel_id(ch: dict, d) -> str:
    return (d.kv_get("profile") or {}).get("id") or (d.kv_get("channel") or {}).get("id") or ""


def studio(youtube_id: str, part: str) -> str:
    """The channel's customization page on YouTube Studio: images or details."""
    return f"{STUDIO}/channel/{youtube_id}/editing/{part}" if youtube_id else STUDIO


def english_name(title: str) -> str:
    """The channel name with its Turkish subject words in English, '' when nothing fits."""
    new = _NAME.sub(lambda m: _ENGLISH[m.group(1).lower()], title.replace("İ", "i"))
    return "" if new == title or languages.looks_turkish(new) else new


def items(cfg: dict) -> list[dict]:
    """What waits for the owner now, channel by channel."""
    out = []
    for ch in cfg["channels"]:
        d = db.for_channel(ch["id"])
        yid = channel_id(ch, d)
        if not yid:  # YouTube is not connected yet
            continue
        done, base = d.kv_get("todo_done") or {}, {"cid": ch["id"], "channel": ch["name"], "options": [], "image": ""}
        if "logo" not in done:
            out.append({**base, "kind": "logo", "id": 0, "text": "", "url": studio(yid, "images")})
        title = (d.kv_get("profile") or {}).get("title") or ch.get("youtube_title") or ""
        shown = topics.shown_name(ch, title)
        wrong = shown != title or ch.get("content_language") != "tr" and languages.looks_turkish(title)
        if title and wrong and done.get("name") != title:
            out.append({**base, "kind": "name", "id": 0, "text": shown if shown != title else english_name(title),
                        "title": title,
                        "url": studio(yid, "details")})
        if not community.ENABLED or community.kids(ch, d):
            continue
        for p in community.waiting(d):
            if community.needs_owner(ch, d, p) and p.get("error") != community._SENDING:
                out.append({**base, "kind": "poll" if p["kind"] == "poll" else "post", "id": p["id"],
                            "text": p["text"], "options": p["options"], "image": p["image"] or "",
                            "url": community.studio_url(ch, d)})
    return out


def finish(item: dict, done: bool) -> None:
    """The owner did it (done) or doesn't want to."""
    d = db.for_channel(item["cid"])
    if item["kind"] in ("post", "poll"):
        post = community.get(d, item["id"])
        if post and post["status"] == "ready":
            community.mark(d, item["id"], "done" if done else "skipped")
        return
    saved = d.kv_get("todo_done") or {}
    saved[item["kind"]] = item.get("title") or time.time()
    d.kv_set("todo_done", saved)
