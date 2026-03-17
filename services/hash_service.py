"""
services/hash_service.py
------------------------
Provides SHA-256 file hashing utilities used for document integrity evidence.

Why SHA-256?
  - Required by the BR-UTM certification framework for XML evidence integrity.
  - Widely supported by ICP-Brasil signature validators and audit tools.
  - Resistant to collision attacks at the current security level.

The service is intentionally stateless (all class methods) so that it can be
used from any module without instantiation overhead.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


class HashService:
    """Stateless SHA-256 hashing helpers."""

    ALGORITHM = "sha256"

    @classmethod
    def sha256_file(cls, path: Path) -> str:
        """
        Compute the SHA-256 digest of a file's raw byte content.

        Parameters
        ----------
        path : Path
            File to hash.

        Returns
        -------
        str
            Lower-case hexadecimal digest string (64 characters).

        Raises
        ------
        FileNotFoundError
            If the file does not exist.
        """
        if not path.exists():
            raise FileNotFoundError(f"Cannot hash missing file: {path}")
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @classmethod
    def sha256_text(cls, text: str, encoding: str = "utf-8") -> str:
        """
        Compute the SHA-256 digest of an arbitrary string.

        Useful for hashing seeds when generating public authenticity codes.
        """
        return hashlib.sha256(text.encode(encoding)).hexdigest()

    @classmethod
    def sha256_or_placeholder(cls, path: Path | None) -> str:
        """
        Return the SHA-256 of the file at *path*, or a human-readable
        placeholder string if *path* is None or the file does not yet exist.

        Used when the signed PDF has not been produced yet at the time the
        certificate document is drafted.
        """
        if path is not None and path.exists():
            return cls.sha256_file(path)
        return "PENDENTE — preencher após assinatura digital ICP-Brasil"
