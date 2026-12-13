"""Examine Traditional Chinese text for signs that it is not Taiwanese Mandarin."""

from typing import Any, Final

from ._block import Block
from ._checks import CHECKS, Check, Checks
from ._errors import Error, InvalidTableError, MissingTableError
from ._evidence import Evidence
from ._examine import examine
from ._finding import DETAIL_SAMPLE, Finding, Report, Severity
from ._han import Han
from ._policy import TIERS, Policy, Tier
from ._punctuation import Inventory, Punctuation
from ._reset import reset
from ._sentences import Sentences
from ._subject import Subject
from ._tables import Tables
from ._text import coerce
from ._unicode import UNICODE_VERSION
from ._version import VERSION

__version__: Final = VERSION

__all__ = [
    "CHECKS",
    "DETAIL_SAMPLE",
    "TIERS",
    "UNICODE_VERSION",
    "VERSION",
    "Block",
    "Check",
    "Checks",
    "Error",
    "Evidence",
    "Finding",
    "Han",
    "InvalidTableError",
    "Inventory",
    "MissingTableError",
    "Policy",
    "Punctuation",
    "Report",
    "Sentences",
    "Severity",
    "Subject",
    "Tables",
    "Tier",
    "__version__",
    "examine",
    "keep",
    "normalize",
    "provenance",
    "reset",
    "sentences",
    "tier",
]


def keep(text: object, *, policy: Policy | None = None) -> bool:
    """Return whether no finding rejects the text, as `examine(text).ok`."""
    return examine(text, policy=policy).ok


def normalize(text: object, *, collapse_repeats: bool = True) -> str:
    """Map punctuation to the Taiwan standard."""
    return Punctuation.normalize(text, collapse_repeats=collapse_repeats)


def sentences(text: object, *, clause: bool = True) -> list[str]:
    """Split the text into sentences."""
    return Sentences.split(text, clause=clause)


def tier(text: object) -> int | None:
    """Return the highest MOE chart index reached, or None if a character is unlisted.

    The indices are 0 for the common chart, 1 for the secondary and 2 for the rare.
    """
    return Checks.Script.tier_of(Subject.normalize(coerce(text))[0])


def provenance() -> dict[str, Any]:
    """Return the version, table directories, table count and digest of the tables."""
    return Tables.provenance()
