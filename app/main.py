"""
app/main.py
-----------
Core application orchestrator: the ``generate`` function wires together all
the layers (parser → decision engine → document builders → PDF exporter →
signature service) and returns a structured result dictionary.

This module is intentionally free of CLI-specific code (argparse / typer);
it can be imported and called from tests, Jupyter notebooks, or other scripts
as well as from the CLI entry point in cli.py.

Typical call sequence
---------------------
1.  ``RobotXMLParser.parse(xml_path)``          → ExecutionResult
2.  ``DecisionEngine.evaluate(result)``         → Decision
3.  ``CertificateMetadata(...)``  (identifiers) → CertificateMetadata
4.  ``LogoService.generate_logo_png(...)``      → logo PNG
5.  ``QRService.make_qr_png(...)``              → QR PNG
6.  ``CertificateService.build_docx(...)``      → .docx
7.  ``ReportService.build_docx(...)``           → .docx
8.  ``PDFExporter.convert(...)``  × 2          → .pdf × 2
9.  ``SignatureService.prepare(...)``           → sidecar JSON
10. Write final audit JSON                      → .json
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from app.config import AppConfig
from exporters import PDFExporter
from models.certificate import CertificateMetadata
from parsers import RobotXMLParser
from rules import DecisionEngine
from services.certificate_service import CertificateService
from services.hash_service import HashService
from services.logo_service import LogoService
from services.qr_service import QRService
from services.report_service import ReportService
from services.signature_service import SignatureService
from utils.identifiers import build_verification_url, make_cert_number, make_public_code, now_br
from utils.logger import get_logger

_log = get_logger(__name__)


def generate(
    xml_path: Path,
    # ----- USS metadata -----
    uss_nome: str = "USS não informado",
    uss_id: str = "USS não informado",
    ambiente: str = "não informado",
    escopo: str = "não informado",
    norma_perfil: str = "ASTM F3548-21 / Planejamento de voo USS",
    # ----- output paths -----
    cert_docx: Optional[Path] = None,
    cert_pdf: Optional[Path] = None,
    report_docx: Optional[Path] = None,
    report_pdf: Optional[Path] = None,
    out_json: Optional[Path] = None,
    # ----- optional overrides -----
    certidao_numero: Optional[str] = None,
    signed_pdf_path: Optional[Path] = None,
    # ----- digital signature -----
    p12_path: Optional[Path] = None,
    p12_passphrase: bytes = b"",
    tsa_url: Optional[str] = None,
    # ----- configuration -----
    cfg: Optional[AppConfig] = None,
) -> Dict[str, Any]:
    """
    Execute the full BR-UTM documentation generation pipeline.

    All output paths are optional; when not supplied the function derives
    them automatically under ``cfg.output_dir``.

    Parameters
    ----------
    xml_path        : Path  – Robot Framework output.xml file to process.
    uss_nome        : str   – Commercial name of the USS being evaluated.
    uss_id          : str   – Technical identifier / CNPJ of the USS.
    ambiente        : str   – Evaluation environment (Sandbox, Produção, …).
    escopo          : str   – Functional scope label.
    norma_perfil    : str   – Applicable regulatory norm.
    cert_docx       : Path  – Destination for certificate .docx (auto if None).
    cert_pdf        : Path  – Destination for certificate .pdf  (auto if None).
    report_docx     : Path  – Destination for report .docx     (auto if None).
    report_pdf      : Path  – Destination for report .pdf      (auto if None).
    out_json        : Path  – Destination for audit JSON        (auto if None).
    certidao_numero : str   – Override the auto-generated serial number.
    signed_pdf_path : Path  – Pre-existing signed PDF to hash (optional).
    cfg             : AppConfig – If None, loaded from environment variables.

    Returns
    -------
    dict
        Audit record containing all document paths, hashes, and the final
        compliance decision.
    """
    # Load configuration from the environment if not explicitly provided.
    if cfg is None:
        cfg = AppConfig.load()

    out_base = cfg.output_dir
    out_base.mkdir(parents=True, exist_ok=True)

    # ---- Step 1: Parse the Robot Framework XML evidence file ----
    _log.info("Parsing XML: %s", xml_path)
    result = RobotXMLParser.parse(xml_path)
    _log.info(
        "Parsed %d test(s) — %d passed, %d failed, %d skipped",
        result.total, result.passed_count, result.failed_count, result.skipped_count,
    )

    # ---- Step 2: Apply the decision rules ----
    rules_path = cfg.rules_path or (Path(__file__).parent.parent / "rules" / "default_rules.json")
    engine = DecisionEngine.from_json(rules_path)
    decision = engine.evaluate(result)
    _log.info("Decision: %s  (ruleset: %s)", decision.label, decision.rule_set_name)

    # ---- Step 3: Generate traceability identifiers ----
    cert_number = certidao_numero or make_cert_number(cfg.cert_prefix)
    public_code = make_public_code(cert_number, uss_id, result.xml_sha256)
    verification_url = build_verification_url(
        cfg.verification_base_url, cert_number, public_code
    )
    signed_sha256 = HashService.sha256_or_placeholder(signed_pdf_path)

    meta = CertificateMetadata(
        cert_number=cert_number,
        public_code=public_code,
        verification_url=verification_url,
        uss_nome=uss_nome,
        uss_id=uss_id,
        ambiente=ambiente,
        escopo=escopo,
        norma_perfil=norma_perfil,
        issued_at=now_br(),
        xml_sha256=result.xml_sha256,
        signed_pdf_sha256=signed_sha256,
    )

    # ---- Step 4: Build logo and QR code in a temporary directory ----
    # Using a temporary directory ensures that intermediate image assets are
    # cleaned up automatically after the run, regardless of success or failure.
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        logo_path = tmp_path / "br_utm_logo.png"
        qr_path   = tmp_path / "br_utm_qr.png"

        _log.info("Generating logo and QR code …")
        LogoService.generate_logo_png(logo_path)
        QRService.make_qr_png(verification_url, qr_path)

        # ---- Step 5: Build certificate document ----
        c_docx = cert_docx   or (out_base / f"certidao_{cert_number}.docx")
        c_pdf  = cert_pdf    or (out_base / f"certidao_{cert_number}.pdf")
        r_docx = report_docx or (out_base / f"relatorio_{cert_number}.docx")
        r_pdf  = report_pdf  or (out_base / f"relatorio_{cert_number}.pdf")
        j_out  = out_json    or (out_base / f"auditoria_{cert_number}.json")

        _log.info("Building certificate DOCX …")
        CertificateService.build_docx(
            result=result,
            meta=meta,
            decision=decision,
            cert_docx=c_docx,
            logo_path=logo_path,
            qr_path=qr_path,
        )

        # ---- Step 6: Build technical report document ----
        _log.info("Building technical report DOCX …")
        ReportService.build_docx(
            result=result,
            meta=meta,
            decision=decision,
            report_docx=r_docx,
            logo_path=logo_path,
        )

    # ---- Step 7: Convert both documents to PDF ----
    _log.info("Exporting certificate to PDF …")
    PDFExporter.convert(c_docx, c_pdf)

    _log.info("Exporting report to PDF …")
    PDFExporter.convert(r_docx, r_pdf)

    # ---- Step 8: Prepare signature sidecar for the certificate PDF ----
    sig_info = SignatureService.prepare(c_pdf, meta)
    _log.info("Signature preparation complete. SHA-256: %s", sig_info["pdf_sha256_before_signing"])

    # ---- Step 8b: Apply automated PAdES signature if a .p12 was provided ----
    signed_cert_pdf: Optional[Path] = None
    signed_sha256_after: Optional[str] = None

    if p12_path is not None:
        from services.signature_service import DEFAULT_TSA_URL
        effective_tsa = tsa_url or DEFAULT_TSA_URL
        signed_cert_pdf = c_pdf.with_name(c_pdf.stem + "_ASSINADO" + c_pdf.suffix)
        _log.info("Applying PAdES signature → %s", signed_cert_pdf)
        try:
            SignatureService.sign_pdf(
                pdf_path=c_pdf,
                p12_path=p12_path,
                passphrase=p12_passphrase,
                signed_pdf_path=signed_cert_pdf,
                tsa_url=effective_tsa,
            )
            from services.hash_service import HashService as _HS
            signed_sha256_after = _HS.sha256_file(signed_cert_pdf)
            _log.info("Signed certificate PDF: %s  SHA-256: %s", signed_cert_pdf, signed_sha256_after)
            print(f"  Signed PDF   : {signed_cert_pdf}")
        except Exception as exc:  # noqa: BLE001
            _log.error("Signing failed: %s", exc)
            print(f"  WARNING: Signing failed — {exc}", flush=True)
            signed_cert_pdf = None

    # ---- Step 9: Write the final audit JSON ----
    audit = {
        "certidao_numero": cert_number,
        "codigo_publico_autenticidade": public_code,
        "verification_url": verification_url,
        "resultado_final": decision.label,
        "rule_set": decision.rule_set_name,
        "xml_sha256": result.xml_sha256,
        "summary": result.summary_dict(),
        "failed_tests": [
            {"name": t.name, "message": t.message} for t in result.failed_tests
        ],
        "cert_docx": str(c_docx),
        "cert_pdf": str(c_pdf),
        "report_docx": str(r_docx),
        "report_pdf": str(r_pdf),
        "cert_pdf_sha256_before_signing": sig_info["pdf_sha256_before_signing"],
        "cert_pdf_assinado": str(signed_cert_pdf) if signed_cert_pdf else None,
        "cert_pdf_assinado_sha256": signed_sha256_after,
        "assinatura_digital": "PAdES-B (pyHanko)" if signed_cert_pdf else "AWAITING_SIGNATURE",
        "ready_for_signature": signed_cert_pdf is None,
        "issued_at": meta.issued_at,
    }

    j_out.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    _log.info("Audit JSON written to %s", j_out)

    # Print a human-readable summary to stdout.
    print("\n" + "=" * 62)
    print("  BR-UTM Certification — Generation Complete")
    print("=" * 62)
    print(f"  Certificate  : {c_pdf}")
    if signed_cert_pdf:
        print(f"  Cert Assinado: {signed_cert_pdf}  ✔ PAdES")
    print(f"  Tech Report  : {r_pdf}")
    print(f"  Cert Number  : {cert_number}")
    print(f"  Public Code  : {public_code}")
    print(f"  Decision     : {decision.label}")
    print(f"  Assinatura   : {'PAdES-B (pyHanko)' if signed_cert_pdf else 'AWAITING_SIGNATURE'}")
    print(f"  Audit JSON   : {j_out}")
    print("=" * 62 + "\n")

    return audit
