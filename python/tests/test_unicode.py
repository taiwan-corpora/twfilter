import json
import unicodedata
from importlib.resources import files

import pytest

import twfilter
from twfilter import Han
from twfilter._unicode import (
    UNICODE_VERSION,
    grapheme_clusters,
    is_nfc,
    nfc,
    ruby_nfc,
    strip,
)

DATA = json.loads(
    files("twfilter").joinpath("_unicode.json").read_text(encoding="utf-8")
)


def in_ranges(code: int, ranges: list[list[int]]) -> bool:
    return any(start <= code <= end for start, end in ranges)


def test_records_the_unicode_version_of_the_ruby_that_generated_it() -> None:
    assert UNICODE_VERSION == twfilter.UNICODE_VERSION == DATA["unicode"] == "17.0.0"


def test_the_han_pattern_matches_exactly_the_recorded_code_points() -> None:
    han = {code for start, end in DATA["han"] for code in range(start, end + 1)}
    found = {
        code
        for code in range(0x110000)
        if not 0xD800 <= code <= 0xDFFF and Han.is_char(chr(code))
    }
    assert found == han
    assert len(han) == 103_351


def test_strip_removes_exactly_what_ruby_strips() -> None:
    assert strip("\x00\t\n\x0b\x0c\r 字 \r\x0c\x0b\n\t\x00") == "字"
    assert strip("\u3000\u00a0\u2028字\x85") == "\u3000\u00a0\u2028字\x85"


def test_whitespace_in_patterns_is_the_ascii_set_ruby_uses() -> None:
    assert DATA["space"] == [9, 10, 11, 12, 13, 32]
    assert twfilter.sentences("甲\u3000\u3000乙") == ["甲\u3000\u3000乙"]
    assert twfilter.sentences("甲 \t\n乙") == ["甲 乙"]


@pytest.mark.skipif(
    unicodedata.unidata_version != UNICODE_VERSION, reason="Unicode versions differ"
)
def test_the_fast_path_and_the_port_agree_on_every_single_code_point() -> None:
    for code in range(0x110000):
        if 0xD800 <= code <= 0xDFFF:
            continue
        char = chr(code)
        assert nfc(char) == ruby_nfc(char), hex(code)


def test_normalization_covers_characters_newer_than_the_running_python() -> None:
    newer = [
        code
        for code, _ in DATA["nfc_decomposition"]
        if unicodedata.decomposition(chr(code)) == ""
    ]
    for code in newer:
        decomposed = "".join(map(chr, dict(DATA["nfc_decomposition"])[code]))
        assert not is_nfc(decomposed) or nfc(decomposed) == decomposed


def test_an_empty_string_has_no_grapheme_cluster() -> None:
    assert grapheme_clusters("") == []
    assert grapheme_clusters("é臺") == ["é", "臺"]
