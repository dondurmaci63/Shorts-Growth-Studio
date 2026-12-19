import logging
from logging.handlers import RotatingFileHandler

from . import config


def setup() -> None:
    config.USER_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger("shortsbot")
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    fh = RotatingFileHandler(config.LOG_PATH, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    root.addHandler(fh)
