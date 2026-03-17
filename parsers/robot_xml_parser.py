"""
parsers/robot_xml_parser.py
---------------------------
Responsible for reading a Robot Framework output.xml file and converting it
into an ExecutionResult domain object.

Robot Framework XML structure (schema version 5, Robot ≥ 7.x)
--------------------------------------------------------------
<robot generator="..." generated="..." schemaversion="5">
  <suite id="s1" name="...">
    <suite id="s1-s1" name="...">
      <test id="s1-s1-t1" name="...">
        <kw ...> ... </kw>
        <doc>...</doc>
        <status status="PASS|FAIL|SKIP" start="..." elapsed="...">message</status>
      </test>
    </suite>
  </suite>
  <statistics>
    <total>
      <stat pass="N" fail="N" skip="N">All Tests</stat>
    </total>
  </statistics>
</robot>

The parser extracts:
  1. Generator string and generated timestamp from the root <robot> element.
  2. The top-level suite name (used as a human label in documents).
  3. All <test> elements via an XPath search (regardless of nesting depth).
  4. Aggregated pass / fail / skip counters from <statistics/total>.
  5. SHA-256 hash of the raw file bytes for integrity evidence.

Usage
-----
    from parsers import RobotXMLParser
    result = RobotXMLParser.parse(Path("output.xml"))
"""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List

from models.execution_result import ExecutionResult, TestCase


class RobotXMLParser:
    """Stateless parser: every method is a classmethod or staticmethod."""

    @classmethod
    def parse(cls, xml_path: Path) -> ExecutionResult:
        """
        Parse a Robot Framework output.xml and return an ExecutionResult.

        Parameters
        ----------
        xml_path : Path
            Absolute or relative path to the output.xml file.

        Returns
        -------
        ExecutionResult
            Fully populated domain object ready for use by the decision engine
            and document builders.

        Raises
        ------
        FileNotFoundError
            If xml_path does not exist on disk.
        ET.ParseError
            If the file is not valid XML.
        """
        if not xml_path.exists():
            raise FileNotFoundError(f"Robot XML file not found: {xml_path}")

        # Compute the integrity hash before parsing so that even a corrupt
        # but somewhat valid XML still gets its hash recorded faithfully.
        xml_sha256 = cls._sha256(xml_path)

        tree = ET.parse(str(xml_path))
        root = tree.getroot()

        # ---- basic execution metadata ----
        generator = root.attrib.get("generator", "")
        generated = root.attrib.get("generated", "")
        schema_version = root.attrib.get("schemaversion", "")

        # ---- suite name ----
        # Prefer the first nested <suite> (typical structure: <suite name="Tests">
        #   <suite name="Flight Plan Creation Test">).
        # If there is only one level, fall back to the root <suite>.
        suite_name = cls._extract_suite_name(root)

        # ---- aggregated statistics ----
        passed_count, failed_count, skipped_count = cls._extract_stats(root)
        total = passed_count + failed_count + skipped_count
        overall_status = "PASS" if failed_count == 0 else "FAIL"

        # ---- individual test cases ----
        tests: List[TestCase] = [
            cls._parse_test_element(test_el)
            for test_el in root.findall(".//test")
        ]

        return ExecutionResult(
            generator=generator,
            generated=generated,
            schema_version=schema_version,
            suite_name=suite_name,
            tests=tests,
            xml_sha256=xml_sha256,
            xml_file=str(xml_path),
            total=total,
            passed_count=passed_count,
            failed_count=failed_count,
            skipped_count=skipped_count,
            overall_status=overall_status,
        )

    # ---- private helpers ----

    @staticmethod
    def _sha256(path: Path) -> str:
        """Return the lower-case hex SHA-256 digest of a file's raw bytes."""
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def _extract_suite_name(root: ET.Element) -> str:
        """
        Locate the most descriptive suite name in the XML tree.

        Robot creates nested <suite> elements when tests are organised in
        directories.  The inner suite name is usually more informative than
        the outer wrapper.
        """
        # Try the first level of nesting first.
        inner = root.find("./suite/suite")
        if inner is not None:
            return inner.attrib.get("name", "Unknown Suite")

        # Fall back to the outermost suite.
        outer = root.find("./suite")
        if outer is not None:
            return outer.attrib.get("name", "Unknown Suite")

        return "Suite não identificada"

    @staticmethod
    def _extract_stats(root: ET.Element):
        """
        Read the <statistics/total/stat> element for aggregated counts.

        Returns (passed, failed, skipped) as a tuple of ints.
        If the element is missing (schema mismatch or malformed file),
        the method falls back to zero so the rest of the pipeline still runs.
        """
        stat = root.find("./statistics/total/stat")
        if stat is None:
            return 0, 0, 0

        passed = int(stat.attrib.get("pass", 0))
        failed = int(stat.attrib.get("fail", 0))
        skipped = int(stat.attrib.get("skip", 0))
        return passed, failed, skipped

    @staticmethod
    def _parse_test_element(test_el: ET.Element) -> TestCase:
        """
        Convert one <test> XML element into a TestCase dataclass.

        The <status> child element carries the pass/fail outcome, timing
        information, and any failure message as its text content.
        """
        status_el = test_el.find("status")

        status = "UNKNOWN"
        elapsed = ""
        start = ""
        message = ""

        if status_el is not None:
            status = status_el.attrib.get("status", "UNKNOWN")
            elapsed = status_el.attrib.get("elapsed", "")
            start = status_el.attrib.get("start", "")
            # The failure message is stored as the element's text content.
            message = (status_el.text or "").strip()

        # The [Documentation] tag attached to the test appears as <doc> element.
        doc = (test_el.findtext("doc") or "").strip()

        return TestCase(
            test_id=test_el.attrib.get("id", ""),
            name=test_el.attrib.get("name", "Teste sem nome"),
            status=status,
            elapsed=elapsed,
            start=start,
            message=message,
            doc=doc,
        )
