"""
exporters/pdf_exporter.py
--------------------------
Responsible for converting Word (.docx) files to PDF using LibreOffice in
headless mode, and for optionally triggering the digital signature workflow.

Why LibreOffice?
----------------
LibreOffice (soffice) faithfully renders all the OOXML features used in the
BR-UTM documents: cell shading, running headers/footers, page-number fields,
and embedded images.  It is freely available on all target platforms.

The exporter is intentionally decoupled from the document builders so that
the conversion engine can be swapped (e.g. to WeasyPrint or a cloud API)
without touching the service layer.

Installation
------------
  Linux (Debian/Ubuntu/Mint):  sudo apt install libreoffice
  Windows:  https://www.libreoffice.org/download/download-libreoffice/
  macOS:    brew install --cask libreoffice
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from utils.logger import get_logger

_log = get_logger(__name__)


class PDFExporter:
    """Converts DOCX files to PDF via LibreOffice headless."""

    # Name of the system executable; "soffice" works on Linux and macOS.
    # On Windows the typical path is "C:/Program Files/LibreOffice/program/soffice.exe"
    # but "soffice" works if LibreOffice's program directory is on PATH.
    SOFFICE_CMD = "soffice"

    @classmethod
    def convert(cls, docx_path: Path, pdf_path: Path) -> Path:
        """
        Convert *docx_path* to PDF at *pdf_path* using LibreOffice.

        LibreOffice always places the output in the same directory as the
        source file and names it <source_stem>.pdf.  The method then renames
        it to *pdf_path* if the paths differ.

        Parameters
        ----------
        docx_path : Path – Source Word document.
        pdf_path  : Path – Desired PDF output path.

        Returns
        -------
        Path
            The *pdf_path* after successful conversion.

        Raises
        ------
        FileNotFoundError
            If *docx_path* does not exist before conversion.
        RuntimeError
            If LibreOffice exits with a non-zero return code or if the
            expected output file is missing after the run.
        """
        if not docx_path.exists():
            raise FileNotFoundError(f"Source DOCX not found: {docx_path}")

        out_dir = pdf_path.parent
        out_dir.mkdir(parents=True, exist_ok=True)

        _log.info("Converting %s  →  %s", docx_path.name, pdf_path.name)

        cmd = [
            cls.SOFFICE_CMD,
            "--headless",
            "--convert-to", "pdf",
            "--outdir", str(out_dir),
            str(docx_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)

        # LibreOffice uses the source stem as the output filename.
        expected_pdf = out_dir / (docx_path.stem + ".pdf")

        if proc.returncode != 0 or not expected_pdf.exists():
            raise RuntimeError(
                f"LibreOffice conversion failed for '{docx_path}'.\n"
                f"STDOUT:\n{proc.stdout}\n"
                f"STDERR:\n{proc.stderr}"
            )

        # Rename to caller's requested path if it differs from expected.
        if expected_pdf.resolve() != pdf_path.resolve():
            if pdf_path.exists():
                pdf_path.unlink()
            expected_pdf.rename(pdf_path)

        _log.info("PDF exported to %s", pdf_path)
        return pdf_path

    @classmethod
    def is_available(cls) -> bool:
        """
        Return True if LibreOffice (soffice) is found on the system PATH.

        Safe to call at startup for early diagnostics without raising.
        """
        try:
            proc = subprocess.run(
                [cls.SOFFICE_CMD, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return proc.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
