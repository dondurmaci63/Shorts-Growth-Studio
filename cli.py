"""Headless mode (no window), e.g. for a server or Task Scheduler.

    python cli.py auth       connect YouTube
    python cli.py produce    make + upload one short now
    python cli.py trends     scan + analyse trends
    python cli.py stats      refresh stats and comments
    python cli.py report     write the daily report and update strategy
    python cli.py run        run the autopilot schedule forever
"""

import logging
import sys
import time

from shortsbot import config, logsetup, youtube
from shortsbot.engine import Engine


def main() -> None:
    logsetup.setup()
    logging.getLogger("shortsbot").addHandler(logging.StreamHandler())
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    cfg = config.load()
    if cmd == "auth":
        print("Connected:", youtube.connect()["title"])
        return
    engine = Engine(cfg)
    jobs = {"produce": engine.produce, "trends": engine.scan_trends,
            "stats": engine.refresh_stats, "report": engine.make_report}
    if cmd in jobs:
        jobs[cmd]()
    elif cmd == "run":
        engine.start()
        while True:
            time.sleep(3600)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
