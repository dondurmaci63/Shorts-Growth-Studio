"""Logging: a readable app.log plus a structured app.jsonl (one JSON object per line, with the app version)."""

import json
import logging
import time
from logging.handlers import RotatingFileHandler

from . import __version__, config

JSONL_NAME = "app.jsonl"


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        from .errors import sanitize  # keys and e-mail addresses never reach the log file
        data = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(record.created)),
            "level": record.levelname,
            "v": __version__,
            "thread": record.threadName,
            "msg": sanitize(record.getMessage())[:4000],
        }
        for key in ("channel", "job", "video"):
            if hasattr(record, key):
                data[key] = getattr(record, key)
        if record.exc_info:
            data["exc"] = sanitize(self.formatException(record.exc_info))[-3000:]
        return json.dumps(data, ensure_ascii=False)


def setup() -> None:
    config.USER_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger("shortsbot")
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    fh = RotatingFileHandler(config.LOG_PATH, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(logging.Formatter(f"%(asctime)s %(levelname)s [v{__version__}] %(message)s"))
    root.addHandler(fh)
    jh = RotatingFileHandler(config.USER_DIR / JSONL_NAME, maxBytes=2_000_000, backupCount=2, encoding="utf-8")
    jh.setFormatter(JsonFormatter())
    root.addHandler(jh)
