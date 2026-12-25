# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/utils/logger.py — Structured logging helper
# =============================================================================
# Provides a single get_logger() factory that every module uses.
# All loggers share:
#   • A rotating file handler (aether_forge.log) with JSON-structured output
#   • A human-readable coloured console handler (for development)
# =============================================================================

from __future__ import annotations

import json
import logging
import logging.handlers
import sys
import pathlib
import datetime
from typing import Any

from aether_forge.config import LOG_DIR, LOG_FILE, LOG_LEVEL

# ---------------------------------------------------------------------------
# Coloured console formatter (ANSI — degrades gracefully on Windows)
# ---------------------------------------------------------------------------

_LEVEL_COLOURS: dict[int, str] = {
    logging.DEBUG:    "\033[36m",   # Cyan
    logging.INFO:     "\033[32m",   # Green
    logging.WARNING:  "\033[33m",   # Yellow
    logging.ERROR:    "\033[31m",   # Red
    logging.CRITICAL: "\033[35m",   # Magenta
}
_RESET = "\033[0m"


class _ColourFormatter(logging.Formatter):
    """Console formatter with ANSI colour codes keyed on log level."""

    FMT = "%(asctime)s  {colour}%(levelname)-8s{reset}  %(name)s  %(message)s"

    def format(self, record: logging.LogRecord) -> str:  # noqa: D102
        colour = _LEVEL_COLOURS.get(record.levelno, "")
        formatter = logging.Formatter(
            self.FMT.format(colour=colour, reset=_RESET),
            datefmt="%H:%M:%S",
        )
        return formatter.format(record)


# ---------------------------------------------------------------------------
# JSON file formatter — machine-parseable structured output
# ---------------------------------------------------------------------------

class _JSONFormatter(logging.Formatter):
    """Emit one JSON object per log line for structured log ingestion."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: D102
        payload: dict[str, Any] = {
            "ts":      datetime.datetime.utcnow().isoformat(timespec="milliseconds") + "Z",
            "level":   record.levelname,
            "logger":  record.name,
            "message": record.getMessage(),
        }
        # Attach exception info when present
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        # Attach any extra fields the caller passed
        for key, value in record.__dict__.items():
            if key not in {
                "args", "created", "exc_info", "exc_text", "filename",
                "funcName", "id", "levelname", "levelno", "lineno",
                "message", "module", "msecs", "msg", "name", "pathname",
                "process", "processName", "relativeCreated", "stack_info",
                "thread", "threadName",
            }:
                try:
                    json.dumps(value)       # only include JSON-serialisable extras
                    payload[key] = value
                except (TypeError, ValueError):
                    pass
        return json.dumps(payload, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Root logger bootstrap (runs once per process)
# ---------------------------------------------------------------------------

def _bootstrap_root_logger() -> None:
    """Configure the root 'aether_forge' logger exactly once."""
    root = logging.getLogger("aether_forge")
    if root.handlers:
        return  # already configured

    root.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    # -- Rotating file handler (10 MB × 5 files) --
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(_JSONFormatter())
    file_handler.setLevel(logging.DEBUG)
    root.addHandler(file_handler)

    # -- Console (stdout) handler --
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(_ColourFormatter())
    console_handler.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))
    root.addHandler(console_handler)


_bootstrap_root_logger()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_logger(name: str) -> logging.Logger:
    """
    Return a child logger under the 'aether_forge' hierarchy.

    Usage::

        from aether_forge.utils.logger import get_logger
        log = get_logger(__name__)
        log.info("Hello from %s", __name__)
    """
    return logging.getLogger(name if name.startswith("aether_forge") else f"aether_forge.{name}")
