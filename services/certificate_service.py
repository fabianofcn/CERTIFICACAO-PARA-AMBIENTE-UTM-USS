"""
services/certificate_service.py
--------------------------------
Builds the official BR-UTM Certificate of USS Conformity (Certidão Oficial).

The certificate is a structured Word document (.docx) that is then converted
to PDF by LibreOffice.  It contains:

  Cover hero    – dark-blue banner with the document title and embedded QR code.
  Status seal   – colour-coded single-cell table showing APROVADO / REPROVADO.
  Key-value table – cert number, USS identity, environment, scope, norm, date.
  Section 1     – Consolidated result with a 5-column statistics table.
  Section 2     – Public verification details, XML hash, signed-PDF hash.
  Section 3     – Declaration text summarising the outcome.
  Section 4     – Signature readiness notes (PAdES / ICP-Brasil instructions).

The PDF path is returned so that the caller can hash it and record the digest
in the audit JSON.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

from models.certificate import CertificateMetadata
from models.decision import Decision
from models.execution_result import ExecutionResult
from services.docx_helpers import (
    add_header_footer,
    add_key_value_table,
    add_paragraph,
    add_section_title,
    add_status_seal,
    set_cell_text,
    set_default_styles,
    shade_cell,
)
from utils.logger import get_logger

_log = get_logger(__name__)


class CertificateService:
    """Builds and converts the official USS compliance certificate."""

    @classmethod
    def build_docx(
        cls,
        result: ExecutionResult,
        meta: CertificateMetadata,
        decision: Decision,
        cert_docx: Path,
        logo_path: Path,
        qr_path: Path,
    ) -> None:
        """
        Generate the certificate .docx file.

        Parameters
        ----------
        result    : Parsed Robot Framework execution data.
        meta      : Document header / identifier metadata.
        decision  : Outcome from the decision engine.
        cert_docx : Destination path for the .docx file.
        logo_path : Path to the pre-generated BR-UTM logo PNG.
        qr_path   : Path to the pre-generated QR code PNG.
        """
        _log.info("Building certificate DOCX: %s", cert_docx)

        doc = Document()
        set_default_styles(doc)
        add_header_footer(doc, meta.cert_number, meta.public_code, logo_path)

        # ---- cover hero banner (dark blue + QR) ----
        hero = doc.add_table(rows=1, cols=2)
        hero.alignment = WD_TABLE_ALIGNMENT.CENTER
        hero.style = "Table Grid"
        hero.autofit = False
        hero.rows[0].cells[0].width = Cm(12.3)
        hero.rows[0].cells[1].width = Cm(4.2)
        shade_cell(hero.rows[0].cells[0], "123B63")
        shade_cell(hero.rows[0].cells[1], "EAF2F8")

        # Left cell: title text
        p = hero.rows[0].cells[0].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run("CERTIDÃO OFICIAL DE CONFORMIDADE USS\nBR-UTM")
        r.bold = True
        r.font.name = "Arial"
        r.font.size = Pt(18)
        r.font.color.rgb = RGBColor.from_string("FFFFFF")

        # Right cell: QR code image
        p2 = hero.rows[0].cells[1].paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = p2.add_run()
        rr.add_picture(str(qr_path), width=Cm(3.0))

        doc.add_paragraph("")

        # ---- status seal ----
        add_status_seal(
            doc,
            outcome_label=decision.label,
            fill=decision.outcome.color_fill,
            text_color=decision.outcome.color_text,
        )

        doc.add_paragraph("")

        # ---- identification table ----
        add_key_value_table(
            doc,
            [
                ("Número da certidão",               meta.cert_number),
                ("Código público de autenticidade",   meta.public_code),
                ("USS avaliado",                      meta.uss_nome),
                ("Identificador do USS",              meta.uss_id),
                ("Ambiente",                          meta.ambiente),
                ("Escopo funcional",                  meta.escopo),
                ("Norma / perfil",                    meta.norma_perfil),
                ("Data de emissão",                   meta.issued_at),
            ],
            label_fill="F1F5F9",
        )

        # ---- Section 1: consolidated result ----
        add_section_title(doc, "1. Resultado consolidado")
        cls._add_stats_table(doc, result)

        # ---- Section 2: public verification and integrity ----
        add_section_title(doc, "2. Verificação pública e integridade")
        add_key_value_table(
            doc,
            [
                ("URL de verificação pública",  meta.verification_url),
                ("Hash SHA-256 do XML-fonte",   result.xml_sha256),
                ("Hash do PDF assinado",        meta.signed_pdf_sha256),
            ],
        )
        add_paragraph(
            doc,
            "O QR code desta certidão aponta para a URL pública de verificação. "
            "Após a assinatura digital institucional ICP-Brasil, o hash do PDF "
            "assinado deve ser registrado no repositório de auditoria.",
            size=10.1,
            color="555555",
        )

        # ---- Section 3: declaration ----
        add_section_title(doc, "3. Declaração")
        declaration = (
            f"Com base na evidência técnica processada automaticamente a partir do "
            f"relatório XML de testes USS, o resultado desta avaliação é "
            f"{decision.label}. "
            "Esta certidão resume o resultado consolidado e deve ser lida em conjunto "
            "com o relatório técnico detalhado, quando aplicável."
        )
        add_paragraph(doc, declaration, size=10.5)

        # ---- Section 4: signature instructions ----
        add_section_title(doc, "4. Preparação para assinatura digital")
        add_key_value_table(
            doc,
            [
                ("Situação do arquivo",         "Pronto para assinatura digital"),
                ("Formato recomendado",          "PDF assinado em padrão PAdES"),
                ("Assinante institucional",      "A definir pela autoridade emissora"),
                ("Observação",
                 "Aplicar carimbo do tempo (RFC 3161) e registrar validação "
                 "pós-assinatura"),
            ],
        )

        cert_docx.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(cert_docx))
        _log.info("Certificate DOCX saved to %s", cert_docx)

    @staticmethod
    def _add_stats_table(doc: Document, result: ExecutionResult) -> None:
        """Append the five-column test-statistics table to the document."""
        table = doc.add_table(rows=2, cols=5)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        table.autofit = False

        headers = ["Total", "Aprovados", "Falhos", "Ignorados", "Status"]
        values  = [
            str(result.total),
            str(result.passed_count),
            str(result.failed_count),
            str(result.skipped_count),
            result.overall_status,
        ]
        col_width = Cm(3.1)

        for i, header in enumerate(headers):
            table.rows[0].cells[i].width = col_width
            shade_cell(table.rows[0].cells[i], "D9E8F5")
            set_cell_text(table.rows[0].cells[i], header, bold=True, align="center")

            status_color = None
            if i == 4:  # Status column
                status_color = "0C5E2A" if values[i] == "PASS" else "9E1B1B"

            set_cell_text(
                table.rows[1].cells[i],
                values[i],
                bold=(i == 4),
                align="center",
                color=status_color,
                size=10.5,
            )

    @classmethod
    def convert_to_pdf(cls, docx_path: Path, pdf_path: Path) -> None:
        """
        Convert a .docx to PDF using LibreOffice in headless mode.

        LibreOffice is the preferred conversion tool because it faithfully
        renders the complex cell shading, running headers/footers, and
        Word field codes used in the certificate.

        Parameters
        ----------
        docx_path : Path
            Source Word document.
        pdf_path  : Path
            Destination PDF file path.

        Raises
        ------
        RuntimeError
            If LibreOffice exits with a non-zero code or the expected output
            file is not found after conversion.
        """
        _log.info("Converting %s → %s", docx_path, pdf_path)
        out_dir = pdf_path.parent
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            "soffice",
            "--headless",
            "--convert-to", "pdf",
            "--outdir", str(out_dir),
            str(docx_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)

        # LibreOffice always names the output using the source stem + ".pdf".
        expected = out_dir / (docx_path.stem + ".pdf")

        if proc.returncode != 0 or not expected.exists():
            raise RuntimeError(
                f"LibreOffice PDF conversion failed for {docx_path}.\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )

        # Rename to the caller's desired path if different.
        if expected != pdf_path:
            if pdf_path.exists():
                pdf_path.unlink()
            expected.rename(pdf_path)

        _log.info("PDF saved to %s", pdf_path)
