"""
models/execution_result.py
--------------------------
Data models that represent the parsed content of a Robot Framework output.xml file.

These are plain Python dataclasses – intentionally free of any external ORM or
heavy serialisation dependency so that they can be instantiated from multiple
sources (XML, JSON, unit test fixtures).

Key structures:
  - TestCase   : a single test case with its pass/fail outcome and timing.
  - ExecutionResult : the full context of one Robot Framework execution run,
                      including the test suite name, all test cases, and the
                      aggregated statistics extracted from <statistics/total>.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class TestCase:
    """Represents one Robot Framework <test> element."""

    # Unique identifier assigned by Robot Framework (e.g. "s1-s1-t1")
    test_id: str

    # Human-readable test name as defined in the .robot file
    name: str

    # Final execution status: "PASS", "FAIL", or "SKIP"
    status: str

    # Wall-clock duration reported by Robot Framework (seconds as float string)
    elapsed: str

    # ISO-8601 start timestamp taken from the <status> element
    start: str

    # Error or assertion message logged on failure; empty string if none
    message: str

    # Documentation string attached to the test via the [Documentation] tag
    doc: str

    @property
    def passed(self) -> bool:
        """Convenience accessor: True when the test ended with PASS."""
        return self.status == "PASS"

    @property
    def failed(self) -> bool:
        """Convenience accessor: True when the test ended with FAIL."""
        return self.status == "FAIL"

    @property
    def skipped(self) -> bool:
        """Convenience accessor: True when the test was skipped."""
        return self.status == "SKIP"


@dataclass
class ExecutionResult:
    """
    Aggregated result of a single Robot Framework test run.

    Parsed directly from the top-level <robot> element and its descendant
    <statistics/total> block in the output.xml.
    """

    # String such as "Robot 7.4.1 (Python 3.12.3 on linux)"
    generator: str

    # ISO-8601 timestamp of when the run file was generated
    generated: str

    # XML schema version used by this output file (e.g. "5")
    schema_version: str

    # Name of the top-level or first nested test suite
    suite_name: str

    # All individual test cases found anywhere in the XML tree
    tests: List[TestCase] = field(default_factory=list)

    # SHA-256 hex digest of the raw output.xml bytes (used for integrity checks)
    xml_sha256: str = ""

    # Absolute or relative path to the XML file that was parsed
    xml_file: str = ""

    # ---- aggregated counters (populated by the parser) ----
    total: int = 0
    passed_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    overall_status: str = "UNKNOWN"   # "PASS" or "FAIL"

    # ---- derived lists (populated after parsing) ----
    @property
    def failed_tests(self) -> List[TestCase]:
        """Returns only the test cases that ended with FAIL."""
        return [t for t in self.tests if t.failed]

    @property
    def passed_tests(self) -> List[TestCase]:
        """Returns only the test cases that ended with PASS."""
        return [t for t in self.tests if t.passed]

    @property
    def skipped_tests(self) -> List[TestCase]:
        """Returns only the test cases that were skipped."""
        return [t for t in self.tests if t.skipped]

    def summary_dict(self) -> dict:
        """
        Returns a plain dictionary matching the legacy 'summary' key used by
        the original generate_br_utm_certidao_v4.py, ensuring backward
        compatibility with code that expects the old shape.
        """
        return {
            "total": self.total,
            "pass": self.passed_count,
            "fail": self.failed_count,
            "skip": self.skipped_count,
            "status": self.overall_status,
        }
