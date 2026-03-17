"""
services/logo_service.py
------------------------
Procedurally generates the BR-UTM institutional logo as a PNG image using
only the Pillow library — no external image assets are required.

The logo consists of:
  - A rounded-rectangle emblem on the left side containing a stylised
    aircraft-symbol (triangle + arc + ellipse).
  - The "BR-UTM" acronym in bold on the right.
  - A subtitle and tagline rendered in smaller fonts beneath.

Colour palette (official BR-UTM guidelines):
  Dark navy   #123B63  – primary text and emblem outline
  Cyan blue   #2C96B4  – accent arcs and highlights
  Medium gray #5A5A5A  – subtitle text

Font selection strategy
------------------------
The function scans a list of system font paths in priority order and uses
the first one found.  On machines without any of those fonts (e.g. a minimal
Docker image), Pillow's built-in bitmap font is used as a last resort.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont


# ---- colour constants (RGB tuples) ----
COLOR_NAVY  = (18,  59, 99)    # #123B63
COLOR_CYAN  = (44, 150, 180)   # #2C96B4
COLOR_GRAY  = (90,  90, 90)    # #5A5A5A
COLOR_WHITE = (255, 255, 255)
COLOR_LIGHT_BG = (236, 244, 248)  # emblem interior

# Font search paths — extend this list for other Linux distros or Windows.
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf",
    "C:/Windows/Fonts/arialbd.ttf",         # Windows: Arial Bold
    "C:/Windows/Fonts/calibrib.ttf",        # Windows: Calibri Bold fallback
]


def _find_font() -> Optional[str]:
    """Return the first font path that exists on this system, or None."""
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


class LogoService:
    """Generates the BR-UTM logo PNG on demand."""

    # Canvas dimensions (pixels).  Wide landscape format suitable for headers.
    WIDTH  = 900
    HEIGHT = 260

    @classmethod
    def generate_logo_png(cls, out_path: Path) -> Path:
        """
        Draw and save the BR-UTM logo to *out_path*.

        Parameters
        ----------
        out_path : Path
            Destination file path (PNG).

        Returns
        -------
        Path
            The same *out_path*.
        """
        out_path.parent.mkdir(parents=True, exist_ok=True)

        img = Image.new("RGB", (cls.WIDTH, cls.HEIGHT), COLOR_WHITE)
        d = ImageDraw.Draw(img)

        # ---- emblem background ----
        d.rounded_rectangle(
            (18, 18, 190, 190),
            radius=28,
            fill=COLOR_LIGHT_BG,
            outline=COLOR_NAVY,
            width=4,
        )

        # ---- stylised aircraft symbol ----
        # Triangle body (fuselage viewed from below)
        d.polygon([(70, 150), (105, 72), (140, 150)], fill=COLOR_NAVY)
        # Arc representing the aircraft flight arc
        d.arc((55, 55, 155, 155), start=205, end=335, fill=COLOR_CYAN, width=8)
        # Nose ellipse
        d.ellipse((92, 95, 118, 121), fill=COLOR_CYAN)

        # ---- text labels ----
        font_path = _find_font()

        if font_path:
            font_big   = ImageFont.truetype(font_path, 72)
            font_med   = ImageFont.truetype(font_path, 30)
            font_small = ImageFont.truetype(font_path, 24)
        else:
            # Pillow built-in bitmap font — very small but always available.
            font_big = font_med = font_small = ImageFont.load_default()

        # Primary acronym
        d.text((220, 40), "BR-UTM", fill=COLOR_NAVY, font=font_big)

        # Subtitle
        d.text(
            (222, 122),
            "Certificação e Evidência Digital de Conformidade USS",
            fill=COLOR_GRAY,
            font=font_med,
        )

        # Tagline
        d.text(
            (222, 168),
            "Sistema de emissão documental — ambiente institucional",
            fill=COLOR_CYAN,
            font=font_small,
        )

        img.save(str(out_path))
        return out_path
