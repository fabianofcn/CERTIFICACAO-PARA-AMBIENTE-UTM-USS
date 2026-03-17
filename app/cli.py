"""
app/cli.py
----------
Command-line interface for the BR-UTM Certifier.

Built with Python's standard ``argparse`` library so that no extra
dependencies are needed beyond the main requirements.

Usage examples
--------------
Basic run (minimal arguments):
    python -m app.cli --xml output.xml --uss-nome "Acme USS Ltda" --uss-id "12.345.678/0001-90"

Full run with all options:
    python -m app.cli \\
        --xml output.xml \\
        --uss-nome "Acme USS Ltda" \\
        --uss-id "12.345.678/0001-90" \\
        --ambiente "Homologação" \\
        --escopo "Planejamento de Voo e Conformidade de Rotas" \\
        --norma-perfil "ASTM F3548-21" \\
        --cert-docx out/certidao.docx \\
        --cert-pdf  out/certidao.pdf \\
        --report-docx out/relatorio.docx \\
        --report-pdf  out/relatorio.pdf \\
        --out-json out/auditoria.json \\
        --certidao-numero BR-UTM-CERT-20260317-000001 \\
        --verification-base-url https://br-utm.gov.br/certidoes

Running as a module (from project root):
    python -m app.cli --xml output.xml --uss-nome "Demo USS"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.config import AppConfig
from app.main import generate


def _build_parser() -> argparse.ArgumentParser:
    """Construct and return the argument parser."""
    ap = argparse.ArgumentParser(
        prog="br_utm_certifier",
        description=(
            "BR-UTM USS Certifier — Generates a digitally signable compliance "
            "certificate and technical report from a Robot Framework output.xml."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # ---- required arguments ----
    ap.add_argument(
        "--xml",
        required=True,
        metavar="FILE",
        help="Path to the Robot Framework output.xml evidence file.",
    )

    # ---- USS identification ----
    ap.add_argument("--uss-nome",  default="USS não informado", help="Commercial name of the USS.")
    ap.add_argument("--uss-id",    default="USS não informado", help="Technical ID / CNPJ of the USS.")
    ap.add_argument("--ambiente",  default="não informado",     help="Evaluation environment label.")
    ap.add_argument("--escopo",    default="não informado",     help="Functional scope of the evaluation.")
    ap.add_argument(
        "--norma-perfil",
        default="ASTM F3548-21 / Planejamento de voo USS",
        help="Applicable regulatory norm and profile.",
    )

    # ---- output paths (all optional — auto-derived if omitted) ----
    ap.add_argument("--cert-docx",   default=None, metavar="FILE", help="Destination .docx for the certificate.")
    ap.add_argument("--cert-pdf",    default=None, metavar="FILE", help="Destination .pdf for the certificate.")
    ap.add_argument("--report-docx", default=None, metavar="FILE", help="Destination .docx for the technical report.")
    ap.add_argument("--report-pdf",  default=None, metavar="FILE", help="Destination .pdf for the technical report.")
    ap.add_argument("--out-json",    default=None, metavar="FILE", help="Destination .json for the audit record.")
    ap.add_argument("--output-dir",  default=None, metavar="DIR",  help="Output directory (overrides BR_UTM_OUTPUT_DIR env var).")

    # ---- optional overrides ----
    ap.add_argument(
        "--certidao-numero",
        default=None,
        help="Override the auto-generated certificate serial number.",
    )
    ap.add_argument(
        "--verification-base-url",
        default=None,
        help="Base URL for the public verification portal (overrides env var).",
    )
    ap.add_argument(
        "--signed-pdf",
        default=None,
        metavar="FILE",
        help="Path to an already-signed PDF (to record its hash in the certificate).",
    )
    ap.add_argument(
        "--rules",
        default=None,
        metavar="FILE",
        help="Path to a custom JSON decision ruleset (overrides the built-in default).",
    )

    # ---- digital signature (optional) ----
    ap.add_argument(
        "--p12",
        default=None,
        metavar="FILE",
        help=(
            "PKCS#12 (.p12) certificate file for automated PAdES signing. "
            "Requires pyHanko: pip install pyhanko pyhanko-certvalidator"
        ),
    )
    ap.add_argument(
        "--p12-senha",
        default="",
        metavar="SENHA",
        help="Passphrase for the --p12 file (default: empty string).",
    )
    ap.add_argument(
        "--tsa-url",
        default=None,
        metavar="URL",
        help=(
            "RFC 3161 timestamp authority URL for the PAdES signature. "
            "Default: http://timestamp.certisign.com.br"
        ),
    )

    return ap


def main(argv=None) -> int:
    """
    CLI entry point.

    Parameters
    ----------
    argv : list | None
        Argument list (defaults to sys.argv[1:] when None).

    Returns
    -------
    int
        Exit code: 0 on success, non-zero on failure.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    xml_path = Path(args.xml)
    if not xml_path.exists():
        print(f"ERROR: XML file not found: {xml_path}", file=sys.stderr)
        return 2

    # Load base config from environment, then apply CLI overrides.
    cfg = AppConfig.load()
    if args.output_dir:
        cfg.output_dir = Path(args.output_dir)
    if args.verification_base_url:
        cfg.verification_base_url = args.verification_base_url
    if args.rules:
        cfg.rules_path = Path(args.rules)

    try:
        generate(
            xml_path=xml_path,
            uss_nome=args.uss_nome,
            uss_id=args.uss_id,
            ambiente=args.ambiente,
            escopo=args.escopo,
            norma_perfil=args.norma_perfil,
            cert_docx=Path(args.cert_docx)   if args.cert_docx   else None,
            cert_pdf=Path(args.cert_pdf)      if args.cert_pdf    else None,
            report_docx=Path(args.report_docx) if args.report_docx else None,
            report_pdf=Path(args.report_pdf)  if args.report_pdf  else None,
            out_json=Path(args.out_json)      if args.out_json    else None,
            certidao_numero=args.certidao_numero,
            signed_pdf_path=Path(args.signed_pdf) if args.signed_pdf else None,
            p12_path=Path(args.p12)          if args.p12         else None,
            p12_passphrase=args.p12_senha.encode() if args.p12_senha else b"",
            tsa_url=args.tsa_url,
            cfg=cfg,
        )
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
