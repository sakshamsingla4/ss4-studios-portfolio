"""
SS4 NEXUS - Logging Service
"""

import logging
import os
from datetime import datetime
from pathlib import Path


def setup_logging(log_dir: str, level=logging.DEBUG):
    os.makedirs(log_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d")
    log_file = os.path.join(log_dir, f"nexus_{ts}.log")

    fmt = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(name)-30s %(message)s",
        datefmt="%H:%M:%S"
    )

    root = logging.getLogger()
    root.setLevel(level)

    # File handler
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    root.addHandler(fh)

    # Console handler (for development)
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)
    root.addHandler(ch)

    logging.getLogger("SS4NEXUS").info("Logging initialized.")
