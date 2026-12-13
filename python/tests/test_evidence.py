import math
import re
from typing import TYPE_CHECKING

import pytest

import twfilter
from tests.helpers import FIXTURES, derived
from twfilter import Evidence, Policy, Tables

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture
def synthetic() -> Iterator[None]:
    Tables.directory = FIXTURES
    try:
        yield
    finally:
        Tables.directory = None


def _rows(name: str) -> list[list[str]]:
    lines = (FIXTURES / name).read_text(encoding="utf-8").splitlines()
    return [line.split("\t") for line in lines]


def _derived() -> dict[str, tuple[str, ...]]:
    return {row[0]: derived(row) for row in _rows("evidence_counts.tsv")}


def test_derivation_appends_converter_ratio_flag_and_dominance() -> None:
    assert list(_derived().values()) == [
        tuple(row) for row in _rows("taiwan_evidence.tsv")
    ]
    assert _derived()["甲"] == (
        "甲", "lexicon", "甲", "2998", "100000", "10", "1000", "10", "1000",
        "1.000", "no", "2.998",
    )  # fmt: skip


def test_derivation_flags_from_a_converter_ratio_of_2_and_not_at_1_999() -> None:
    rows = _derived()
    assert rows["乙"][-3:] == ("2.000", "yes", "1.000")
    assert rows["丙"][-3:] == ("1.999", "no", "1.000")
    assert rows["癸"][-3:] == ("49.951", "yes", "99.901")


def test_derivation_writes_dominance_on_both_sides_of_3_and_2() -> None:
    rows = _derived()
    assert [rows[term][-1] for term in "丁甲壬戊"] == [
        "3.000",
        "2.998",
        "2.000",
        "1.999",
    ]
    assert rows["己"][-3:] == ("1.000", "no", "1.000")
    assert rows["庚"][-1] == "50001.000"
    assert rows["辛"][-3:] == rows["丁"][-3:]


@pytest.mark.usefixtures("synthetic")
def test_selects_by_the_introduced_flag_and_the_written_dominance() -> None:
    assert Evidence.terms() == ("丁", "庚", "辛")
    assert Evidence.terms(dominance=2.998) == ("甲", "丁", "庚", "辛")
    assert Evidence.terms(dominance=2.0) == ("甲", "丁", "壬", "庚", "辛")
    assert Evidence.terms(dominance=1.999) == ("甲", "丁", "戊", "壬", "庚", "辛")
    assert Evidence.terms(dominance=1.0) == (
        "甲", "丙", "丁", "戊", "壬", "己", "庚", "辛",
    )  # fmt: skip
    assert Evidence.markers("丁庚甲") == ["丁", "庚"]


def test_selects_the_terms_whose_taiwan_dominance_reaches_the_threshold() -> None:
    assert len(Evidence.terms()) == 71
    assert len(Evidence.terms(dominance=2.0)) == 91
    assert Evidence.terms(dominance=3) is Evidence.terms()
    assert Evidence.count("臺灣", dominance=2.106) == 1
    assert Evidence.count("臺灣", dominance=2.107) == 0
    assert twfilter.examine("這是臺灣的政策說明。").evidence == 0
    recall = Policy.corpus().with_(evidence_dominance=2.0)
    assert twfilter.examine("這是臺灣的政策說明。", policy=recall).evidence == 1
    assert Evidence.per_100("臺灣高雄", dominance=2) == 50.0


def test_never_counts_a_term_the_converter_introduces() -> None:
    introduced = [
        row[Evidence.TERM]
        for row in Evidence.statistics()
        if row[Evidence.INTRODUCED] == "yes"
    ]
    assert len(introduced) == 33
    assert set(Evidence.terms(dominance=1.0)) & set(introduced) == set()
    assert Evidence.count("伺服器跟筆記型電腦", dominance=1.0) == 0


@pytest.mark.parametrize("value", [0.999, -1, math.nan, "3", None, True, 3j])
def test_rejects_a_dominance_below_1_or_not_a_real_number(value: object) -> None:
    with pytest.raises(ValueError, match="evidence dominance"):
        Evidence.count("高雄", dominance=value)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="evidence dominance"):
        Policy.corpus().with_(evidence_dominance=value)  # type: ignore[arg-type]


def test_accepts_an_integer_and_an_infinite_threshold() -> None:
    assert Evidence.threshold(1) == 1.0
    assert Evidence.terms(dominance=math.inf) == ()
    assert Policy.corpus().evidence_dominance == Evidence.DOMINANCE == 3.0


def test_names_the_rejected_threshold_in_the_error() -> None:
    message = "evidence dominance must be a number of at least 1.0, got '3'"
    with pytest.raises(ValueError, match=re.escape(message)):
        Evidence.threshold("3")


def test_scans_with_the_default_selection_unless_told_otherwise() -> None:
    assert Evidence.scanners() is Evidence.scanners(dominance=3.0)
