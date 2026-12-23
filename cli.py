"""SG Studio headless mode (no window), e.g. for Task Scheduler.

    python cli.py channels                 list channels
    python cli.py auth     [channel]       connect YouTube for a channel
    python cli.py produce  [channel]       make + upload one short now
    python cli.py produce  [channel] --dry-run
                                           make a real short offline with a sample plan, a test tone and
                                           fake YouTube, in a temporary folder (nothing is uploaded or kept)
    python cli.py trends   [channel]       scan + analyse trends
    python cli.py stats    [channel]       refresh stats and comments
    python cli.py report   [channel]       write the daily report and update strategy
    python cli.py selftest                 quick offline check of the app's parts
    python cli.py run                      run the autopilot for all channels

[channel] is a channel id or name; the active channel is used when it is left out.
"""

import contextlib
import json
import logging
import shutil
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

import requests

from shortsbot import config, edit, lock, logsetup, stock
from shortsbot import engine as engine_mod


def pick_channel(cfg: dict, arg: str | None) -> dict:
    if not arg:
        return config.get_channel(cfg)
    for ch in cfg["channels"]:
        if arg in (ch["id"], ch["name"]):
            return ch
    sys.exit(f"Channel not found: {arg}")


class DryYouTube:
    """Stands in for YouTube in a dry run: writes what would have been sent to dry_run.jsonl."""

    def __init__(self, folder):
        self.log = folder / "dry_run.jsonl"

    def _write(self, **entry) -> None:
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    def _credentials(self):
        return None

    def channel_info(self) -> dict:
        return {"title": "Dry run", "thumbnail": "", "subscribers": 0, "description": ""}

    def branding(self) -> dict:
        return {"id": "dry", "title": "Dry run", "description": "", "keywords": "", "country": "", "language": "",
                "trailer": "", "made_for_kids": False, "banner": "", "subscribers": 0}

    def update_branding(self, **changes) -> None:
        self._write(branding=changes)

    def sections(self) -> list:
        return []

    def add_section(self, type, playlist_id=None) -> None:  # noqa: A002
        self._write(section=type, playlist=playlist_id)

    def post(self, text, image=None) -> str:
        self._write(post=text, image=image)
        return "dry"

    def set_banner(self, path) -> None:
        self._write(banner=str(path))

    def set_watermark(self, path) -> None:
        self._write(watermark=str(path))

    def set_made_for_kids(self, value) -> None:
        self._write(made_for_kids=bool(value))

    def search_similar(self, *_args, **_kw) -> list:
        return []

    def upload(self, path, title, description, tags, ycfg, on_progress=None) -> str:
        video_id = f"dry{int(time.time())}"
        self._write(upload=str(path), title=title, description=description, tags=tags,
                    publish_at=ycfg.get("publish_at"), id=video_id)
        return video_id

    def set_thumbnail(self, video_id, image) -> None:
        self._write(thumbnail=str(image), id=video_id)

    def post_comment(self, video_id, text) -> str:
        self._write(comment=text, id=video_id)
        return "dry"


SAMPLE_PLAN = {
    "topic": "What happens inside a phone battery", "angle": "inside view",
    "hook": "Your battery is moving right now.",
    "script": ("Your battery is moving right now. Tiny ions travel across it. Charging pushes them back. "
               "Heat makes them tired. That is why"),
    "hook_text": "INSIDE YOUR BATTERY", "title": "Inside a phone battery", "title_b": "Why batteries get tired",
    "description": "A look inside.", "hashtags": ["#shorts", "#tech"], "tags": ["battery"],
    "comment_question": "When do you charge?", "search_terms": ["phone charging", "battery closeup"],
}


class DryLLM:
    """Stands in for the AI: the sample plan, and an editor that agrees."""

    def __init__(self, cfg: dict):
        pass

    def ready(self) -> bool:
        return True

    def json(self, system, prompt, schema, *_args, **_kw) -> dict:
        if "verdict" in schema.get("properties", {}):
            return {"verdict": "ok", "score": 90, "issues": []}
        return json.loads(json.dumps(SAMPLE_PLAN))


def test_clip(ffmpeg: str, dest: Path, seconds: float, tone: bool = False) -> Path:
    """A moving test picture (or a test tone) made by ffmpeg."""
    source = ["sine=frequency=220"] if tone else ["testsrc2=size=540x960:rate=30"]
    codec = [] if tone else ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    done = edit.run([ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi", "-i", source[0], "-t", f"{seconds:.2f}",
                     *codec, str(dest)])
    if done.returncode:
        raise RuntimeError((done.stderr or "ffmpeg failed")[-300:])
    return dest


class DryMoneyPrinter:
    """Stands in for the video engine: a test tone as the voice, the given clips joined as footage."""

    started_by_us = False
    last_used = 0.0
    WORD = 0.4  # seconds per spoken word

    def __init__(self, ffmpeg: str, folder: Path):
        self.ffmpeg, self.folder = ffmpeg, folder

    def ensure_up(self) -> None:
        pass

    def stop_server(self) -> None:
        pass

    def narration(self, ch: dict, script: str, dest_dir: Path) -> tuple[Path, str]:
        words = script.split()

        def stamp(sec):
            return f"00:{int(sec) // 60:02}:{int(sec) % 60:02},{int(sec * 1000) % 1000:03}"

        srt = "".join(f"{n}\n{stamp(i * self.WORD)} --> {stamp(min(i + 4, len(words)) * self.WORD)}\n"
                      f"{' '.join(words[i:i + 4])}\n\n" for n, i in enumerate(range(0, len(words), 4), 1))
        audio = test_clip(self.ffmpeg, dest_dir / "narration.mp3", len(words) * self.WORD + 0.2, tone=True)
        return audio, srt

    def make_video(self, subject, script, terms, ch, source, max_minutes=30, materials=None, **_kw) -> dict:
        seconds = len(script.split()) * self.WORD + 1
        clips = materials or [str(test_clip(self.ffmpeg, self.folder / "footage.mp4", seconds))]
        listing, out = self.folder / "clips.txt", self.folder / "joined.mp4"
        listing.write_text("".join(f"file '{Path(c).as_posix()}'\n" for c in clips), encoding="utf-8")
        tone = test_clip(self.ffmpeg, self.folder / "tone.mp3", seconds, tone=True)
        done = edit.run([self.ffmpeg, "-y", "-loglevel", "error", "-stream_loop", "-1", "-f", "concat", "-safe", "0",
                         "-i", str(listing), "-i", str(tone), "-t", f"{seconds:.2f}", "-c:v", "libx264", "-preset",
                         "ultrafast", "-c:a", "aac", str(out)])
        if done.returncode:
            raise RuntimeError((done.stderr or "ffmpeg failed")[-300:])
        return {"videos": [str(out)]}

    def download(self, url: str, dest: Path) -> Path:
        shutil.copy2(url, dest)
        return dest


@contextlib.contextmanager
def dry_world(engine, folder: Path):
    """Everything outside the PC is faked (AI, voice, footage, YouTube); drawing and editing are real."""
    ffmpeg = edit.find_ffmpeg(engine.cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")

    def clips(_cfg, terms, *_args, **_kw):
        return [{"path": str(test_clip(ffmpeg, folder / f"clip{i}.mp4", 4)), "term": term, "source": "test",
                 "item": f"test{i}", "url": "", "author": "", "license": "test picture"}
                for i, term in enumerate(terms)]

    offline = requests.ConnectionError("dry run: no network")
    with mock.patch.object(engine_mod, "LLM", DryLLM), mock.patch.object(stock, "fetch_clips", clips), \
            mock.patch.object(requests.Session, "request", side_effect=offline):
        engine.mpt = DryMoneyPrinter(ffmpeg, folder)
        engine._yt = lambda c: DryYouTube(config.channel_dir(c["id"]))
        yield


def dry_run(cfg: dict, ch: dict) -> None:
    """produce, offline, with its own empty data folder: the owner's videos and numbers stay untouched."""
    home = Path(tempfile.mkdtemp(prefix="sgs_dry_"))
    config.USER_DIR, config.CHANNELS_DIR = home, home / "channels"
    config.BACKUP_DIR, config.CONFIG_PATH = home / "backups", home / "config.json"
    ch.update(review_before_publish=False, approve_first=0, stickers=False, music="none")
    cfg["media"]["elevenlabs_api_key"] = ""
    engine = engine_mod.Engine(cfg)
    with dry_world(engine, home / "work"):
        if not engine.run_job(ch["id"], "produce"):
            sys.exit(engine.status.get(ch["id"], "failed"))
    print("Dry run finished: nothing was uploaded. The video and dry_run.jsonl are in", config.channel_dir(ch["id"]))


def selftest() -> int:
    """Offline checks that need no keys: settings, database, planner, ffmpeg, the parts that do the maths."""
    from shortsbot import db, edit, originality, planner, policy, visuals
    cfg = config.load()
    results = []

    def step(name, fn):
        try:
            results.append((name, bool(fn()), ""))
        except Exception as e:  # noqa: BLE001
            results.append((name, False, str(e)[:200]))

    step("settings", lambda: cfg["config_version"] == config.VERSION and cfg["channels"])
    step("database", lambda: db.for_channel(config.get_channel(cfg)["id"]).one("SELECT 1 AS x")["x"] == 1)
    step("planner", lambda: isinstance(planner.plan(cfg), list))
    step("ffmpeg", lambda: edit.available(cfg))
    step("drawing", lambda: visuals.guess("what happens inside a phone battery", list(visuals.STYLES)) == "pixel")
    step("originality", lambda: originality.jaccard({1, 2}, {1, 2}) == 1.0)
    step("policy", lambda: policy.sensitive_kind("this pill cures cancer") == "health")
    for name, ok, err in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name}{'  ' + err if err else ''}")
    return 0 if all(ok for _, ok, _ in results) else 1


def main() -> None:
    logsetup.setup()
    logging.getLogger("shortsbot").addHandler(logging.StreamHandler())
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    cmd = args[0] if args else ""
    cfg = config.load()
    if cmd == "channels":
        for ch in cfg["channels"]:
            print(f"{ch['id']}  {ch['name']}  ({ch['content_language']}, {ch['niche']})")
        return
    if cmd == "selftest":
        sys.exit(selftest())
    if cmd == "auth":
        ch = pick_channel(cfg, args[1] if len(args) > 1 else None)
        print("Connected:", engine_mod.youtube_for(ch["id"]).connect()["title"])
        return
    if cmd not in ("produce", "trends", "stats", "report", "run"):
        print(__doc__)
        return
    if "--dry-run" in flags:
        if cmd != "produce":
            sys.exit("--dry-run only works with produce.")
        dry_run(cfg, pick_channel(cfg, args[1] if len(args) > 1 else None))
        return
    try:  # a second copy would upload twice
        lock.acquire(f"cli {cmd}")
    except lock.AlreadyRunning as e:
        sys.exit(f"SG Studio is already running: {e}")
    engine = engine_mod.Engine(cfg)
    if cmd == "run":
        engine.start()
        try:
            while True:
                time.sleep(3600)
        finally:
            engine.stop()
    ch = pick_channel(cfg, args[1] if len(args) > 1 else None)
    if not engine.run_job(ch["id"], cmd):
        sys.exit(engine.status.get(ch["id"], "failed"))


if __name__ == "__main__":
    main()
