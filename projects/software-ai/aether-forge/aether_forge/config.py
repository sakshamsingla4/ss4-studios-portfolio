# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# config.py — Global paths, constants, and default settings
# =============================================================================
# All tuneable parameters live here so that every other module can import a
# single source-of-truth rather than hard-coding magic values.
# =============================================================================

from __future__ import annotations

import os
import pathlib

# ---------------------------------------------------------------------------
# Root paths
# ---------------------------------------------------------------------------

# The directory that contains the aether_forge package itself
PACKAGE_DIR: pathlib.Path = pathlib.Path(__file__).parent.resolve()

# The project root (one level above the package)
PROJECT_ROOT: pathlib.Path = PACKAGE_DIR.parent.resolve()

# The web/ frontend directory that Eel will serve
WEB_DIR: pathlib.Path = PROJECT_ROOT / "web"

# The entry HTML file that Eel opens
INDEX_HTML: str = "index.html"

# Persistent data directory (created on first run)
DATA_DIR: pathlib.Path = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite database file
DB_PATH: pathlib.Path = DATA_DIR / "aether_forge.db"

# JSON snapshot directory (lightweight session exports)
JSON_DIR: pathlib.Path = DATA_DIR / "json"
JSON_DIR.mkdir(parents=True, exist_ok=True)

# Log directory
LOG_DIR: pathlib.Path = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Window / UI
# ---------------------------------------------------------------------------

APP_TITLE: str    = "Aether-Forge Meta-Engine — SS4 Studios"
WINDOW_WIDTH: int  = 1440
WINDOW_HEIGHT: int = 900
WINDOW_RESIZABLE: bool = True

# ---------------------------------------------------------------------------
# Local LLM provider settings (Ollama / llama-cpp-python)
# ---------------------------------------------------------------------------

# Base URL for the Ollama REST API
OLLAMA_BASE_URL: str = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")

# Default model to use when none is explicitly specified
DEFAULT_LLM_MODEL: str = os.environ.get("AETHER_LLM_MODEL", "llama3")

# Request timeout in seconds for LLM calls
LLM_REQUEST_TIMEOUT: int = int(os.environ.get("AETHER_LLM_TIMEOUT", "120"))

# Temperature controls randomness (0 = deterministic, 1 = very random)
LLM_TEMPERATURE: float = float(os.environ.get("AETHER_LLM_TEMP", "0.7"))

# Maximum tokens the LLM may generate per call
LLM_MAX_TOKENS: int = int(os.environ.get("AETHER_LLM_MAX_TOKENS", "2048"))

# ---------------------------------------------------------------------------
# Swarm / orchestration
# ---------------------------------------------------------------------------

# Maximum number of clone agents that may run concurrently
MAX_CONCURRENT_CLONES: int = int(os.environ.get("AETHER_MAX_CLONES", "8"))

# Default fitness score threshold to consider a task "passed"
FITNESS_PASS_THRESHOLD: float = float(os.environ.get("AETHER_FITNESS_THRESHOLD", "0.75"))

# How many evolution iterations the mutation engine will attempt before giving up
MAX_EVOLUTION_ITERATIONS: int = int(os.environ.get("AETHER_MAX_EVOLUTIONS", "5"))

SWARM_CONFIG: dict[str, Any] = {
    "max_agents": MAX_CONCURRENT_CLONES,
    "fitness_threshold": FITNESS_PASS_THRESHOLD,
    "max_mutations": MAX_EVOLUTION_ITERATIONS,
}

def get_swarm_config() -> dict[str, Any]:
    """Return the current swarm configuration."""
    return dict(SWARM_CONFIG)

def update_swarm_config(updates: dict[str, Any]) -> None:
    """Update global swarm configuration."""
    global MAX_CONCURRENT_CLONES, FITNESS_PASS_THRESHOLD, MAX_EVOLUTION_ITERATIONS
    SWARM_CONFIG.update(updates)
    if "max_agents" in updates:
        MAX_CONCURRENT_CLONES = int(updates["max_agents"])
    if "fitness_threshold" in updates:
        FITNESS_PASS_THRESHOLD = float(updates["fitness_threshold"])
    if "max_mutations" in updates:
        MAX_EVOLUTION_ITERATIONS = int(updates["max_mutations"])

# ---------------------------------------------------------------------------
# Telemetry / monitoring
# ---------------------------------------------------------------------------

# How often (seconds) the telemetry monitor broadcasts a snapshot to the UI
TELEMETRY_INTERVAL_SECONDS: float = float(os.environ.get("AETHER_TELEMETRY_INTERVAL", "2.0"))

# ---------------------------------------------------------------------------
# Lore Forge
# ---------------------------------------------------------------------------

# Maximum number of lore entries to cache in memory
LORE_CACHE_SIZE: int = int(os.environ.get("AETHER_LORE_CACHE", "512"))

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOG_LEVEL: str  = os.environ.get("AETHER_LOG_LEVEL", "INFO")
LOG_FILE: pathlib.Path = LOG_DIR / "aether_forge.log"
