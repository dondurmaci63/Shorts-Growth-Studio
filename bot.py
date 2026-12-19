"""English YouTube Shorts auto-upload bot.

Uses a running MoneyPrinterTurbo server to make a vertical (9:16) English
short, writes a title/description with MoneyPrinterTurbo's LLM, and uploads
it to YouTube with the official YouTube Data API v3.

Usage:
    python bot.py --auth        # one-time: sign in to your YouTube channel
    python bot.py --once        # make + upload one short right now
    python bot.py --dry-run     # make one short, do NOT upload
    python bot.py --loop        # run forever, upload at schedule.times
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
STATE_PATH = BASE_DIR / "state.json"
CLIENT_SECRET_PATH = BASE_DIR / "client_secret.json"
TOKEN_PATH = BASE_DIR / "token.json"
OUTPUT_DIR = BASE_DIR / "output"
LOG_PATH = BASE_DIR / "bot.log"

YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

SCRIPT_PROMPT = (
    "Write a script for a 30 to 45 second YouTube Short in English. "
    "Start with a strong one-sentence hook that makes people stop scrolling. "
    "Use short, simple, punchy sentences. Give surprising, accurate facts. "
    "End with a short question that makes viewers comment. "
    "Do not use emojis, hashtags, headings or stage directions."
)

log = logging.getLogger("shorts-bot")


# --------------------------------------------------------------------------
# config / state
# --------------------------------------------------------------------------
def load_config() -> dict:
    if not CONFIG_PATH.exists():
        sys.exit(
            "config.json not found. Copy config.example.json to config.json "
            "and edit it first."
        )
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def load_state() -> dict:
    if STATE_PATH.exists():
        with STATE_PATH.open(encoding="utf-8") as f:
            return json.load(f)
    return {"used_topics": [], "uploads": []}


def save_state(state: dict) -> None:
    tmp = STATE_PATH.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    tmp.replace(STATE_PATH)


# --------------------------------------------------------------------------
# MoneyPrinterTurbo client
# --------------------------------------------------------------------------
class MoneyPrinter:
    def __init__(self, cfg: dict):
        self.base = cfg["moneyprinter_url"].rstrip("/") + "/"
        self.headers = {}
        if cfg.get("moneyprinter_api_key"):
            self.headers["x-api-key"] = cfg["moneyprinter_api_key"]

    def _post(self, path: str, body: dict, timeout: int = 300) -> dict:
        r = requests.post(
            urljoin(self.base, path), json=body, headers=self.headers, timeout=timeout
        )
        if r.status_code >= 400:
            raise RuntimeError(f"POST {path} -> {r.status_code}: {r.text[:500]}")
        return r.json().get("data") or {}

    def _get(self, path: str) -> dict:
        r = requests.get(urljoin(self.base, path), headers=self.headers, timeout=60)
        if r.status_code >= 400:
            raise RuntimeError(f"GET {path} -> {r.status_code}: {r.text[:500]}")
        return r.json().get("data") or {}

    def check(self) -> None:
        try:
            requests.get(self.base, timeout=10)
        except requests.RequestException as e:
            raise RuntimeError(
                f"MoneyPrinterTurbo is not reachable at {self.base}. "
                f"Start it first (python main.py). Details: {e}"
            ) from e

    def generate_topics(self, niche: str, avoid: list[str]) -> list[str]:
        """Ask the LLM for fresh short-video topics (one per line)."""
        avoid_text = "; ".join(avoid[-40:])
        system = (
            "You are a YouTube Shorts strategist. Reply ONLY with a plain list of "
            "20 viral YouTube Shorts video topics in English, one topic per line, "
            "no numbering, no quotes, no extra text. Each topic is under 12 words."
        )
        data = self._post(
            "api/v1/scripts",
            {
                "video_subject": f"Viral YouTube Shorts topics about: {niche}",
                "video_language": "en-US",
                "paragraph_number": 1,
                "custom_system_prompt": system,
                "video_script_prompt": f"Do not repeat these topics: {avoid_text}"[:1900],
            },
        )
        text = data.get("video_script", "")
        topics = []
        for line in re.split(r"[\n\r]+", text):
            line = re.sub(r"^[\s\-\d\.\)\u2022]+", "", line).strip().strip('"')
            if 8 <= len(line) <= 120:
                topics.append(line)
        return topics

    def make_video(self, topic: str, vcfg: dict, max_minutes: int) -> dict:
        body = {
            "video_subject": topic,
            "video_language": "en-US",
            "video_aspect": "9:16",
            "video_concat_mode": "random",
            "video_count": 1,
            "video_source": vcfg.get("video_source", "pexels"),
            "video_clip_duration": vcfg.get("video_clip_duration", 3),
            "voice_name": vcfg.get("voice_name", "en-US-AndrewNeural-Male"),
            "voice_rate": vcfg.get("voice_rate", 1.1),
            "voice_volume": 1.0,
            "bgm_type": "random",
            "bgm_volume": vcfg.get("bgm_volume", 0.15),
            "subtitle_enabled": True,
            "subtitle_position": vcfg.get("subtitle_position", "center"),
            "font_name": vcfg.get("font_name", "BeVietnamPro-Bold.ttf"),
            "font_size": vcfg.get("font_size", 75),
            "text_fore_color": "#FFFFFF",
            "stroke_color": "#000000",
            "stroke_width": 2.0,
            "paragraph_number": vcfg.get("paragraph_number", 1),
            "video_script_prompt": vcfg.get("script_prompt", SCRIPT_PROMPT),
        }
        task_id = self._post("api/v1/videos", body)["task_id"]
        log.info("MoneyPrinterTurbo task started: %s", task_id)

        deadline = time.time() + max_minutes * 60
        last = -1
        while time.time() < deadline:
            time.sleep(10)
            task = self._get(f"api/v1/tasks/{task_id}")
            state, progress = task.get("state"), task.get("progress", 0)
            if progress != last:
                log.info("  progress %s%%", progress)
                last = progress
            if state == 1 and task.get("videos"):
                task["task_id"] = task_id
                return task
            if state == -1:
                raise RuntimeError(
                    f"Video generation failed at stage "
                    f"{task.get('failed_stage')}: {task.get('error')}"
                )
        raise RuntimeError(f"Video generation timed out after {max_minutes} min")

    def download(self, url: str, dest: Path) -> Path:
        full = url if url.startswith("http") else urljoin(self.base, url.lstrip("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(full, headers=self.headers, stream=True, timeout=300) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        return dest

    def social_metadata(self, topic: str, script: str) -> dict:
        try:
            return self._post(
                "api/v1/social-metadata",
                {
                    "video_subject": topic[:500],
                    "video_script": (script or "")[:8000],
                    "language": "English",
                    "platform": "youtube_shorts",
                },
            )
        except Exception as e:  # metadata is nice-to-have, never fatal
            log.warning("Social metadata failed, using fallback: %s", e)
            return {}


# --------------------------------------------------------------------------
# YouTube
# --------------------------------------------------------------------------
def youtube_client(interactive: bool = False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), YOUTUBE_SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError("Not signed in to YouTube. Run: python bot.py --auth")
        if not CLIENT_SECRET_PATH.exists():
            raise RuntimeError(
                "client_secret.json not found. Download it from Google Cloud "
                "Console (OAuth client, Desktop app) into this folder."
            )
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CLIENT_SECRET_PATH), YOUTUBE_SCOPES
        )
        creds = flow.run_local_server(port=0, prompt="consent")
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def clean_tag(tag: str) -> str:
    return re.sub(r"[^\w ]", "", tag.lstrip("#")).strip()


def build_metadata(topic: str, script: str, meta: dict, ycfg: dict) -> dict:
    title = (meta.get("title") or topic).strip()
    title = re.sub(r"[<>]", "", title)
    if "#shorts" not in title.lower():
        if len(title) + 8 <= 100:
            title = f"{title} #Shorts"
    title = title[:100]

    hashtags = [h for h in (meta.get("hashtags") or []) if isinstance(h, str)]
    if not any(h.lower() == "#shorts" for h in hashtags):
        hashtags.insert(0, "#shorts")
    hashtags = ["#" + clean_tag(h).replace(" ", "") for h in hashtags if clean_tag(h)]

    caption = (meta.get("caption") or "").strip()
    description = "\n\n".join(
        part for part in [caption, (script or "").strip(), " ".join(hashtags)] if part
    )
    description = re.sub(r"[<>]", "", description)[:4900]

    tags, total = [], 0
    for t in [clean_tag(h) for h in hashtags] + list(ycfg.get("extra_tags", [])):
        t = clean_tag(t)
        if t and t.lower() not in (x.lower() for x in tags) and total + len(t) < 450:
            tags.append(t)
            total += len(t) + 1
    return {"title": title, "description": description, "tags": tags}


def upload_to_youtube(video_path: Path, md: dict, ycfg: dict) -> str:
    from googleapiclient.http import MediaFileUpload

    yt = youtube_client()
    body = {
        "snippet": {
            "title": md["title"],
            "description": md["description"],
            "tags": md["tags"],
            "categoryId": str(ycfg.get("category_id", "27")),
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": ycfg.get("privacy_status", "public"),
            "selfDeclaredMadeForKids": bool(ycfg.get("made_for_kids", False)),
            "containsSyntheticMedia": bool(ycfg.get("contains_synthetic_media", True)),
        },
    }
    media = MediaFileUpload(
        str(video_path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True
    )
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    retries = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                log.info("  upload %d%%", int(status.progress() * 100))
        except Exception as e:  # transient network / 5xx errors
            status_code = getattr(getattr(e, "resp", None), "status", None)
            if status_code is not None and int(status_code) < 500:
                raise RuntimeError(f"YouTube refused the upload: {e}") from e
            retries += 1
            if retries > 5:
                raise
            wait = 2 ** retries
            log.warning("Upload error (%s), retrying in %ss", e, wait)
            time.sleep(wait)
    return response["id"]


# --------------------------------------------------------------------------
# pipeline
# --------------------------------------------------------------------------
def read_topics(cfg: dict) -> list[str]:
    path = BASE_DIR / cfg.get("topics_file", "topics.txt")
    if not path.exists():
        return []
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def next_topic(cfg: dict, state: dict, mp: MoneyPrinter) -> str:
    used = {t.lower() for t in state["used_topics"]}
    for t in read_topics(cfg):
        if t.lower() not in used:
            return t
    if not cfg.get("auto_generate_topics", True):
        raise RuntimeError("No unused topics left. Add more lines to topics.txt.")
    log.info("Topic list is empty, asking the LLM for new topics...")
    fresh = [t for t in mp.generate_topics(cfg["niche"], state["used_topics"])
             if t.lower() not in used]
    if not fresh:
        raise RuntimeError("Could not generate new topics. Add some to topics.txt.")
    path = BASE_DIR / cfg.get("topics_file", "topics.txt")
    with path.open("a", encoding="utf-8") as f:
        f.write("\n" + "\n".join(fresh) + "\n")
    return fresh[0]


def run_once(cfg: dict, dry_run: bool = False) -> None:
    state = load_state()
    mp = MoneyPrinter(cfg)
    mp.check()
    if not dry_run:
        youtube_client()  # fail fast if not signed in, before spending LLM/TTS

    topic = next_topic(cfg, state, mp)
    log.info("Topic: %s", topic)

    task = mp.make_video(topic, cfg.get("video", {}), int(cfg.get("max_generation_minutes", 30)))
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    video_path = mp.download(task["videos"][0], OUTPUT_DIR / f"{stamp}.mp4")
    log.info("Video saved: %s", video_path)

    script = task.get("script", "")
    md = build_metadata(topic, script, mp.social_metadata(topic, script), cfg.get("youtube", {}))
    log.info("Title: %s", md["title"])

    record = {"time": dt.datetime.now().isoformat(timespec="seconds"),
              "topic": topic, "file": str(video_path), "title": md["title"]}

    if dry_run:
        log.info("Dry run: not uploading.")
        (OUTPUT_DIR / f"{stamp}.json").write_text(
            json.dumps(md, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    video_id = upload_to_youtube(video_path, md, cfg.get("youtube", {}))
    record["youtube_id"] = video_id
    log.info("Uploaded: https://youtube.com/shorts/%s", video_id)

    state["used_topics"].append(topic)
    state["uploads"].append(record)
    save_state(state)
    if cfg.get("delete_video_after_upload"):
        video_path.unlink(missing_ok=True)


def next_run_time(times: list[str], now: dt.datetime) -> dt.datetime:
    candidates = []
    for t in times:
        h, m = (int(x) for x in t.split(":"))
        for day in (0, 1):
            c = (now + dt.timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
            if c > now:
                candidates.append(c)
    return min(candidates)


def run_loop(cfg: dict) -> None:
    times = cfg.get("schedule", {}).get("times") or ["12:00"]
    log.info("Loop mode. Daily upload times: %s", ", ".join(times))
    while True:
        nxt = next_run_time(times, dt.datetime.now())
        log.info("Next short at %s", nxt.strftime("%Y-%m-%d %H:%M"))
        while (remaining := (nxt - dt.datetime.now()).total_seconds()) > 0:
            time.sleep(min(remaining, 60))
        try:
            run_once(cfg)
        except Exception as e:
            log.exception("Run failed: %s", e)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_PATH, encoding="utf-8")],
    )
    p = argparse.ArgumentParser(description="English YouTube Shorts auto-upload bot")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--auth", action="store_true", help="sign in to YouTube once")
    g.add_argument("--once", action="store_true", help="make and upload one short")
    g.add_argument("--dry-run", action="store_true", help="make one short, no upload")
    g.add_argument("--loop", action="store_true", help="run forever on schedule")
    args = p.parse_args()

    if args.auth:
        youtube_client(interactive=True)
        log.info("YouTube sign-in saved to token.json")
        return
    cfg = load_config()
    try:
        if args.loop:
            run_loop(cfg)
        else:
            run_once(cfg, dry_run=args.dry_run)
    except RuntimeError as e:
        log.error("%s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
