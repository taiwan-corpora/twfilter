import re
from typing import TYPE_CHECKING, Final, Protocol, cast, override

from ._finding import Finding, Severity
from ._format import ruby_fixed
from ._han import Han
from ._policy import TIERS
from ._punctuation import Punctuation
from ._tables import Tables

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from ._subject import Subject

_LATIN: Final = re.compile("[A-Za-z]+")
_NEVER: Final = re.compile("(?!)")


class Check(Protocol):
    """Anything with a `call(subject)` that returns findings can serve as a check."""

    def call(self, subject: Subject, /) -> Sequence[Finding]:
        """Return the findings for the subject."""
        ...


def _unique(items: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _union(terms: Iterable[str]) -> re.Pattern[str]:
    ordered = sorted(terms, key=len, reverse=True)
    return re.compile("|".join(map(re.escape, ordered))) if ordered else _NEVER


class _Shape(Check):
    NAME: Final = "shape"

    @override
    def call(self, subject: Subject, /) -> list[Finding]:
        if subject.is_empty():
            return [self.finding("empty")]
        findings: list[Finding] = []
        han = subject.han
        if han == 0:
            findings.append(self.finding("no_han"))
        policy = subject.policy
        if not policy.covers(han):
            low = policy.han_range[0]
            short = low is not None and han < low
            findings.append(
                self.finding("too_short" if short else "too_long", str(han))
            )
        ratio = subject.ratio
        if ratio < policy.min_han_ratio:
            findings.append(self.finding("low_han_ratio", ruby_fixed(ratio, 2)))
        offenders = Punctuation.offenders(subject.text, punctuation=policy.punctuation)
        if offenders:
            findings.append(self.finding("junk_characters", subject.quote(offenders)))
        if not policy.allow_latin:
            latin = _unique(_LATIN.findall(subject.text))
            if latin:
                findings.append(self.finding("latin", subject.quote(latin, " ")))
        return findings

    def finding(self, code: str, detail: str | None = None) -> Finding:
        return Finding(self.NAME, code, "reject", detail)


class _Script(Check):
    NAME: Final = "script"
    TIER_FILES: Final[Mapping[int, str]] = {
        TIERS["common"]: "moe_common.txt",
        TIERS["secondary"]: "moe_secondary.txt",
        TIERS["rare"]: "moe_rare.txt",
    }

    def __init__(self) -> None:
        self._tiers: dict[str, int] | None = None

    @override
    def call(self, subject: Subject, /) -> list[Finding]:
        findings: list[Finding] = []
        chars = subject.han_chars
        policy = subject.policy
        simplified_only = self.simplified_only
        simplified = _unique(char for char in chars if char in simplified_only)
        if simplified:
            findings.append(self.finding("simplified", subject.quote(simplified)))
        orthography = self.converted_orthography
        converted = _unique(char for char in chars if char in orthography)
        if converted:
            severity: Severity = "reject" if policy.orthography_rejects else "mark"
            detail = subject.quote(converted)
            findings.append(self.finding("converted_orthography", detail, severity))
        tiers = self.tiers
        unlisted = _unique(char for char in chars if char not in tiers)
        if unlisted:
            findings.append(self.finding("unlisted", subject.quote(unlisted)))
        limit = policy.tier_limit
        above = _unique(char for char in chars if tiers.get(char, 0) > limit)
        if above:
            findings.append(self.finding("above_tier", subject.quote(above)))
        return findings

    def tier(self, char: str) -> int | None:
        """Return the MOE chart index of a character, or None if it is unlisted."""
        return self.tiers.get(char)

    def tier_of(self, text: str) -> int | None:
        """Return the highest chart index of the Han characters in the text."""
        return self.tier_of_chars(Han.CHAR.findall(text))

    def tier_of_chars(self, chars: Iterable[str]) -> int | None:
        """Return the highest chart index, or None if a character is unlisted."""
        levels = list(map(self.tiers.get, chars))
        if None in levels:
            return None
        return max(cast("list[int]", levels), default=TIERS["common"])

    @property
    def tiers(self) -> dict[str, int]:
        """Map each charted character to its chart index."""
        if self._tiers is None:
            tiers: dict[str, int] = {}
            for level in sorted(self.TIER_FILES, reverse=True):
                tiers.update(dict.fromkeys(Tables.rows(self.TIER_FILES[level]), level))
            for name in ("moe_exception.txt", "admitted_uncharted.txt"):
                tiers.update(dict.fromkeys(Tables.rows(name), TIERS["common"]))
            self._tiers = tiers
        return self._tiers

    def reset(self) -> None:
        """Drop the cached tier map."""
        self._tiers = None

    @property
    def simplified_only(self) -> frozenset[str]:
        """Characters that exist only in simplified script."""
        return Tables.set("simplified_only.txt")

    @property
    def converted_orthography(self) -> frozenset[str]:
        """Mainland traditional variants that Taiwan standardizes differently."""
        return Tables.set("converted_orthography.txt")

    def finding(self, code: str, detail: str, severity: Severity = "reject") -> Finding:
        return Finding(self.NAME, code, severity, detail)


class _Lexicon(Check):
    NAME: Final = "lexicon"
    ADDRESS: Final = (
        "[\u6771\u897f\u5357\u5317\u4e2d]?(?:[\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341]\u6bb5)?"
        "(?:\u8def|\u8857|\u5df7|\u5f04|\u5927\u9053|\u591c\u5e02)"
    )

    def __init__(self) -> None:
        self._hard_terms: dict[str, str | None] | None = None
        self._soft_terms: dict[str, str | None] | None = None
        self._regional_terms: dict[str, str | None] | None = None
        self._unions: dict[object, re.Pattern[str]] = {}

    @override
    def call(self, subject: Subject, /) -> list[Finding]:
        findings: list[Finding] = []
        text = subject.text
        policy = subject.policy
        hard = self._hits(subject, "hard", self.hard_terms)
        if hard:
            findings.append(
                self.finding("mainland", subject.quote(hard, " "), "reject")
            )
        soft = self._hits(subject, "soft", self.soft_terms)
        if soft:
            severity: Severity = "reject" if policy.soft_lexicon_rejects else "mark"
            detail = subject.quote(soft, " ")
            findings.append(self.finding("mainland_soft", detail, severity))
        found = self.union("cantonese", self.cantonese_chars).findall(text)
        cantonese = _unique(found)
        if cantonese:
            detail = subject.quote(cantonese)
            findings.append(self.finding("cantonese", detail, "reject"))
        regional = self._hits(subject, "regional", self.regional_terms)
        if regional:
            detail = subject.quote(regional, " ")
            findings.append(self.finding("regional", detail, "reject"))
        found = self.union("topics", self.foreign_topics).findall(text)
        topics = [term for term in _unique(found) if self.is_topic(text, term)]
        if topics:
            severity = "reject" if policy.foreign_topics_reject else "mark"
            detail = subject.quote(topics, " ")
            findings.append(self.finding("foreign_topic", detail, severity))
        return findings

    def taiwan_form(self, term: str) -> str | None:
        """Return the Taiwan form recorded for a mainland marker."""
        form = self.hard_terms.get(term)
        return form if form is not None else self.soft_terms.get(term)

    @property
    def hard_terms(self) -> dict[str, str | None]:
        """Map each rejecting mainland form to its Taiwan form."""
        if self._hard_terms is None:
            self._hard_terms = self.forms("mainland_hard.tsv")
        return self._hard_terms

    @property
    def soft_terms(self) -> dict[str, str | None]:
        """Map each marking mainland form to its Taiwan form."""
        if self._soft_terms is None:
            self._soft_terms = self.forms("mainland_soft.tsv")
        return self._soft_terms

    @property
    def regional_terms(self) -> dict[str, str | None]:
        """Map each Hong Kong, Cantonese or Singapore form to its Taiwan form."""
        if self._regional_terms is None:
            self._regional_terms = self.forms("regional_hard.tsv")
        return self._regional_terms

    @staticmethod
    def forms(table: str) -> dict[str, str | None]:
        """Map the first column of a pair table to its second."""
        rows = Tables.columns(table)
        return {row[0]: row[1] if len(row) > 1 else None for row in rows if row}

    @property
    def exceptions(self) -> Mapping[str, tuple[str, ...]]:
        """Map each marker to the longer strings in which it is legitimate."""
        return Tables.groups("mainland_exceptions.tsv")

    @property
    def cantonese_chars(self) -> tuple[str, ...]:
        """Written-Cantonese characters outside the common chart."""
        return Tables.rows("cantonese.txt")

    @property
    def foreign_topics(self) -> tuple[str, ...]:
        """Non-Taiwanese toponyms and institutions."""
        return Tables.rows("foreign_topics.txt")

    def reset(self) -> None:
        """Drop the cached term maps and patterns."""
        self._hard_terms = self._soft_terms = self._regional_terms = None
        self._unions = {}

    def is_topic(self, text: str, term: str) -> bool:
        """Return whether a topic occurs other than as part of a Taipei address."""
        if term not in text:
            return False
        key = ("address", term)
        address = self._unions.get(key)
        if address is None:
            address = re.compile(f"{re.escape(term)}{self.ADDRESS}")
            self._unions[key] = address
        return text.count(term) > len(address.findall(text))

    def union(self, name: str, terms: Iterable[str]) -> re.Pattern[str]:
        """Return the alternation of the terms, longest first, cached under a name."""
        pattern = self._unions.get(name)
        if pattern is None:
            pattern = self._unions[name] = _union(terms)
        return pattern

    def finding(self, code: str, detail: str, severity: Severity) -> Finding:
        return Finding(self.NAME, code, severity, detail)

    def _hits(
        self,
        subject: Subject,
        band: str,
        terms: Mapping[str, object],
    ) -> list[str]:
        found = _unique(self.union(band, terms).findall(subject.text))
        if not found:
            return found
        exceptions = self.exceptions
        return [
            term
            for term in found
            if (allowed := exceptions.get(term)) is None
            or term in subject.masked(allowed)
        ]


class _Erhua(Check):
    NAME: Final = "erhua"
    MARK: Final = "\u5152"

    def __init__(self) -> None:
        self._pattern: re.Pattern[str] | None = None

    @override
    def call(self, subject: Subject, /) -> list[Finding]:
        offender = self.offender(subject.text)
        if offender is None:
            return []
        return [Finding(self.NAME, "erhua", "reject", subject.original(offender))]

    def offender(self, text: str) -> str | None:
        """Return the first listed erhua form whose suffix does not open a root."""
        if self.MARK not in text:
            return None
        headed = self.headed
        for match in self.pattern.finditer(text):
            end = match.end()
            if text[end - 1 : end + 1] not in headed:
                return match.group()
        return None

    @property
    def forms(self) -> tuple[str, ...]:
        """Erhua forms that reject."""
        return Tables.rows("erhua.txt")

    @property
    def headed(self) -> frozenset[str]:
        """Two-character windows in which the suffix opens a root."""
        return Tables.set("erhua_headed.txt")

    @property
    def pattern(self) -> re.Pattern[str]:
        """Alternation of the forms, longest first."""
        if self._pattern is None:
            self._pattern = _union(self.forms)
        return self._pattern

    def reset(self) -> None:
        """Drop the cached pattern."""
        self._pattern = None


class _Wenyan(Check):
    NAME: Final = "wenyan"

    @override
    def call(self, subject: Subject, /) -> list[Finding]:
        policy = subject.policy
        han = subject.han
        if han < policy.wenyan_min_han:
            return []
        hits = self._hits(subject.text)
        if hits < policy.wenyan_min_hits:
            return []
        density = hits / han
        if density <= policy.wenyan_max_density:
            return []
        detail = f"{ruby_fixed(density * 100, 0)}%"
        return [Finding(self.NAME, "literary_density", "reject", detail)]

    def density(self, subject: Subject) -> float:
        """Return literary particles per Han character."""
        han = subject.han
        return 0.0 if han == 0 else self._hits(subject.text) / han

    @property
    def markers(self) -> tuple[str, ...]:
        """Literary particles counted for the density."""
        return Tables.rows("wenyan.txt")

    def _hits(self, text: str) -> int:
        return sum(text.count(char) for char in self.markers)


class Checks:
    """The five checks, in the order `examine` runs them."""

    Shape: Final = _Shape()
    Script: Final = _Script()
    Lexicon: Final = _Lexicon()
    Erhua: Final = _Erhua()
    Wenyan: Final = _Wenyan()


CHECKS: Final[tuple[Check, ...]] = (
    Checks.Shape,
    Checks.Script,
    Checks.Lexicon,
    Checks.Erhua,
    Checks.Wenyan,
)
