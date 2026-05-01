"""
logging_config.py – Structured logging setup for the trading bot.
Logs to both console (INFO+) and a rotating file (DEBUG+).
"""

import logging
import logging.handlers
import os
from pathlib import Path

LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_FILE = LOG_DIR / "trading_bot.log"

_CONSOLE_FMT = "%(asctime)s  %(levelname)-8s  %(message)s"
_FILE_FMT = (
    "%(asctime)s  %(levelname)-8s  [%(module)s:%(funcName)s:%(lineno)d]  %(message)s"
)
_DATE_FMT = "%Y-%m-%d %H:%M:%S"


def get_logger(name: str = "trading_bot") -> logging.Logger:
    """Return (and lazily configure) the application-wide logger."""
    logger = logging.getLogger(name)

    if logger.handlers:          # already configured – return as-is
        return logger

    logger.setLevel(logging.DEBUG)

    # ── Console handler (INFO and above) ───────────────────────────────────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(_CONSOLE_FMT, datefmt=_DATE_FMT))
    logger.addHandler(ch)

    # ── Rotating file handler (DEBUG and above, max 5 MB × 3 backups) ─────
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fh = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(_FILE_FMT, datefmt=_DATE_FMT))
    logger.addHandler(fh)

    return logger
