"""
app/config.py
-------------
Application-wide configuration, loaded from environment variables and/or
a .env file using python-dotenv.

All settings have sensible defaults so the application runs out of the box
without any environment customisation.

Environment variables
---------------------
BR_UTM_OUTPUT_DIR       : Directory where generated documents are written.
                          Default: ./output
BR_UTM_VERIFICATION_URL : Base URL of the public certificate portal.
                          Default: https://br-utm.gov.br/certidoes
BR_UTM_CERT_PREFIX      : Prefix for auto-generated certificate numbers.
                          Default: BR-UTM-CERT
BR_UTM_LOG_LEVEL        : Python logging level name.
                          Default: INFO
BR_UTM_RULES_PATH       : Path to a custom JSON ruleset.
                          Default: (built-in default_rules.json)

Usage
-----
    from app.config import AppConfig
    cfg = AppConfig.load()
    print(cfg.output_dir)
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

# Load .env file variables into the environment when python-dotenv is available.
# Silently skip if the library is not installed (it is in requirements.txt but
# may be absent in minimal environments).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass
class AppConfig:
    """Immutable application configuration snapshot."""

    # Where generated documents (DOCX, PDF, JSON) are written.
    output_dir: Path = field(default_factory=lambda: Path("output"))

    # Root URL of the BR-UTM public certificate verification portal.
    verification_base_url: str = "https://br-utm.gov.br/certidoes"

    # Prefix prepended to auto-generated certificate serial numbers.
    cert_prefix: str = "BR-UTM-CERT"

    # Python logging level (DEBUG, INFO, WARNING, ERROR).
    log_level: int = logging.INFO

    # Path to a custom JSON ruleset; None → use the built-in default.
    rules_path: Path | None = None

    @classmethod
    def load(cls) -> "AppConfig":
        """
        Build an AppConfig from environment variables.

        Missing variables fall back to the dataclass defaults above.
        """
        log_level_name = os.getenv("BR_UTM_LOG_LEVEL", "INFO").upper()
        log_level = getattr(logging, log_level_name, logging.INFO)

        raw_rules = os.getenv("BR_UTM_RULES_PATH")
        rules_path = Path(raw_rules) if raw_rules else None

        return cls(
            output_dir=Path(os.getenv("BR_UTM_OUTPUT_DIR", "output")),
            verification_base_url=os.getenv(
                "BR_UTM_VERIFICATION_URL", "https://br-utm.gov.br/certidoes"
            ),
            cert_prefix=os.getenv("BR_UTM_CERT_PREFIX", "BR-UTM-CERT"),
            log_level=log_level,
            rules_path=rules_path,
        )
