from typing import TYPE_CHECKING, Final

from ._checks import CHECKS, Checks
from ._evidence import Evidence
from ._finding import Finding, Report
from ._policy import Policy
from ._subject import Subject

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ._checks import Check

_CORPUS: Final = Policy.corpus()


def examine(
    text: object,
    *,
    policy: Policy | None = None,
    checks: Sequence[Check] = CHECKS,
) -> Report:
    """Run the checks on the NFC form of the text and report every finding."""
    subject = Subject(text, _CORPUS if policy is None else policy)
    findings: list[Finding] = []
    for check in checks:
        findings.extend(check.call(subject))
    return Report(
        subject.source,
        tuple(findings),
        Checks.Script.tier_of_chars(subject.han_chars),
        subject.han,
        Evidence.count(subject.text, dominance=subject.policy.evidence_dominance),
    )
