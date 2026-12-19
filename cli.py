"""Headless mode (no window), e.g. for a server or Task Scheduler.

    python cli.py channels               list channels
    python cli.py auth    [channel]      connect YouTube for a channel
    python cli.py produce [channel]      make + upload one short now
    python cli.py trends  [channel]      scan + analyse trends
    python cli.py stats   [channel]      refresh stats and comments
    python cli.py report  [channel]      write the daily report and update strategy
    python cli.py run                    run the autopilot schedule for all channels

[channel] is a channel id or name; the active channel is used when it is left out.
"""

import logging
import sys
import time

from shortsbot import config, logsetup
from shortsbot.engine import Engine, youtube_for


def pick_channel(cfg: dict, arg: str | None) -> dict:
    if not arg:
        return config.get_channel(cfg)
    for ch in cfg["channels"]:
        if arg in (ch["id"], ch["name"]):
            return ch
    sys.exit(f"Channel not found: {arg}")


def main() -> None:
    logsetup.setup()
    logging.getLogger("shortsbot").addHandler(logging.StreamHandler())
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    cfg = config.load()
    if cmd == "channels":
        for ch in cfg["channels"]:
            print(f"{ch['id']}  {ch['name']}  ({ch['content_language']}, {ch['niche']})")
        return
    if cmd == "auth":
        ch = pick_channel(cfg, arg)
        print("Connected:", youtube_for(ch["id"]).connect()["title"])
        return
    engine = Engine(cfg)
    if cmd in ("produce", "trends", "stats", "report"):
        getattr(engine, cmd)(pick_channel(cfg, arg))
    elif cmd == "run":
        engine.start()
        while True:
            time.sleep(3600)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
