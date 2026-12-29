# BR-UTM Certifier

Automated generation of digitally signable USS compliance certificates and technical evaluation reports from Robot Framework test results.

> **Relationship to [br-utm-certidao](https://github.com/fabianofcn/br-utm-certidao):** this project is a modular rewrite of `br-utm-certidao`, organized as a proper Python package with a configurable decision engine. The two repositories currently coexist; `br-utm-certidao` keeps its original auto-signing flow, while this one is the actively evolving codebase. Pick one as the system of record for new work to avoid duplicated maintenance.

---

## What it does

1. Parses any Robot Framework `output.xml` file
2. Applies configurable decision rules (APPROVED / REJECTED / APPROVED WITH OBSERVATIONS)
3. Generates an **Official Certificate** (DOCX + PDF) with QR code and authenticity code
4. Generates a **Technical Report** (DOCX + PDF) with full test trace
5. Writes a **signature-preparation sidecar** (JSON) ready for ICP-Brasil PAdES signing
6. Writes an **audit JSON** with all hashes and traceability fields

---

## Project structure

```
br_utm_certifier/
├── app/
│   ├── cli.py          # Command-line interface (argparse)
│   ├── config.py       # Configuration from env vars / .env
│   └── main.py         # Orchestration pipeline
├── exporters/
│   └── pdf_exporter.py # DOCX → PDF via LibreOffice headless
├── models/
│   ├── certificate.py  # CertificateMetadata dataclass
│   ├── decision.py     # Decision + DecisionOutcome enum
│   └── execution_result.py  # ExecutionResult + TestCase dataclasses
├── parsers/
│   └── robot_xml_parser.py  # Parses output.xml → ExecutionResult
├── rules/
│   ├── decision_engine.py   # Evaluates rules against ExecutionResult
│   └── default_rules.json   # Default ruleset (edit to customise)
├── services/
│   ├── certificate_service.py  # Builds the certificate DOCX
│   ├── docx_helpers.py         # Shared Word formatting helpers
│   ├── hash_service.py         # SHA-256 helpers
│   ├── logo_service.py         # Procedural logo PNG generator
│   ├── qr_service.py           # QR code PNG generator
│   ├── report_service.py       # Builds the technical report DOCX
│   └── signature_service.py    # Signature preparation / pyHanko signing
├── tests/
│   ├── test_parser.py          # Unit tests for the XML parser
│   └── test_decision_engine.py # Unit tests for the decision engine
├── utils/
│   ├── identifiers.py  # cert_number / public_code / URL generators
│   └── logger.py       # Logging configuration
├── output/             # Generated documents land here (git-ignored)
├── requirements.txt
├── run_demo.py         # One-click demo script
└── README.md
```

---

## Prerequisites

### System dependencies

| Dependency | Purpose | Required |
|-----------|---------|---------|
| **Python 3.11+** | Runtime | Yes |
| **LibreOffice** | DOCX → PDF conversion | Yes |
| **pip** | Python package manager | Yes |

### LibreOffice installation

**Ubuntu / Debian / Linux Mint:**
```bash
sudo apt update && sudo apt install -y libreoffice
```

**Fedora / RHEL / CentOS:**
```bash
sudo dnf install -y libreoffice
```

**Windows:**
Download and install from https://www.libreoffice.org/download/download-libreoffice/  
After installation, ensure `soffice.exe` is on the system PATH, or add it manually:
```
C:\Program Files\LibreOffice\program
```

**macOS:**
```bash
brew install --cask libreoffice
```

---

## Installation

### Option A — Local environment (Linux / macOS)

```bash
# 1. Clone or copy the project
cd /path/to/br_utm_certifier

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. (Optional) Verify LibreOffice is available
soffice --version
```

### Option B — Windows (PowerShell)

```powershell
# 1. Open PowerShell in the project folder
cd C:\path\to\br_utm_certifier

# 2. Create a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. (Optional) Verify LibreOffice is available
soffice --version
```

### Option C — PyCharm IDE (Linux or Windows)

1. Open PyCharm → **File → Open** → select the `br_utm_certifier` folder
2. PyCharm will detect the project. Go to **File → Settings → Project → Python Interpreter**
3. Click the gear icon → **Add Interpreter → Add Local Interpreter → Virtualenv** → **New**
4. Set base interpreter to **Python 3.11** (or higher) → **OK**
5. Open the built-in terminal (**View → Tool Windows → Terminal**) and run:
   ```bash
   pip install -r requirements.txt
   ```
6. Mark the project root as **Sources Root**: right-click the `br_utm_certifier` folder → **Mark Directory as → Sources Root**

---

## Usage

### Quick demo (uses the bundled sample output.xml)

```bash
python run_demo.py
```

Generated files appear in `./output/`.

---

### Command-line interface

```bash
# Minimal — auto-derives output paths
python -m app.cli --xml /path/to/output.xml --uss-nome "Acme USS Ltda" --uss-id "12.345.678/0001-90"

# Full example
python -m app.cli \
  --xml /path/to/output.xml \
  --uss-nome "Acme USS Ltda" \
  --uss-id "12.345.678/0001-90" \
  --ambiente "Homologação" \
  --escopo "Planejamento de Voo e Conformidade de Rotas" \
  --norma-perfil "ASTM F3548-21" \
  --output-dir ./saida \
  --verification-base-url https://br-utm.gov.br/certidoes
```

**All CLI arguments:**

| Argument | Default | Description |
|---------|---------|-------------|
| `--xml` | *(required)* | Path to Robot Framework `output.xml` |
| `--uss-nome` | USS não informado | Commercial name of the USS |
| `--uss-id` | USS não informado | Technical ID / CNPJ of the USS |
| `--ambiente` | não informado | Evaluation environment (Sandbox, Produção …) |
| `--escopo` | não informado | Functional scope of the evaluation |
| `--norma-perfil` | ASTM F3548-21 … | Applicable regulatory norm |
| `--output-dir` | `./output` | Directory for all generated files |
| `--cert-docx` | *(auto)* | Custom path for certificate .docx |
| `--cert-pdf` | *(auto)* | Custom path for certificate .pdf |
| `--report-docx` | *(auto)* | Custom path for technical report .docx |
| `--report-pdf` | *(auto)* | Custom path for technical report .pdf |
| `--out-json` | *(auto)* | Custom path for audit JSON |
| `--certidao-numero` | *(auto)* | Override the serial number |
| `--verification-base-url` | https://br-utm.gov.br/certidoes | Verification portal base URL |
| `--signed-pdf` | *(none)* | Pre-signed PDF to hash and record |
| `--rules` | *(built-in)* | Path to a custom JSON ruleset |

---

### Import as a Python library

```python
from pathlib import Path
from app.main import generate

result = generate(
    xml_path=Path("output.xml"),
    uss_nome="Acme USS Ltda",
    uss_id="12.345.678/0001-90",
    ambiente="Sandbox",
    escopo="Planejamento de Voo",
)

print(result["resultado_final"])   # APROVADO or REPROVADO
print(result["cert_pdf"])          # path to the generated certificate PDF
```

---

## Configuration via .env file

Create a `.env` file in the project root to avoid repeating arguments:

```dotenv
BR_UTM_OUTPUT_DIR=./saida
BR_UTM_VERIFICATION_URL=https://br-utm.gov.br/certidoes
BR_UTM_CERT_PREFIX=BR-UTM-CERT
BR_UTM_LOG_LEVEL=INFO
```

---

## Customising decision rules

Edit `rules/default_rules.json`:

```json
{
  "ruleset_name": "My Custom Rules",
  "rules": [
    {
      "id": "R001",
      "type": "mandatory_keyword_match",
      "mandatory_keywords": ["critical", "mandatory"]
    },
    {
      "id": "R002",
      "type": "optional_failure_downgrades_to_obs",
      "enabled": true
    },
    {
      "id": "R003",
      "type": "empty_run_rejected",
      "enabled": true
    }
  ]
}
```

- `mandatory_keywords`: Tests whose names contain any of these strings are mandatory. Leave `[]` to treat **all** tests as mandatory (strictest mode).
- `optional_failure_downgrades_to_obs`: When `true`, failures in optional tests produce APPROVED WITH OBSERVATIONS instead of REJECTED.

---

## Digital signature (ICP-Brasil / PAdES)

After generation, the certificate PDF is **ready for signing** but not yet signed. Two workflows are supported:

### Workflow A — Manual signing (default)

A `.signature_prep.json` sidecar is automatically created next to the certificate PDF. Hand this file and the PDF to your ICP-Brasil signing authority. After signing:
1. Compute the SHA-256 of the signed PDF
2. Record it in the audit JSON under `cert_pdf_sha256_before_signing`

### Workflow B — Automated signing (pyHanko)

1. Install the optional signing dependencies:
   ```bash
   pip install pyhanko pyhanko-certvalidator
   ```
2. Call `SignatureService.sign_pdf()` programmatically:
   ```python
   from services.signature_service import SignatureService
   from pathlib import Path

   signed = SignatureService.sign_pdf(
       pdf_path=Path("output/certidao.pdf"),
       p12_path=Path("/path/to/certificado.p12"),
       passphrase=b"minha_senha",
       signed_pdf_path=Path("output/certidao_assinada.pdf"),
       tsa_url="http://timestamp.certisign.com.br",
   )
   ```

---

## Running tests

```bash
# Run all unit tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=. --cov-report=term-missing
```

---

## Generated output files

For each run, the following files are created in `./output/` (or `--output-dir`):

| File | Description |
|------|-------------|
| `certidao_<number>.docx` | Certificate — editable Word document |
| `certidao_<number>.pdf` | Certificate — PDF ready for signing |
| `certidao_<number>.signature_prep.json` | Signature preparation sidecar |
| `relatorio_<number>.docx` | Technical report — editable Word document |
| `relatorio_<number>.pdf` | Technical report — PDF |
| `auditoria_<number>.json` | Full audit record with all hashes |

---

## Troubleshooting

**`soffice: command not found`**  
LibreOffice is not installed or not on PATH. Install it (see Prerequisites above).

**`FileNotFoundError: output.xml`**  
Check the path passed to `--xml`. Use an absolute path to avoid confusion.

**`ImportError: No module named 'docx'`**  
The virtual environment is not activated, or `pip install -r requirements.txt` was not run. Activate the venv and reinstall.

**PyCharm: "Unresolved reference" errors on models/parsers/etc**  
Right-click the `br_utm_certifier` project root → **Mark Directory as → Sources Root**.

**Windows: `Activate.ps1` script execution blocked**  
Run once in PowerShell (as Administrator):
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## License

This project is developed under the BR-UTM institutional framework.  
All generated documents carry the BR-UTM institutional branding and are intended for official regulatory use.

---

## Documentation (Wiki)

Extended documentation (overview, installation, usage, architecture, decision engine, digital signature, tests, troubleshooting) is maintained in the project [Wiki](https://github.com/fabianofcn/br-utm-certifier/wiki).

## Citation

If this project is used in academic work, reports, research, or derivative systems, please cite the GitHub repository:

```
Nogueira, Fabiano da Cruz. BR-UTM Certifier — Modular USS Compliance Certificate
and Technical Report Generator with Digital Signature. GitHub, 2026.
Available at: https://github.com/fabianofcn/br-utm-certifier
```

BibTeX:
```bibtex
@software{nogueira2026brutmcertifier,
  author    = {Nogueira, Fabiano da Cruz},
  title     = {BR-UTM Certifier — Modular USS Compliance Certificate and Technical Report Generator with Digital Signature},
  year      = {2026},
  publisher = {GitHub},
  url       = {https://github.com/fabianofcn/br-utm-certifier}
}
```

