"""SG Studio headless mode (no window), e.g. for a server, Docker or Task Scheduler.

    python cli.py channels                 list channels
    python cli.py auth     [channel]       connect YouTube for a channel
    python cli.py produce  [channel]       make + upload one short now
    python cli.py produce  [channel] --dry-run
                                           make a short with fake YouTube (nothing is uploaded; see dry_run.jsonl)
    python cli.py longform [channel]       make a long video (+ teaser and clips)
    python cli.py clips <file> [channel]   cut Shorts from a long video file (they wait for approval)
    python cli.py trends   [channel]       scan + analyse trends
    python cli.py stats    [channel]       refresh stats and comments
    python cli.py report   [channel]       write the daily report and update strategy
    python cli.py check                    validate the settings (config.json)
    python cli.py selftest                 quick offline check of the app's parts
    python cli.py run                      run the autopilot (and the web panel if it is on) for all channels

[channel] is a channel id or name; the active channel is used when it is left out.
"""

import logging
import os
import sys
import time

from shortsbot import config, lock, logsetup, schema


def pick_channel(cfg: dict, arg: str | None) -> dict:
    if not arg:
        return config.get_channel(cfg)
    for ch in cfg["channels"]:
        if arg in (ch["id"], ch["name"]):
            return ch
    sys.exit(f"Channel not found: {arg}")


def docker_env(cfg: dict) -> None:
    """Settings that come from the container (docker-compose.yml), saved so the panel shows them."""
    if not os.environ.get("SGS_DOCKER"):
        return
    m = cfg["moneyprinter"]
    m["url"] = os.environ.get("SGS_MPT_URL", m["url"])
    m["folder"] = os.environ.get("SGS_MPT_FOLDER", m.get("folder", ""))
    m["auto_start"] = False  # the engine is its own container
    m["idle_stop_minutes"] = 0
    cfg["web"]["enabled"] = True
    cfg["web"]["lan"] = True  # inside the container; docker-compose publishes it on 127.0.0.1 only
    cfg["web"]["port"] = int(os.environ.get("SGS_WEB_PORT", "8765"))
    cfg["schedule"]["pause_on_battery"] = False
    cfg["schedule"]["keep_awake"] = False
    config.save(cfg)
    print(f"Web panel: http://127.0.0.1:{cfg['web']['port']}/  password: {cfg['web']['web_token']}", flush=True)


def selftest() -> int:
    """Offline checks that need no keys: settings, database, ffmpeg, the parts that do the maths."""
    from shortsbot import actions, db, edit, longform, news, originality, policy
    cfg = config.load()
    results = []

    def step(name, fn):
        try:
            ok = fn()
            results.append((name, bool(ok), ""))
        except Exception as e:  # noqa: BLE001
            results.append((name, False, str(e)[:200]))

    step("settings", lambda: not schema.check(cfg))
    step("database", lambda: db.for_channel(config.get_channel(cfg)["id"]).one("SELECT 1 AS x")["x"] == 1)
    step("ffmpeg", lambda: edit.available(cfg))
    step("chapters", lambda: longform.chapter_lines(["A", "B", "C"], [20, 20, 20]).startswith("0:00 A"))
    step("originality", lambda: originality.jaccard({1, 2}, {1, 2}) == 1.0)
    step("policy", lambda: policy.sensitive_kind("this pill cures cancer") == "health")
    step("news parser", lambda: len(news.parse_feed("<rss><channel><item><title>a - b</title><link>https://x.com/1</link>"
                                                    "</item></channel></rss>")) == 1)
    step("countdown", lambda: actions.countdown(3660) == "1h 01m")
    for name, ok, err in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name}{'  ' + err if err else ''}")
    for p in schema.check(cfg):
        print("  settings:", p)
    return 0 if all(ok for _, ok, _ in results) else 1


def main() -> None:
    logsetup.setup()
    logging.getLogger("shortsbot").addHandler(logging.StreamHandler())
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    cmd = args[0] if args else ""
    cfg = config.load()
    docker_env(cfg)
    if cmd == "channels":
        for ch in cfg["channels"]:
            print(f"{ch['id']}  {ch['name']}  ({ch['content_language']}, {ch['niche']})")
        return
    if cmd == "check":
        problems = schema.check(cfg)
        print("\n".join(problems) if problems else "Settings OK")
        sys.exit(1 if problems else 0)
    if cmd == "selftest":
        sys.exit(selftest())
    if cmd == "auth":
        from shortsbot.engine import youtube_for
        ch = pick_channel(cfg, args[1] if len(args) > 1 else None)
        print("Connected:", youtube_for(ch["id"]).connect()["title"])
        return
    if cmd not in ("produce", "longform", "clips", "trends", "stats", "report", "run"):
        print(__doc__)
        return
    problems = schema.check(cfg)
    if problems:
        sys.exit("Fix these settings first:\n  " + "\n  ".join(problems))
    dry = "--dry-run" in flags
    if not dry:  # a second copy would upload twice
        try:
            lock.acquire(f"cli {cmd}")
        except lock.AlreadyRunning as e:
            sys.exit(f"SG Studio is already running: {e}")
    from shortsbot.engine import Engine
    engine = Engine(cfg, dry_run=dry)
    if cmd == "clips":
        if len(args) < 2:
            sys.exit("Usage: cli.py clips <video file> [channel]")
        engine.clips(pick_channel(cfg, args[2] if len(args) > 2 else None), args[1])
    elif cmd == "run":
        engine.start()
        while True:
            time.sleep(3600)
    else:
        ch = pick_channel(cfg, args[1] if len(args) > 1 else None)
        if dry:
            ch = dict(ch, review_before_publish=False, approve_first=0)
        from shortsbot.engine import SetupError
        try:
            getattr(engine, cmd)(ch)
        except SetupError as e:
            sys.exit(str(e))
        if dry:
            print("Dry run finished: nothing was uploaded. See", config.channel_dir(ch["id"]) / "dry_run.jsonl")


if __name__ == "__main__":
    main()
