import logging

from pathlib import Path
from logging.handlers import RotatingFileHandler


LOG_DIR = (
    Path.home()
    / ".local/state/synology-manager"
)

LOG_FILE = LOG_DIR / "events.log"

logger = logging.getLogger("synology-manager")

logger.setLevel(logging.INFO)
logger.propagate = False

LOG_ERROR = None
if not logger.handlers:
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        handler = RotatingFileHandler(
            LOG_FILE, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        logger.addHandler(handler)
    except OSError as exc:
        LOG_ERROR = str(exc)
        logger.addHandler(logging.NullHandler())


def write(message):
    logger.info(message)


def recent(limit=100):
    try:
        return LOG_FILE.read_text(
            encoding="utf-8",
            errors="replace"
        ).splitlines()[-limit:]

    except OSError:
        return []
