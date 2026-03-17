"""
tests/test_parser.py
--------------------
Unit tests for the RobotXMLParser that verify correct extraction of
execution results from Robot Framework output.xml files.

Run with:
    pytest tests/test_parser.py -v
or from the project root:
    python -m pytest
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from parsers import RobotXMLParser


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

def _write_xml(tmp_path: Path, content: str) -> Path:
    """Write an XML string to a temp file and return its path."""
    p = tmp_path / "output.xml"
    p.write_text(textwrap.dedent(content), encoding="utf-8")
    return p


MINIMAL_PASS_XML = """\
    <?xml version="1.0" encoding="UTF-8"?>
    <robot generator="Robot 7.0 (Python 3.11)" generated="2026-03-17T10:00:00"
           schemaversion="5">
      <suite id="s1" name="Tests">
        <suite id="s1-s1" name="Flight Plan Tests">
          <test id="s1-s1-t1" name="Flight Plan Creation">
            <doc>Verifies basic flight plan creation.</doc>
            <status status="PASS" start="2026-03-17T10:00:01" elapsed="1.234"/>
          </test>
        </suite>
      </suite>
      <statistics>
        <total>
          <stat pass="1" fail="0" skip="0">All Tests</stat>
        </total>
      </statistics>
    </robot>
"""

MINIMAL_FAIL_XML = """\
    <?xml version="1.0" encoding="UTF-8"?>
    <robot generator="Robot 7.0 (Python 3.11)" generated="2026-03-17T11:00:00"
           schemaversion="5">
      <suite id="s1" name="Tests">
        <suite id="s1-s1" name="Conflict Tests">
          <test id="s1-s1-t1" name="Conflict Detection">
            <status status="FAIL" start="2026-03-17T11:00:01" elapsed="0.8">
              AssertionError: Expected HTTP 409, got 200
            </status>
          </test>
        </suite>
      </suite>
      <statistics>
        <total>
          <stat pass="0" fail="1" skip="0">All Tests</stat>
        </total>
      </statistics>
    </robot>
"""


# ---------------------------------------------------------------------------
# Parser tests
# ---------------------------------------------------------------------------

class TestRobotXMLParser:

    def test_parse_pass_xml(self, tmp_path):
        """Parser correctly extracts a single passing test."""
        xml_file = _write_xml(tmp_path, MINIMAL_PASS_XML)
        result = RobotXMLParser.parse(xml_file)

        assert result.total == 1
        assert result.passed_count == 1
        assert result.failed_count == 0
        assert result.skipped_count == 0
        assert result.overall_status == "PASS"

    def test_parse_fail_xml(self, tmp_path):
        """Parser correctly extracts a single failing test."""
        xml_file = _write_xml(tmp_path, MINIMAL_FAIL_XML)
        result = RobotXMLParser.parse(xml_file)

        assert result.failed_count == 1
        assert result.overall_status == "FAIL"
        assert len(result.failed_tests) == 1
        assert "AssertionError" in result.failed_tests[0].message

    def test_suite_name(self, tmp_path):
        """Parser extracts the inner suite name (most descriptive)."""
        xml_file = _write_xml(tmp_path, MINIMAL_PASS_XML)
        result = RobotXMLParser.parse(xml_file)
        assert result.suite_name == "Flight Plan Tests"

    def test_xml_sha256_populated(self, tmp_path):
        """SHA-256 hash of the source file is always populated."""
        xml_file = _write_xml(tmp_path, MINIMAL_PASS_XML)
        result = RobotXMLParser.parse(xml_file)
        assert len(result.xml_sha256) == 64   # 256-bit hex = 64 chars

    def test_missing_file_raises(self, tmp_path):
        """Parsing a non-existent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            RobotXMLParser.parse(tmp_path / "does_not_exist.xml")

    def test_test_case_fields(self, tmp_path):
        """TestCase data is mapped correctly from the XML attributes."""
        xml_file = _write_xml(tmp_path, MINIMAL_PASS_XML)
        result = RobotXMLParser.parse(xml_file)
        tc = result.tests[0]

        assert tc.name == "Flight Plan Creation"
        assert tc.status == "PASS"
        assert tc.passed is True
        assert tc.failed is False
        assert "Verifies" in tc.doc
