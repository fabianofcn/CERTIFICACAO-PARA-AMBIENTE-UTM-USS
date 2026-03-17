"""
rules/decision_engine.py
------------------------
Evaluates an ExecutionResult against a configurable ruleset and returns
a Decision describing the compliance outcome.

Ruleset format (JSON, see default_rules.json)
---------------------------------------------
{
  "ruleset_name": "...",
  "rules": [
    {
      "id": "R001",
      "type": "mandatory_keyword_match",
      "mandatory_keywords": ["keyword1", "keyword2"]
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

Rule types
----------
mandatory_keyword_match
    Tests whose names contain any of the mandatory_keywords strings are
    considered mandatory.  If ``mandatory_keywords`` is an empty list,
    ALL tests are treated as mandatory (strictest mode).
    A failure in any mandatory test → REJECTED.

optional_failure_downgrades_to_obs
    When enabled, if all mandatory tests pass but at least one non-mandatory
    test fails, the outcome is downgraded from APPROVED to
    APPROVED_WITH_OBSERVATIONS.

empty_run_rejected
    When enabled, an execution that contains zero test cases is immediately
    REJECTED (prevents accidental certification of empty reports).

Usage
-----
    from rules import DecisionEngine
    from parsers import RobotXMLParser

    result = RobotXMLParser.parse(Path("output.xml"))
    engine = DecisionEngine.from_json(Path("rules/default_rules.json"))
    decision = engine.evaluate(result)
    print(decision.label)   # "APROVADO", "APROVADO COM RESSALVAS", or "REPROVADO"
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from models.decision import Decision, DecisionOutcome
from models.execution_result import ExecutionResult, TestCase


class DecisionEngine:
    """
    Applies a JSON-configurable ruleset to an ExecutionResult and returns
    a Decision.

    Instances are immutable after construction; create a new instance to
    switch rulesets.
    """

    def __init__(self, ruleset: Dict[str, Any]) -> None:
        """
        Parameters
        ----------
        ruleset : dict
            Parsed JSON object matching the schema in default_rules.json.
        """
        self._ruleset = ruleset
        self._name: str = ruleset.get("ruleset_name", "unnamed")

        # Parse the rule list once on construction so evaluate() is fast.
        self._rules: List[Dict[str, Any]] = ruleset.get("rules", [])

    # ---- factory ----

    @classmethod
    def from_json(cls, path: Path) -> "DecisionEngine":
        """
        Create an engine from a JSON file on disk.

        Parameters
        ----------
        path : Path
            Path to a JSON ruleset file.  If the file does not exist,
            falls back to the built-in default ruleset so that the pipeline
            can always run.
        """
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        else:
            # Minimal safe default: every test failure → REJECTED.
            data = {
                "ruleset_name": "fallback-default",
                "rules": [
                    {"id": "R001", "type": "mandatory_keyword_match", "mandatory_keywords": []},
                    {"id": "R003", "type": "empty_run_rejected", "enabled": True},
                ],
            }
        return cls(data)

    @classmethod
    def default(cls) -> "DecisionEngine":
        """
        Convenience factory: loads the default_rules.json sitting in the
        same directory as this source file.
        """
        default_path = Path(__file__).parent / "default_rules.json"
        return cls.from_json(default_path)

    # ---- main API ----

    def evaluate(self, result: ExecutionResult) -> Decision:
        """
        Run all rules against the given ExecutionResult and return a Decision.

        Evaluation order
        ----------------
        1. ``empty_run_rejected``  – immediate REJECTED if no tests ran.
        2. ``mandatory_keyword_match`` – classify each test as mandatory or
           optional, then check for mandatory failures.
        3. ``optional_failure_downgrades_to_obs`` – if all mandatory tests
           passed but optional tests failed, downgrade to WITH_OBS.
        4. Default APPROVED if no rule fired with a negative outcome.
        """
        reasons: List[str] = []

        # ---- R003: empty run check ----
        if self._rule_enabled("empty_run_rejected"):
            if result.total == 0:
                reasons.append("R003: no test cases found in the XML evidence — run is empty.")
                return Decision(
                    outcome=DecisionOutcome.REJECTED,
                    reasons=reasons,
                    rule_set_name=self._name,
                )

        # ---- R001: mandatory/optional classification ----
        mandatory_keywords = self._mandatory_keywords()

        mandatory_tests: List[TestCase] = []
        optional_tests: List[TestCase] = []

        for test in result.tests:
            if self._is_mandatory(test, mandatory_keywords):
                mandatory_tests.append(test)
            else:
                optional_tests.append(test)

        # Log a summary sentence for traceability.
        reasons.append(
            f"R001: {len(mandatory_tests)} mandatory test(s) evaluated "
            f"({'all mandatory' if not mandatory_keywords else 'keyword-filtered'})."
        )

        # Check mandatory failures.
        mandatory_failures = [t for t in mandatory_tests if t.failed]
        if mandatory_failures:
            for t in mandatory_failures:
                reasons.append(f"  FAIL (mandatory): {t.name} — {t.message or 'no message'}")
            reasons.append("R001: one or more mandatory tests failed → REJECTED.")
            return Decision(
                outcome=DecisionOutcome.REJECTED,
                reasons=reasons,
                rule_set_name=self._name,
            )

        # ---- R002: optional failures downgrade ----
        optional_failures = [t for t in optional_tests if t.failed]
        if optional_failures and self._rule_enabled("optional_failure_downgrades_to_obs"):
            for t in optional_failures:
                reasons.append(f"  FAIL (optional): {t.name} — {t.message or 'no message'}")
            reasons.append(
                "R002: mandatory tests all passed; optional failures detected → "
                "APPROVED WITH OBSERVATIONS."
            )
            return Decision(
                outcome=DecisionOutcome.APPROVED_WITH_OBS,
                reasons=reasons,
                rule_set_name=self._name,
            )

        # ---- all checks passed ----
        reasons.append(
            f"All {result.passed_count} executed test(s) passed. No failures detected → APPROVED."
        )
        return Decision(
            outcome=DecisionOutcome.APPROVED,
            reasons=reasons,
            rule_set_name=self._name,
        )

    # ---- private helpers ----

    def _rule_enabled(self, rule_type: str) -> bool:
        """Return True if a rule of the given type exists and is not disabled."""
        for rule in self._rules:
            if rule.get("type") == rule_type:
                return bool(rule.get("enabled", True))
        # Rule type not present → treat as disabled.
        return False

    def _mandatory_keywords(self) -> List[str]:
        """
        Extract mandatory keyword filters from the mandatory_keyword_match rule.
        An empty list means all tests are mandatory.
        """
        for rule in self._rules:
            if rule.get("type") == "mandatory_keyword_match":
                return [kw.lower() for kw in rule.get("mandatory_keywords", [])]
        return []

    @staticmethod
    def _is_mandatory(test: TestCase, mandatory_keywords: List[str]) -> bool:
        """
        Decide whether a test is mandatory.

        If mandatory_keywords is empty, all tests are mandatory.
        Otherwise, a test is mandatory if its name (lowercased) contains
        at least one of the keyword strings.
        """
        if not mandatory_keywords:
            # Strictest mode: every test is mandatory.
            return True
        name_lower = test.name.lower()
        return any(kw in name_lower for kw in mandatory_keywords)
