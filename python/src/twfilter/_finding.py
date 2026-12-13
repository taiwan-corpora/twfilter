import dataclasses
from typing import Any, Final, Literal

type Severity = Literal["reject", "mark"]

DETAIL_SAMPLE: Final = 4


@dataclasses.dataclass(frozen=True, slots=True)
class Finding:
    """One criterion that fired: the check, a stable code, its severity and a detail."""

    check: str
    code: str
    severity: Severity = "reject"
    detail: str | None = None

    @property
    def is_reject(self) -> bool:
        """Whether the finding rejects the span."""
        return self.severity == "reject"

    @property
    def is_mark(self) -> bool:
        """Whether the finding only marks the span for review."""
        return self.severity == "mark"

    def to_dict(self) -> dict[str, str]:
        """Plain data; the detail is omitted when there is none."""
        result = {"check": self.check, "code": self.code, "severity": self.severity}
        if self.detail is not None:
            result["detail"] = self.detail
        return result


@dataclasses.dataclass(frozen=True, slots=True)
class Report:
    """Result of `examine`: the text, every finding, tier, Han count and evidence."""

    text: str
    findings: tuple[Finding, ...]
    tier: int | None
    han: int
    evidence: int

    @property
    def ok(self) -> bool:
        """True when no finding rejects."""
        return not any(finding.severity == "reject" for finding in self.findings)

    @property
    def rejects(self) -> list[Finding]:
        """Findings of severity reject."""
        return [finding for finding in self.findings if finding.is_reject]

    @property
    def marks(self) -> list[Finding]:
        """Findings of severity mark."""
        return [finding for finding in self.findings if finding.is_mark]

    @property
    def codes(self) -> list[str]:
        """Codes of all findings, in check order."""
        return [finding.code for finding in self.findings]

    @property
    def reasons(self) -> list[str]:
        """Rejections rendered as "code: detail"."""
        return [
            finding.code
            if finding.detail is None
            else f"{finding.code}: {finding.detail}"
            for finding in self.rejects
        ]

    def to_dict(self) -> dict[str, Any]:
        """Plain data, JSON-serializable."""
        return {
            "text": self.text,
            "ok": self.ok,
            "tier": self.tier,
            "han": self.han,
            "evidence": self.evidence,
            "findings": [finding.to_dict() for finding in self.findings],
        }
