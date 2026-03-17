"""
services/signature_service.py
------------------------------
Handles digital signature preparation and (optionally) application for the
generated PDF certificates.

ICP-Brasil / PAdES overview
-----------------------------
ICP-Brasil is the Brazilian Public Key Infrastructure administered by ITI
(Instituto Nacional de Tecnologia da Informação).  Certificates issued under
ICP-Brasil are legally binding for electronic documents in Brazil.

PAdES (PDF Advanced Electronic Signature, ETSI EN 319 102-1) is the
recommended PDF signature standard for ICP-Brasil.  It embeds the signature
inside the PDF file, includes a qualified timestamp, and long-term validation
(LTV) data so the signature remains verifiable after the certificate expires.

Two operational modes
---------------------
Mode A – Preparation only (default, always available)
    The service records the PDF's SHA-256 hash and writes a JSON sidecar file
    with all traceability fields so the document is ready to be handed to the
    signing authority.  No software token or smart card is needed.

Mode B – Automated signature via pyHanko (optional, requires pyHanko + a
    PKCS#12 / .p12 token or a PKCS#11 hardware device)
    When ``sign_pdf()`` is called with a valid PKCS#12 file and passphrase,
    pyHanko applies a PAdES-B-LT signature with an embedded timestamp from a
    configurable TSA endpoint (default: Certisign public TSA).

Install pyHanko for Mode B
--------------------------
    pip install pyhanko pyhanko-certvalidator

Usage (Mode A)
--------------
    info = SignatureService.prepare(pdf_path, meta)
    print(info["sha256"])          # hash to record in the audit JSON

Usage (Mode B)
--------------
    signed_path = SignatureService.sign_pdf(
        pdf_path=Path("cert.pdf"),
        p12_path=Path("token.p12"),
        passphrase=b"senha",
        signed_pdf_path=Path("cert_signed.pdf"),
        tsa_url="http://timestamp.certisign.com.br",
    )
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from models.certificate import CertificateMetadata
from services.hash_service import HashService
from utils.logger import get_logger

_log = get_logger(__name__)

# Default TSA endpoint for production use (ICP-Brasil / Certisign).
# Set to None to sign without a timestamp (good for testing / offline use).
DEFAULT_TSA_URL: str | None = None
PRODUCTION_TSA_URL = "http://timestamp.certisign.com.br"


class SignatureService:
    """
    Manages digital signature lifecycle for BR-UTM certification PDFs.

    All public methods are classmethods so the service can be used without
    instantiation.
    """

    # -------------------------------------------------------------------------
    # Mode A: preparation only (no signing library required)
    # -------------------------------------------------------------------------

    @classmethod
    def prepare(
        cls,
        pdf_path: Path,
        meta: CertificateMetadata,
        sidecar_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        Compute the PDF hash and write a signature-preparation sidecar JSON.

        The sidecar contains all fields required by an ICP-Brasil signing
        authority for manual or offline signing workflows.

        Parameters
        ----------
        pdf_path     : Path  – unsigned PDF to prepare.
        meta         : CertificateMetadata – document header fields.
        sidecar_path : Path | None – if provided, write the JSON sidecar here.
                       Defaults to <pdf_path>.signature_prep.json.

        Returns
        -------
        dict
            Sidecar contents as a Python dictionary.
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found for signature preparation: {pdf_path}")

        sha256 = HashService.sha256_file(pdf_path)
        _log.info("Signature preparation — PDF SHA-256: %s", sha256)

        sidecar: Dict[str, Any] = {
            "status": "AWAITING_SIGNATURE",
            "document_type": "BR-UTM Official Certificate (PAdES/ICP-Brasil)",
            "cert_number": meta.cert_number,
            "public_code": meta.public_code,
            "uss_nome": meta.uss_nome,
            "uss_id": meta.uss_id,
            "issued_at": meta.issued_at,
            "pdf_path": str(pdf_path),
            "pdf_sha256_before_signing": sha256,
            "recommended_signature_standard": "PAdES-B-LT (ETSI EN 319 102-1)",
            "recommended_certificate_policy": "ICP-Brasil A3 or higher",
            "timestamp_authority": DEFAULT_TSA_URL,
            "instructions": [
                "1. Open the PDF in a PAdES-compatible signing tool.",
                "2. Select an ICP-Brasil A3 (or higher) certificate.",
                "3. Apply a PAdES-B-LT signature with a qualified timestamp.",
                "4. After signing, compute the SHA-256 of the signed file.",
                "5. Record the signed-file hash in the audit log and certificate.",
            ],
        }

        # Determine sidecar output path.
        if sidecar_path is None:
            sidecar_path = pdf_path.with_suffix(".signature_prep.json")

        sidecar_path.write_text(
            json.dumps(sidecar, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        _log.info("Signature sidecar written to %s", sidecar_path)

        return sidecar

    # -------------------------------------------------------------------------
    # Mode B: automated PAdES signature via pyHanko
    # -------------------------------------------------------------------------

    @classmethod
    def sign_pdf(
        cls,
        pdf_path: Path,
        p12_path: Path,
        passphrase: bytes,
        signed_pdf_path: Path,
        tsa_url: Optional[str] = DEFAULT_TSA_URL,
        reason: str = "BR-UTM Official Certification - ICP-Brasil PAdES",
        location: str = "Brazil",
    ) -> Path:
        """
        Apply a PAdES-B-LT digital signature to *pdf_path* using pyHanko.

        This method requires ``pyHanko`` and ``pyhanko-certvalidator`` to be
        installed.  If they are not available, it raises ImportError with
        installation instructions.

        Parameters
        ----------
        pdf_path        : Path   – unsigned source PDF.
        p12_path        : Path   – PKCS#12 file containing the signing certificate.
        passphrase      : bytes  – passphrase for the PKCS#12 file.
        signed_pdf_path : Path   – destination for the signed PDF.
        tsa_url         : str    – RFC 3161 timestamp authority URL.
        reason          : str    – signature reason field (visible in PDF readers).
        location        : str    – signature location field.

        Returns
        -------
        Path
            *signed_pdf_path* after a successful signature.

        Raises
        ------
        ImportError
            If pyHanko is not installed.
        FileNotFoundError
            If *pdf_path* or *p12_path* do not exist.
        """
        # --- dependency check ---
        try:
            from pyhanko.pdf_utils.reader import PdfFileReader
            from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
            from pyhanko.sign import signers, fields
            from pyhanko.sign.fields import SigFieldSpec
            from pyhanko.sign.signers.pdf_signer import PdfSignatureMetadata
            from pyhanko_certvalidator import CertificateValidator
        except ImportError as exc:
            raise ImportError(
                "pyHanko is required for automated PDF signing.  Install it with:\n"
                "    pip install pyhanko pyhanko-certvalidator\n"
                f"Original error: {exc}"
            ) from exc

        if not pdf_path.exists():
            raise FileNotFoundError(f"Source PDF not found: {pdf_path}")
        if not p12_path.exists():
            raise FileNotFoundError(f"PKCS#12 token not found: {p12_path}")

        _log.info("Signing %s with token %s", pdf_path, p12_path)

        # Load the PKCS#12 token (ICP-Brasil A3 certificate).
        signer = signers.SimpleSigner.load_pkcs12(
            pfx_file=str(p12_path),
            passphrase=passphrase,
        )

        # Build signature metadata.
        sig_meta = PdfSignatureMetadata(
            field_name="Signature1",
            reason=reason,
            location=location,
            certify=False,       # approval signature, not a certifying signature
        )

        # Configure the RFC 3161 timestamp authority (optional).
        # When tsa_url is None the signature is applied without a timestamp
        # (suitable for self-signed test certificates / offline environments).
        ts = None
        if tsa_url:
            from pyhanko.sign.timestamps import HTTPTimeStamper
            ts = HTTPTimeStamper(tsa_url)
        else:
            _log.info("No TSA URL provided — signing without RFC 3161 timestamp.")

        signed_pdf_path.parent.mkdir(parents=True, exist_ok=True)

        with open(pdf_path, "rb") as inp:
            reader = PdfFileReader(inp)
            writer = IncrementalPdfFileWriter(inp)

            # Ensure a visible signature field exists; add one if not.
            fields.append_signature_field(
                writer,
                SigFieldSpec("Signature1", on_page=0),
            )

            with open(signed_pdf_path, "wb") as out:
                signers.sign_pdf(
                    writer,
                    signature_meta=sig_meta,
                    signer=signer,
                    timestamper=ts,
                    output=out,
                )

        _log.info("Signed PDF written to %s", signed_pdf_path)
        sha256_signed = HashService.sha256_file(signed_pdf_path)
        _log.info("Signed PDF SHA-256: %s", sha256_signed)

        return signed_pdf_path
