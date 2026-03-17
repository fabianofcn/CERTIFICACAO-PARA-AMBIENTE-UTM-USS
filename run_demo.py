"""
run_demo.py
-----------
Quick-start demo script.

Runs the full BR-UTM certification pipeline against the sample output.xml
bundled in the Downloads folder and places all generated documents in the
./output/ directory.

Usage (from the project root):
    python run_demo.py

The script is functionally equivalent to running:
    python -m app.cli --xml <path_to_output.xml> --uss-nome "Demo USS"
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running from the project root without installing the package.
sys.path.insert(0, str(Path(__file__).parent))

from app.main import generate

# ---- Path to the sample Robot Framework output ----
# Adjust this path if your output.xml is in a different location.
XML_PATH = Path(
    "/home/fabianofcn/Downloads/br_utm_certifier_prompt/output.xml"
)

# ---- USS metadata for the demo certificate ----
USS_NOME    = "Demo USS Provider Ltda"
USS_ID      = "00.000.000/0001-00"
AMBIENTE    = "Sandbox BR-UTM"
ESCOPO      = "Criação e Gestão de Planos de Voo"
NORMA       = "ASTM F3548-21 / BR-UTM Perfil v1"

# ---- Output directory ----
OUTPUT_DIR  = Path(__file__).parent / "output"


def main() -> int:
    if not XML_PATH.exists():
        print(f"ERROR: Sample XML not found at {XML_PATH}", file=sys.stderr)
        print("Please update XML_PATH in run_demo.py.", file=sys.stderr)
        return 2

    result = generate(
        xml_path=XML_PATH,
        uss_nome=USS_NOME,
        uss_id=USS_ID,
        ambiente=AMBIENTE,
        escopo=ESCOPO,
        norma_perfil=NORMA,
    )

    print(f"\nDecision  : {result['resultado_final']}")
    print(f"Passed    : {result['summary']['pass']}")
    print(f"Failed    : {result['summary']['fail']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
