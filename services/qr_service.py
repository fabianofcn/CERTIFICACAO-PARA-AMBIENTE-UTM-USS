"""
services/qr_service.py
----------------------
Generates QR code images that encode the public verification URL of a certificate.

The QR code is embedded in both the official certificate (cover page) and
the technical report header so that any verifier can independently confirm
the certificate's authenticity by scanning the code with a smartphone.

Error correction level
-----------------------
``ERROR_CORRECT_M`` (≈ 15 % damage tolerance) is used to balance QR
density with readability when printed at small sizes (≈ 3 cm × 3 cm).

Dependencies
------------
  qrcode[pil]   – pure-Python QR generation backed by Pillow for PNG export.
"""

from __future__ import annotations

from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_M


class QRService:
    """Generates and saves QR code PNG images."""

    # Default image parameters (suitable for embedding in a Word document
    # at roughly 3 cm width).
    BOX_SIZE: int = 10     # pixels per QR module
    BORDER: int = 2        # quiet-zone width in modules

    @classmethod
    def make_qr_png(cls, text: str, out_path: Path) -> Path:
        """
        Generate a QR code image for *text* and save it as a PNG.

        Parameters
        ----------
        text : str
            The data to encode — typically the verification URL.
        out_path : Path
            Destination file path for the PNG image.

        Returns
        -------
        Path
            The same *out_path* (convenient for chaining).
        """
        out_path.parent.mkdir(parents=True, exist_ok=True)

        qr = qrcode.QRCode(
            version=None,           # auto-select the smallest version that fits
            error_correction=ERROR_CORRECT_M,
            box_size=cls.BOX_SIZE,
            border=cls.BORDER,
        )
        qr.add_data(text)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        img.save(str(out_path))

        return out_path
