"""
tests/test_decision_engine.py
-----------------------------
Unit tests for the DecisionEngine — verifying correct outcome classification
across all three possible verdicts.

Run with:
    pytest tests/ -v
"""

from __future__ import annotations

import pytest
from models.decision import DecisionOutcome
from models.execution_result import ExecutionResult, TestCase
from rules.decision_engine import DecisionEngine


def _make_result(pass_n: int, fail_n: int, skip_n: int = 0) -> ExecutionResult:
    """Helper: build an ExecutionResult with synthetic test cases."""
    tests = []
    for i in range(pass_n):
        tests.append(TestCase(
            test_id=f"t-pass-{i}", name=f"Test Pass {i}",
            status="PASS", elapsed="1.0", start="", message="", doc="",
        ))
    for i in range(fail_n):
        tests.append(TestCase(
            test_id=f"t-fail-{i}", name=f"Test Fail {i}",
            status="FAIL", elapsed="0.5", start="", message="Assertion error", doc="",
        ))
    for i in range(skip_n):
        tests.append(TestCase(
            test_id=f"t-skip-{i}", name=f"Test Skip {i}",
            status="SKIP", elapsed="0.0", start="", message="", doc="",
        ))

    total = pass_n + fail_n + skip_n
    return ExecutionResult(
        generator="test", generated="2026-03-17T10:00:00", schema_version="5",
        suite_name="Test Suite", tests=tests, xml_sha256="abc", xml_file="test.xml",
        total=total, passed_count=pass_n, failed_count=fail_n,
        skipped_count=skip_n, overall_status="PASS" if fail_n == 0 else "FAIL",
    )


class TestDecisionEngine:

    def setup_method(self):
        """Use the default built-in ruleset for all tests."""
        self.engine = DecisionEngine.default()

    def test_all_pass_is_approved(self):
        result = _make_result(pass_n=5, fail_n=0)
        decision = self.engine.evaluate(result)
        assert decision.outcome == DecisionOutcome.APPROVED

    def test_any_fail_is_rejected(self):
        result = _make_result(pass_n=4, fail_n=1)
        decision = self.engine.evaluate(result)
        assert decision.outcome == DecisionOutcome.REJECTED

    def test_empty_run_is_rejected(self):
        result = _make_result(pass_n=0, fail_n=0)
        decision = self.engine.evaluate(result)
        assert decision.outcome == DecisionOutcome.REJECTED

    def test_decision_has_reasons(self):
        result = _make_result(pass_n=3, fail_n=0)
        decision = self.engine.evaluate(result)
        assert len(decision.reasons) > 0

    def test_label_is_string(self):
        result = _make_result(pass_n=2, fail_n=0)
        decision = self.engine.evaluate(result)
        assert isinstance(decision.label, str)
        assert len(decision.label) > 0
