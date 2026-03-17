"""
utils/logger.py
---------------
Thin wrapper around the standard-library ``logging`` module.

All modules in br_utm_certifier obtain their logger via ``get_logger(__name__)``
so that the log hierarchy follows the package structure and can be tuned
holistically at the root "br_utm_certifier" level.

Log levels used across the codebase:
  DEBUG   – verbose internals (XML element counts, file paths).
  INFO    – high-level progress (file parsed, document saved, …).
  WARNING – non-fatal anomalies (missing recommended elements in XML).
  ERROR   – recoverable errors (conversion failed, signature skipped).
"""

from __future__ import annotations

import logging
import sys


def get_logger(name: str, level: int = logging.DEBUG) -> logging.Logger:
    """
    Return a Logger configured for the br_utm_certifier package.

    The first call sets up a StreamHandler on stdout (with a timestamped
    format); subsequent calls just return the existing logger without adding
    duplicate handlers.

    Parameters
    ----------
    name : str
        Usually ``__name__`` of the calling module.
    level : int
        Minimum log level; defaults to DEBUG so that all messages are
        captured.  Override via the ``BR_UTM_LOG_LEVEL`` env-var in
        production deployments.

    Returns
    -------
    logging.Logger
    """
    logger = logging.getLogger(name)

    # Avoid adding multiple handlers if this function is called more than once
    # for the same logger (common in interactive / notebook sessions).
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    logger.setLevel(level)
    return logger
