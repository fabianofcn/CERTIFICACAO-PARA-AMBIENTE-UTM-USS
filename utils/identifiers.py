"""
utils/identifiers.py
--------------------
Utility functions that generate stable, verifiable identifiers used on every
certificate and technical report.

Certificate number  (cert_number)
----------------------------------
A human-readable, time-derived serial such as:
    BR-UTM-CERT-20260317-143055

Guarantees:
  - Chronological ordering when sorted lexicographically.
  - Unique to the second (sufficient for batch scenarios; add a random suffix
    if sub-second uniqueness is required).

Public authenticity code  (public_code)
----------------------------------------
A short, printable code derived from the hash of (cert_number, uss_id, xml_sha256):
    BRU-ABC123-DEF456-GHI789

Properties:
  - Deterministic: the same inputs always produce the same code, enabling
    offline re-verification without a database lookup.
  - Collision-resistant: based on SHA-256, practically impossible to forge.
  - URL-safe: uses only uppercase hex digits and hyphens.

Verification URL
----------------
Assembles the full public URL at which verifiers can check the certificate:
    https://br-utm.gov.br/certidoes/verificar?certidao=...&codigo=...
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone


def make_cert_number(prefix: str = "BR-UTM-CERT") -> str:
    """
    Generate a unique certificate number based on the current UTC time.

    Parameters
    ----------
    prefix : str
        Institutional prefix prepended to the date-time stamp.

    Returns
    -------
    str
        e.g. "BR-UTM-CERT-20260317-143055"
    """
    # UTC is used so that certificates generated across different time zones
    # remain consistently ordered.
    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{prefix}-{timestamp}"


def make_public_code(cert_number: str, uss_id: str, xml_sha256: str) -> str:
    """
    Derive the short authenticity code from the three canonical identifiers.

    The code is the first 18 hex characters of
    SHA-256( cert_number | uss_id | xml_sha256 ), formatted as three groups
    of six:  BRU-AAAAAA-BBBBBB-CCCCCC

    Parameters
    ----------
    cert_number : str
        The certificate's serial number (must be finalised before calling).
    uss_id : str
        The USS technical identifier string.
    xml_sha256 : str
        Hex digest of the source output.xml (from ExecutionResult.xml_sha256).

    Returns
    -------
    str
        e.g. "BRU-2F8A1B-C94E33-5D0712"
    """
    seed = f"{cert_number}|{uss_id}|{xml_sha256}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest().upper()
    return f"BRU-{digest[:6]}-{digest[6:12]}-{digest[12:18]}"


def build_verification_url(base_url: str, cert_number: str, public_code: str) -> str:
    """
    Build the canonical verification URL for a certificate.

    Parameters
    ----------
    base_url : str
        Root URL of the BR-UTM verification portal
        (e.g. "https://br-utm.gov.br/certidoes").
    cert_number : str
        Certificate serial number.
    public_code : str
        Short authenticity code.

    Returns
    -------
    str
        Full URL including query-string parameters.
    """
    base_url = base_url.rstrip("/")
    return f"{base_url}/verificar?certidao={cert_number}&codigo={public_code}"


def now_br() -> str:
    """Return the current local date-time formatted for Brazilian documents."""
    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")
