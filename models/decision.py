"""
models/decision.py
------------------
Defines the outcome of the decision engine for a given ExecutionResult.

The three possible outcomes align with the BR-UTM regulatory framework:

  APPROVED             – all tests passed; the USS is fully compliant.
  APPROVED_WITH_OBS    – all mandatory tests passed but some optional tests
                         failed; the USS may operate under specific conditions.
  REJECTED             – one or more mandatory tests failed; the USS cannot
                         be certified for the evaluated scope.

The Decision dataclass bundles the outcome with the reasoning list so that
certificate and report builders have a structured, auditable justification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class DecisionOutcome(str, Enum):
    """
    Enumeration of the three possible compliance outcomes.
    Inherits from str so that values serialise cleanly as plain strings
    (e.g. in JSON output and document text).
    """
    APPROVED = "APROVADO"
    APPROVED_WITH_OBS = "APROVADO COM RESSALVAS"
    REJECTED = "REPROVADO"

    @property
    def color_fill(self) -> str:
        """Returns the background hex colour used in the certificate seal."""
        return {
            DecisionOutcome.APPROVED: "E8F5EC",
            DecisionOutcome.APPROVED_WITH_OBS: "FFF8E1",
            DecisionOutcome.REJECTED: "FBE9E9",
        }[self]

    @property
    def color_text(self) -> str:
        """Returns the foreground hex colour used in the certificate seal."""
        return {
            DecisionOutcome.APPROVED: "0C5E2A",
            DecisionOutcome.APPROVED_WITH_OBS: "7A5800",
            DecisionOutcome.REJECTED: "9E1B1B",
        }[self]


@dataclass
class Decision:
    """
    The output of the DecisionEngine for one ExecutionResult.

    Attributes
    ----------
    outcome : DecisionOutcome
        The computed compliance verdict.
    reasons : List[str]
        Human-readable justifications for the decision, one entry per rule
        that fired.  These are included verbatim in the certificate and report.
    rule_set_name : str
        Name / description of the ruleset that produced this decision,
        for traceability in the generated documents.
    """

    outcome: DecisionOutcome
    reasons: List[str] = field(default_factory=list)
    rule_set_name: str = "default"

    # ---- convenience helpers ----

    @property
    def label(self) -> str:
        """Plain string value of the outcome (e.g. 'APROVADO')."""
        return self.outcome.value

    @property
    def approved(self) -> bool:
        return self.outcome == DecisionOutcome.APPROVED

    @property
    def rejected(self) -> bool:
        return self.outcome == DecisionOutcome.REJECTED

    @property
    def approved_with_obs(self) -> bool:
        return self.outcome == DecisionOutcome.APPROVED_WITH_OBS
