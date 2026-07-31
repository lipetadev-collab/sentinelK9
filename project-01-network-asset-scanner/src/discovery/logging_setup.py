"""
logging_setup.py
----------------
Central logging configuration for the Network Asset Scanner.

Purpose:
    Security tools should leave an audit trail: what ran, against what,
    and whether errors occurred. Console + optional file logging.
"""

from __future__ import annotations

import logging
from pathlib import Path


def setup_logging(
    verbose: bool = False,
    log_file: str | None = None,
) -> logging.Logger:
    """
    Configure root-ish package logging once.

    - INFO by default (progress-friendly)
    - DEBUG when verbose
    - Optional file handler for persistent lab notes
    """
    logger = logging.getLogger("discovery")
    logger.handlers.clear()
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )

    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(formatter)
    logger.addHandler(console)

    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.info("File logging enabled: %s", path)

    return logger
