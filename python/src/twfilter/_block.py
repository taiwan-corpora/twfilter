from typing import TYPE_CHECKING, Final

from ._evidence import Evidence
from ._examine import examine
from ._policy import Policy
from ._text import coerce

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

_CORPUS: Final = Policy.corpus()
_PERCENT: Final = 100


def _evidence_floor(per_100: float, length: int) -> float:
    return per_100 * length / _PERCENT


class Block:
    """Windows of sentences accepted or rejected as a unit."""

    SIZE: Final = 300

    @staticmethod
    def judge(window: Sequence[object], *, policy: Policy | None = None) -> list[str]:
        """Return the passing members, or nothing when the window fails as a whole."""
        policy = _CORPUS if policy is None else policy
        if not window:
            return []
        reports = [examine(line, policy=policy) for line in window]
        failing = sum(1 for report in reports if not report.ok)
        if failing > policy.block_tolerance * len(window):
            return []
        evidence = sum(
            Evidence.count(coerce(line), dominance=policy.evidence_dominance)
            for line in window
        )
        if evidence < _evidence_floor(policy.evidence_per_100, len(window)):
            return []
        return [report.text for report in reports if report.ok]

    @staticmethod
    def each_kept(
        lines: Iterable[object],
        *,
        size: int = SIZE,
        policy: Policy | None = None,
    ) -> Iterator[str]:
        """Yield the kept lines of consecutive windows; the last may be shorter."""
        window: list[object] = []
        for line in lines:
            window.append(line)
            if len(window) < size:
                continue
            yield from Block.judge(window, policy=policy)
            window = []
        if window:
            yield from Block.judge(window, policy=policy)
