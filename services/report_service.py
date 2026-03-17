"""
services/report_service.py
--------------------------
Builds the detailed Technical Evaluation Report (Relatório Técnico de Avaliação USS).

While the certificate is the short, administrative-facing document, the
technical report is aimed at engineers and auditors who need to see the
complete evidence trail:

  Cover         – dark-navy banner with document title and logo thumbnail.
  Metadata table– all execution and traceability fields.
  Section 1     – Consolidated result paragraph.
  Section 2     – Per-test-case table (name, status, elapsed, observation).
  Section 3     – Failed tests list with failure messages.
  Section 4     – Technical conclusion paragraph.

The report shares the same header/footer as the certificate (cert number,
public code, page fields) to tie both documents together visually.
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
    set_cell_text,
    set_default_styles,
    shade_cell,
    short,
)
from utils.logger import get_logger

_log = get_logger(__name__)


class ReportService:
    """Builds and converts the technical evaluation report."""

    @classmethod
    def build_docx(
        cls,
        result: ExecutionResult,
        meta: CertificateMetadata,
        decision: Decision,
        report_docx: Path,
        logo_path: Path,
    ) -> None:
        """
        Generate the technical report .docx file.

        Parameters
        ----------
        result      : Parsed Robot Framework execution data.
        meta        : Document header / identifier metadata.
        decision    : Outcome from the decision engine.
        report_docx : Destination path for the .docx file.
        logo_path   : Path to the pre-generated BR-UTM logo PNG.
        """
        _log.info("Building technical report DOCX: %s", report_docx)

        doc = Document()
        set_default_styles(doc)
        add_header_footer(doc, meta.cert_number, meta.public_code, logo_path)

        # ---- cover banner ----
        cover = doc.add_table(rows=1, cols=2)
        cover.alignment = WD_TABLE_ALIGNMENT.CENTER
        cover.style = "Table Grid"
        cover.autofit = False
        cover.rows[0].cells[0].width = Cm(13.2)
        cover.rows[0].cells[1].width = Cm(3.3)
        shade_cell(cover.rows[0].cells[0], "0F2740")
        shade_cell(cover.rows[0].cells[1], "EDF2F7")

        p = cover.rows[0].cells[0].paragraphs[0]
        r = p.add_run("RELATÓRIO TÉCNICO DE AVALIAÇÃO USS\nBR-UTM")
        r.bold = True
        r.font.name = "Arial"
        r.font.size = Pt(17)
        r.font.color.rgb = RGBColor.from_string("FFFFFF")

        if logo_path.exists():
            p2 = cover.rows[0].cells[1].paragraphs[0]
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rr = p2.add_run()
            rr.add_picture(str(logo_path), width=Cm(2.5))

        doc.add_paragraph("")

        # ---- metadata / traceability table ----
        add_key_value_table(
            doc,
            [
                ("Número da certidão vinculada",  meta.cert_number),
                ("Código público",                meta.public_code),
                ("USS avaliado",                  meta.uss_nome),
                ("Identificador do USS",          meta.uss_id),
                ("Ambiente",                      meta.ambiente),
                ("Escopo",                        meta.escopo),
                ("Norma / perfil",                meta.norma_perfil),
                ("Suíte de teste",                result.suite_name),
                ("Ferramenta geradora",           result.generator),
                ("Data/hora da evidência",        result.generated),
                ("Arquivo-fonte",                 result.xml_file),
                ("Hash SHA-256 do XML",           result.xml_sha256),
                ("URL de verificação pública",    meta.verification_url),
            ],
        )

        # ---- Section 1: consolidated result ----
        add_section_title(doc, "1. Resultado consolidado")
        add_paragraph(
            doc,
            f"Foram executados {result.total} caso(s) de teste: "
            f"{result.passed_count} aprovado(s), {result.failed_count} falho(s) "
            f"e {result.skipped_count} ignorado(s). "
            f"Status geral: {result.overall_status}.",
            size=10.5,
        )

        # ---- Section 2: per-test-case table ----
        add_section_title(doc, "2. Resumo dos casos de teste")
        cls._add_tests_table(doc, result)

        # ---- Section 3: failures ----
        add_section_title(doc, "3. Falhas identificadas")
        if result.failed_tests:
            for idx, t in enumerate(result.failed_tests, start=1):
                add_paragraph(doc, f"{idx}. {t.name}", bold=True, color="9E1B1B")
                add_paragraph(
                    doc,
                    f"Motivo registrado: {t.message or 'Não informado'}",
                    size=10.1,
                )
        else:
            add_paragraph(doc, "Nenhuma falha identificada.", size=10.3)

        # ---- Section 4: technical conclusion ----
        add_section_title(doc, "4. Conclusão técnica")
        add_paragraph(
            doc,
            f"Com base no XML de evidência processado, a conclusão técnica automática "
            f"é {decision.label}. "
            "Este relatório técnico serve como suporte à decisão administrativa e "
            "à emissão da certidão oficial.",
            size=10.5,
        )

        # ---- Decision reasoning (audit trail) ----
        if decision.reasons:
            add_section_title(doc, "5. Rastreabilidade das regras aplicadas")
            for line in decision.reasons:
                add_paragraph(doc, line, size=9.8, color="444444", after=2)

        report_docx.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(report_docx))
        _log.info("Technical report DOCX saved to %s", report_docx)

    @staticmethod
    def _add_tests_table(doc: Document, result: ExecutionResult) -> None:
        """Append the per-test-case summary table to the document."""
        table = doc.add_table(rows=1, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        table.autofit = False

        widths    = [Cm(8.2), Cm(2.1), Cm(2.1), Cm(3.3)]
        headers   = ["Caso de teste", "Status", "Tempo (s)", "Observação"]

        # Header row
        for i, header in enumerate(headers):
            table.rows[0].cells[i].width = widths[i]
            shade_cell(table.rows[0].cells[i], "D9E8F5")
            set_cell_text(table.rows[0].cells[i], header, bold=True, align="center")

        # Data rows
        for test in result.tests:
            row = table.add_row().cells
            # Use the failure message as observation; fall back to doc string.
            obs = test.message if test.message else test.doc
            obs = short(obs or "-", 95)
            values = [test.name, test.status, test.elapsed or "-", obs]

            for i, value in enumerate(values):
                row[i].width = widths[i]
                set_cell_text(
                    row[i],
                    str(value),
                    align="center" if i in (1, 2) else "left",
                    color="9E1B1B" if (i == 1 and str(value) == "FAIL") else None,
                )

    @classmethod
    def convert_to_pdf(cls, docx_path: Path, pdf_path: Path) -> None:
        """
        Convert the report .docx to PDF via LibreOffice headless.

        Identical to CertificateService.convert_to_pdf — extracted here
        to keep each service self-contained.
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
        expected = out_dir / (docx_path.stem + ".pdf")

        if proc.returncode != 0 or not expected.exists():
            raise RuntimeError(
                f"LibreOffice PDF conversion failed for {docx_path}.\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )

        if expected != pdf_path:
            if pdf_path.exists():
                pdf_path.unlink()
            expected.rename(pdf_path)

        _log.info("Report PDF saved to %s", pdf_path)
