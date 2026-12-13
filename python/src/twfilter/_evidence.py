import math
import re
from typing import Final, NamedTuple

from ._han import Han
from ._tables import (
    EVIDENCE_COLUMNS,
    EVIDENCE_GROUP,
    EVIDENCE_INTRODUCED,
    EVIDENCE_RATIO,
    EVIDENCE_TERM,
    Tables,
)
from ._unicode import HAN

type Scanner = str | re.Pattern[str]

DOMINANCE: Final = 3.0
MIN_DOMINANCE: Final = 1.0


class _Selection(NamedTuple):
    terms: tuple[str, ...]
    scanners: tuple[Scanner, ...]
    by_initial: dict[str, tuple[Scanner, ...]]


class _Evidence:
    TABLE: Final = "taiwan_evidence.tsv"
    DOMINANCE: Final = DOMINANCE
    MIN_DOMINANCE: Final = MIN_DOMINANCE
    COLUMNS: Final = EVIDENCE_COLUMNS
    TERM: Final = EVIDENCE_TERM
    GROUP: Final = EVIDENCE_GROUP
    INTRODUCED: Final = EVIDENCE_INTRODUCED
    RATIO: Final = EVIDENCE_RATIO
    NEGATED: Final = "\u6c92"
    ISOLATED: Final = ("\u86e4",)

    def __init__(self) -> None:
        self._selections: dict[float, _Selection] = {}

    def count(self, text: str, *, dominance: float = DOMINANCE) -> int:
        """Count the positive Taiwan signals in the text."""
        by_initial = self._selection(dominance).by_initial
        total = 0
        for initial in by_initial.keys() & set(text):
            for scanner in by_initial[initial]:
                if isinstance(scanner, str):
                    total += text.count(scanner)
                else:
                    total += len(scanner.findall(text))
        return total

    def per_100(self, text: str, *, dominance: float = DOMINANCE) -> float:
        """Signals per 100 Han characters."""
        han = Han.count(text)
        return 0.0 if han == 0 else self.count(text, dominance=dominance) * 100.0 / han

    def hits(self, text: str, *, dominance: float = DOMINANCE) -> list[str]:
        """Evidence terms found in the text."""
        selection = self._selection(dominance)
        return [
            term
            for term, scanner in zip(selection.terms, selection.scanners, strict=True)
            if _found(text, scanner)
        ]

    def markers(self, text: str) -> list[str]:
        """Taiwan institutions and places named in the text."""
        return [
            row[EVIDENCE_TERM]
            for row in self.statistics()
            if row[EVIDENCE_GROUP] == "markers" and row[EVIDENCE_TERM] in text
        ]

    def terms(self, *, dominance: float = DOMINANCE) -> tuple[str, ...]:
        """Terms that count as evidence at the given dominance threshold."""
        return self._selection(dominance).terms

    def scanners(self, *, dominance: float = DOMINANCE) -> tuple[Scanner, ...]:
        """Matchers of `terms`, in the same order."""
        return self._selection(dominance).scanners

    def statistics(self) -> tuple[tuple[str, ...], ...]:
        """Rows of the evidence table: counts, ratios and the introduced flag."""
        return Tables.columns(self.TABLE)

    def threshold(self, value: object) -> float:
        """Return the dominance threshold as a float, or raise ValueError."""
        if (
            isinstance(value, int | float)
            and not isinstance(value, bool)
            and not math.isnan(value)
            and value >= MIN_DOMINANCE
        ):
            return float(value)
        message = (
            f"evidence dominance must be a number of at least {MIN_DOMINANCE}, "
            f"got {value!r}"
        )
        raise ValueError(message)

    def reset(self) -> None:
        self._selections = {}

    def _selection(self, dominance: float) -> _Selection:
        key = self.threshold(dominance)
        selection = self._selections.get(key)
        if selection is None:
            terms = tuple(
                dict.fromkeys(
                    row[EVIDENCE_TERM]
                    for row in self.statistics()
                    if row[EVIDENCE_INTRODUCED] == "no"
                    and float(row[EVIDENCE_RATIO]) >= key
                )
            )
            scanners = tuple(self._scanner(term) for term in terms)
            groups: dict[str, list[Scanner]] = {}
            for term, scanner in zip(terms, scanners, strict=True):
                groups.setdefault(term[0], []).append(scanner)
            by_initial = {initial: tuple(found) for initial, found in groups.items()}
            selection = _Selection(terms, scanners, by_initial)
            self._selections[key] = selection
        return selection

    def _scanner(self, term: str) -> Scanner:
        if term.startswith("\u6709"):
            return re.compile(f"(?<!{self.NEGATED}){re.escape(term)}")
        if term in self.ISOLATED:
            return re.compile(f"(?<![{HAN}]){re.escape(term)}(?![{HAN}])")
        return term


def _found(text: str, scanner: Scanner) -> bool:
    return (
        scanner in text
        if isinstance(scanner, str)
        else scanner.search(text) is not None
    )


Evidence: Final = _Evidence()
