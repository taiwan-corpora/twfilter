import gzip
import json
import math
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pytest

import twfilter
from twfilter import (
    Checks,
    Evidence,
    Han,
    Policy,
    Punctuation,
    Sentences,
    Subject,
    Tables,
)
from twfilter._format import ruby_fixed
from twfilter._unicode import grapheme_clusters, is_nfc, nfc, ruby_is_nfc, ruby_nfc

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

FIXTURE = Path(__file__).parent / "conformance" / "cases.jsonl.gz"


def _load() -> list[dict[str, Any]]:
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as source:
        return [json.loads(line) for line in source]


CASES = _load()
BY_KIND: dict[str, list[dict[str, Any]]] = {}
for _case in CASES:
    BY_KIND.setdefault(_case["case"], []).append(_case)
CONSTANTS: dict[str, Any] = BY_KIND["constants"][0]["output"]


def _policy(data: dict[str, Any]) -> Policy:
    fields = dict(data)
    low, high = fields.pop("han_range")
    return Policy(han_range=(low, math.inf if high is None else high), **fields)


POLICIES = {name: _policy(data) for name, data in CONSTANTS["policies"].items()}


def _same(actual: object, expected: object) -> bool:
    match expected, actual:
        case list(), list() | tuple():
            items = cast("list[object]", expected)
            values = cast("Sequence[object]", actual)
            return len(values) == len(items) and all(
                map(_same, values, items, strict=True)
            )
        case dict(), dict():
            entries = cast("dict[str, object]", expected)
            found = cast("dict[str, object]", actual)
            return found.keys() == entries.keys() and all(
                _same(found[key], value) for key, value in entries.items()
            )
        case _:
            return type(actual) is type(expected) and actual == expected


def _report(report: twfilter.Report) -> list[Any]:
    return [
        report.ok,
        report.tier,
        report.han,
        report.evidence,
        [
            [finding.check, finding.code, finding.severity, finding.detail]
            for finding in report.findings
        ],
    ]


def _text(text: str) -> dict[str, Any]:
    normalized, origins = Subject.normalize(text)
    return {
        "examine": {
            name: _report(twfilter.examine(text, policy=policy))
            for name, policy in POLICIES.items()
        },
        "normalize": twfilter.normalize(text),
        "normalize_repeats": twfilter.normalize(text, collapse_repeats=False),
        "sentences": twfilter.sentences(text),
        "sentences_clauseless": twfilter.sentences(text, clause=False),
        "tier": twfilter.tier(text),
        "evidence": [
            Evidence.count(text),
            Evidence.per_100(text),
            Evidence.hits(text),
            Evidence.markers(text),
            Evidence.count(text, dominance=2.0),
            Evidence.hits(text, dominance=1.0),
        ],
        "han": [Han.count(text), Han.ratio(text), Han.runs(text)],
        "offenders": [
            Punctuation.offenders(text, punctuation="wide"),
            Punctuation.offenders(text, punctuation="strict"),
        ],
        "subject": [
            normalized,
            None if origins is None else [list(origin) for origin in origins],
        ],
        "erhua": Checks.Erhua.offender(normalized),
        "terminal": Sentences.is_terminal(text),
        "shaped": [
            Sentences.is_shaped(text),
            Sentences.is_shaped(text, policy=POLICIES["publishable"]),
        ],
    }


def _block(arguments: list[Any]) -> list[Any]:
    name, window = arguments
    policy = POLICIES[name]
    return [
        twfilter.Block.judge(window, policy=policy),
        list(twfilter.Block.each_kept(window, size=5, policy=policy)),
    ]


def _tiers(chars: list[str]) -> list[Any]:
    return [[twfilter.tier(char), Checks.Script.tier(char)] for char in chars]


def _taiwan_form(terms: list[str]) -> list[Any]:
    return [Checks.Lexicon.taiwan_form(term) for term in terms]


def _format(arguments: list[Any]) -> list[str]:
    precision, values = arguments
    return [ruby_fixed(value, precision) for value in values]


COMPUTE: dict[str, Callable[[Any], Any]] = {
    "format": _format,
    "text": _text,
    "block": _block,
    "tiers": _tiers,
    "taiwan_form": _taiwan_form,
    "nfc": lambda text: [nfc(text), is_nfc(text)],
    "graphemes": grapheme_clusters,
}


def test_the_fixture_covers_every_kind() -> None:
    assert set(BY_KIND) == {*COMPUTE, "constants"}
    assert len(CASES) > 20_000


@pytest.mark.parametrize("kind", sorted(COMPUTE))
def test_every_case_matches_the_gem(kind: str) -> None:
    mismatches: list[tuple[object, object, object]] = []
    for case in BY_KIND[kind]:
        actual = COMPUTE[kind](case["input"])
        if not _same(actual, case["output"]):
            mismatches.append((case["input"], case["output"], actual))
    assert not mismatches, (
        f"{len(mismatches)} of {len(BY_KIND[kind])} differ; first: {mismatches[0]!r}"
    )


def test_the_ported_normalization_matches_the_gem_on_every_python() -> None:
    mismatches = [
        case["input"]
        for case in BY_KIND["nfc"]
        if [ruby_nfc(case["input"]), ruby_is_nfc(case["input"])] != case["output"]
    ]
    assert not mismatches


def test_constants_match_the_gem() -> None:
    assert sorted(Punctuation.TAIWAN) == CONSTANTS["TAIWAN"]
    assert sorted(Punctuation.LATIN) == CONSTANTS["LATIN"]
    assert sorted(Punctuation.SPACE) == CONSTANTS["SPACE"]
    assert sorted(Punctuation.STRICT) == CONSTANTS["STRICT"]
    assert sorted(Punctuation.WIDE) == CONSTANTS["WIDE"]
    assert sorted(Punctuation.TONE_MARKS) == CONSTANTS["TONE_MARKS"]
    assert [list(item) for item in Punctuation.WIDTH.items()] == CONSTANTS["WIDTH"]
    assert [
        [block.start, block.stop - 1] for block in Punctuation.BOPOMOFO
    ] == CONSTANTS["BOPOMOFO"]
    assert CONSTANTS["TERMINATORS"] == Sentences.TERMINATORS
    assert CONSTANTS["CLAUSE"] == Sentences.CLAUSE
    assert CONSTANTS["CLOSERS"] == Sentences.CLOSERS
    assert CONSTANTS["NEGATED"] == Evidence.NEGATED
    assert list(Evidence.ISOLATED) == CONSTANTS["ISOLATED"]
    assert CONSTANTS["DOMINANCE"] == Evidence.DOMINANCE
    assert CONSTANTS["MIN_DOMINANCE"] == Evidence.MIN_DOMINANCE
    assert CONSTANTS["EVIDENCE_TABLE"] == Evidence.TABLE
    assert CONSTANTS["EVIDENCE_COLUMNS"] == [
        Evidence.COLUMNS,
        Evidence.TERM,
        Evidence.GROUP,
        Evidence.INTRODUCED,
        Evidence.RATIO,
    ]
    assert dict(twfilter.TIERS) == CONSTANTS["TIERS"]
    assert CONSTANTS["DETAIL_SAMPLE"] == twfilter.DETAIL_SAMPLE
    assert CONSTANTS["SIZE"] == twfilter.Block.SIZE
    assert CONSTANTS["VERSION"] == twfilter.VERSION
    assert dict(Tables.SCHEMA) == CONSTANTS["SCHEMA"]
    assert {
        str(dominance): list(Evidence.terms(dominance=dominance))
        for dominance in (3.0, 2.106, 2.0, 1.0)
    } == CONSTANTS["evidence_terms"]
    scanners = [
        scanner if isinstance(scanner, str) else "regexp"
        for scanner in Evidence.scanners()
    ]
    assert scanners == CONSTANTS["evidence_scanners"]
    assert Checks.Lexicon.hard_terms == CONSTANTS["hard_terms"]
    assert list(Checks.Lexicon.hard_terms) == list(CONSTANTS["hard_terms"])
    assert Checks.Lexicon.soft_terms == CONSTANTS["soft_terms"]
    assert Checks.Lexicon.regional_terms == CONSTANTS["regional_terms"]
    assert {
        key: list(value) for key, value in Checks.Lexicon.exceptions.items()
    } == CONSTANTS["exceptions"]
    assert Tables.names() == CONSTANTS["names"]
    provenance = twfilter.provenance()
    del provenance["dir"]
    assert provenance == CONSTANTS["provenance"]
