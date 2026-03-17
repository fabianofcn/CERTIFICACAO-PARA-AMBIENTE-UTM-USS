"""
models/certificate.py
---------------------
Holds all the metadata that is stamped onto both the official certificate
and the companion technical report.

CertificateMetadata is constructed once per generation run and then passed
to every builder (certificate_service, report_service, signature_service)
so that information is consistent across all output files.

Fields
------
cert_number         : Unique traceability identifier (e.g. BR-UTM-CERT-20260317-143055).
public_code         : Short, human-typeable authenticity code (e.g. BRU-ABC123-DEF456-GHI789).
verification_url    : Full URL at which the certificate can be independently verified.
uss_nome            : Registered commercial or institutional name of the USS being evaluated.
uss_id              : Technical identifier / CNPJ / system ID of the USS.
ambiente            : Deployment environment label (e.g. "Sandbox", "Homologação", "Produção").
escopo              : Functional scope of the evaluation (e.g. "Planejamento de Voo").
norma_perfil        : Regulatory norm and profile applied (e.g. "ASTM F3548-21").
issued_at           : Brazilian local timestamp string at the moment of document generation.
xml_sha256          : SHA-256 hex digest of the source output.xml evidence file.
signed_pdf_sha256   : SHA-256 of the signed PDF file (populated after signature, or a placeholder).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CertificateMetadata:
    """All document-header fields shared between the certificate and the report."""

    cert_number: str
    public_code: str
    verification_url: str
    uss_nome: str
    uss_id: str
    ambiente: str
    escopo: str
    norma_perfil: str
    issued_at: str           # formatted as "DD/MM/YYYY HH:MM:SS" (Brazil local time)
    xml_sha256: str
    signed_pdf_sha256: str = "PENDENTE - preencher após assinatura digital"
