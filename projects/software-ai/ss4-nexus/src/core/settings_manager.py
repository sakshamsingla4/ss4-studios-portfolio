"""
SS4 NEXUS - Settings Manager
Provides typed access to app settings with persistence.
"""

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

DEFAULTS = {
    "theme": "dark_cyan",
    "accent_color": "#00d4ff",
    "animations_enabled": "true",
    "reduced_motion": "false",
    "sidebar_collapsed": "false",
    "notifications_enabled": "true",
    "startup_department": "nexus_core",
    "monitoring_refresh_ms": "2000",
    "clipboard_monitoring": "false",
    "language": "en",
    "font_scale": "1.0",
    "first_run": "true",
}


class SettingsManager:
    """Typed settings manager backed by the database."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized"):
            return
        self._initialized = True
        self._db = None
        self._cache = {}

    def initialize(self, db):
        from src.core.database import DatabaseManager
        self._db = db
        # Seed defaults for first-run
        for key, val in DEFAULTS.items():
            if db.get_setting(key) is None:
                db.set_setting(key, val)
        self._refresh_cache()

    def _refresh_cache(self):
        rows = self._db.fetchall("SELECT key, value FROM app_settings")
        self._cache = {r["key"]: r["value"] for r in rows}

    def get(self, key: str, default=None) -> str:
        return self._cache.get(key, DEFAULTS.get(key, default))

    def get_bool(self, key: str, default: bool = False) -> bool:
        v = self.get(key)
        if v is None:
            return default
        return v.lower() in ("true", "1", "yes")

    def get_int(self, key: str, default: int = 0) -> int:
        try:
            return int(self.get(key, default))
        except (ValueError, TypeError):
            return default

    def get_float(self, key: str, default: float = 1.0) -> float:
        try:
            return float(self.get(key, default))
        except (ValueError, TypeError):
            return default

    def set(self, key: str, value: Any):
        str_val = str(value)
        self._db.set_setting(key, str_val)
        self._cache[key] = str_val

    def reset_to_defaults(self):
        for key, val in DEFAULTS.items():
            self._db.set_setting(key, val)
        self._refresh_cache()
        logger.info("Settings reset to defaults.")


settings = SettingsManager()
