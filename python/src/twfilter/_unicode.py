import json
import re
import unicodedata
from bisect import bisect_right
from functools import cache
from importlib.resources import files
from typing import Any, Final

_DATA: dict[str, Any] = json.loads(
    files(__package__).joinpath("_unicode.json").read_text(encoding="utf-8")
)

UNICODE_VERSION: str = _DATA["unicode"]
RUBY_VERSION: str = _DATA["ruby"]

_SBASE, _LBASE, _VBASE, _TBASE = 0xAC00, 0x1100, 0x1161, 0x11A7
_LCOUNT, _VCOUNT, _TCOUNT = 19, 21, 28
_NCOUNT = _VCOUNT * _TCOUNT
_SCOUNT = _LCOUNT * _NCOUNT


def _escape(code: int) -> str:
    return f"\\U{code:08X}"


def char_class(ranges: list[list[int]]) -> str:
    return "".join(
        _escape(start) if start == end else f"{_escape(start)}-{_escape(end)}"
        for start, end in ranges
    )


HAN = char_class(_DATA["han"])
SPACE = "".join(_escape(code) for code in _DATA["space"])
_LSTRIP = "".join(map(chr, _DATA["lstrip"]))
_RSTRIP = "".join(map(chr, _DATA["rstrip"]))
_SURROGATE = re.compile("[\ud800-\udfff]")


def strip(text: str) -> str:
    return text.lstrip(_LSTRIP).rstrip(_RSTRIP)


def check_scalar_values(text: str) -> None:
    if not text.isascii() and _SURROGATE.search(text):
        text.encode("utf-8")


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def _delta() -> re.Pattern[str] | None:
    if unicodedata.unidata_version == UNICODE_VERSION:
        return None
    codes: set[int] = set()
    for code, value in _DATA["nfc_class"]:
        if unicodedata.combining(chr(code)) != value:
            codes.add(code)
    for code, decomposition in _DATA["nfc_decomposition"]:
        if [
            ord(char) for char in unicodedata.normalize("NFD", chr(code))
        ] != decomposition:
            codes.update([code, *decomposition])
    for pair, code in _DATA["nfc_composition"]:
        if unicodedata.normalize("NFC", "".join(map(chr, pair))) != chr(code):
            codes.update([*pair, code])
    classes = char_class([[code, code] for code in sorted(codes)])
    if _version(unicodedata.unidata_version) > _version(UNICODE_VERSION):
        classes += char_class(_DATA["unassigned"])
    return re.compile(f"[{classes}]") if classes else None


_DELTA = _delta()


@cache
def _nfc_tables() -> tuple[
    dict[str, int], dict[str, str], dict[str, str], re.Pattern[str]
]:
    classes = {chr(code): value for code, value in _DATA["nfc_class"]}
    decompositions = {
        chr(code): "".join(map(chr, value))
        for code, value in _DATA["nfc_decomposition"]
    }
    compositions = {
        "".join(map(chr, pair)): chr(code) for pair, code in _DATA["nfc_composition"]
    }
    return classes, decompositions, compositions, re.compile(_DATA["nfc_pattern"])


def _hangul_decompose(text: str) -> str:
    index = ord(text[0]) - _SBASE
    if index < 0 or index >= _SCOUNT:
        return text
    lead = _LBASE + index // _NCOUNT
    vowel = _VBASE + (index % _NCOUNT) // _TCOUNT
    trail = _TBASE + index % _TCOUNT
    codes = [lead, vowel] if trail == _TBASE else [lead, vowel, trail]
    return "".join(map(chr, codes)) + text[1:]


def _hangul_compose(text: str) -> str:
    lead = ord(text[0]) - _LBASE
    vowel = ord(text[1]) - _VBASE if text[1:2] else -1
    if not (0 <= lead < _LCOUNT and 0 <= vowel < _VCOUNT):
        return text
    lead_vowel = _SBASE + (lead * _VCOUNT + vowel) * _TCOUNT
    trail = ord(text[2]) - _TBASE if text[2:3] else 0
    if 0 < trail < _TCOUNT:
        return chr(lead_vowel + trail) + text[3:]
    return chr(lead_vowel) + text[2:]


def _canonical_order(text: str, classes: dict[str, int]) -> str:
    result: list[str] = []
    unordered: list[int] = []
    size = len(text)
    for index, char in enumerate(text):
        value = classes.get(char, 0)
        if value == 0:
            result.extend(text[key % size] for key in sorted(unordered))
            unordered.clear()
            result.append(char)
        else:
            unordered.append(value * size + index)
    result.extend(text[key % size] for key in sorted(unordered))
    return "".join(result)


def _nfc_one(text: str) -> str:
    classes, decompositions, compositions, _ = _nfc_tables()
    decomposed = _canonical_order(
        _hangul_decompose("".join(decompositions.get(char, char) for char in text)),
        classes,
    )
    start = decomposed[0]
    last_class = classes.get(start, 0) - 1
    accents = ""
    result = ""
    for accent in decomposed[1:]:
        accent_class = classes.get(accent, 0)
        composite = (
            compositions.get(start + accent) if last_class < accent_class else None
        )
        if composite is not None:
            start = composite
        elif accent_class == 0:
            result += start + accents
            start = accent
            accents = ""
            last_class = -1
        else:
            accents += accent
            last_class = accent_class
    return _hangul_compose(result + start + accents)


def ruby_nfc(text: str) -> str:
    pattern = _nfc_tables()[3]
    return pattern.sub(lambda match: _nfc_one(match.group()), text)


def ruby_is_nfc(text: str) -> bool:
    pattern = _nfc_tables()[3]
    return all(
        _nfc_one(match.group()) == match.group() for match in pattern.finditer(text)
    )


def nfc(text: str) -> str:
    if text.isascii():
        return text
    if _DELTA is not None and _DELTA.search(text):
        return ruby_nfc(text)
    return unicodedata.normalize("NFC", text)


def is_nfc(text: str) -> bool:
    if text.isascii():
        return True
    if _DELTA is not None and _DELTA.search(text):
        return ruby_is_nfc(text)
    return unicodedata.is_normalized("NFC", text)


(
    _CR,
    _LF,
    _CONTROL,
    _EXTEND,
    _ZWJ,
    _RI,
    _PREPEND,
    _SPACING_MARK,
    _L,
    _V,
    _T,
    _LV,
    _LVT,
) = range(1, 14)
_BREAK_VALUES = {
    "CR": _CR,
    "LF": _LF,
    "Control": _CONTROL,
    "Extend": _EXTEND,
    "ZWJ": _ZWJ,
    "Regional_Indicator": _RI,
    "Prepend": _PREPEND,
    "SpacingMark": _SPACING_MARK,
    "L": _L,
    "V": _V,
    "T": _T,
    "LV": _LV,
    "LVT": _LVT,
}
_CONSONANT, _LINKER, _CONJUNCT_EXTEND = 1, 2, 3
_LINKED: Final = 2
_CONJUNCT_VALUES = {
    "Consonant": _CONSONANT,
    "Linker": _LINKER,
    "Extend": _CONJUNCT_EXTEND,
}


class _RangeTable:
    __slots__ = ("_ends", "_starts", "_values")

    def __init__(self, entries: list[tuple[int, int, int]]) -> None:
        entries.sort()
        self._starts = [start for start, _, _ in entries]
        self._ends = [end for _, end, _ in entries]
        self._values = [value for _, _, value in entries]

    def __getitem__(self, code: int) -> int:
        index = bisect_right(self._starts, code) - 1
        if index >= 0 and code <= self._ends[index]:
            return self._values[index]
        return 0


@cache
def _grapheme_tables() -> tuple[_RangeTable, _RangeTable, _RangeTable]:
    breaks = _RangeTable(
        [
            (start, end, _BREAK_VALUES[name])
            for name, ranges in _DATA["grapheme_cluster_break"].items()
            for start, end in ranges
        ]
    )
    pictographic = _RangeTable(
        [(start, end, 1) for start, end in _DATA["extended_pictographic"]]
    )
    conjunct = _RangeTable(
        [
            (start, end, _CONJUNCT_VALUES[name])
            for name, ranges in _DATA["indic_conjunct_break"].items()
            for start, end in ranges
        ]
    )
    return breaks, pictographic, conjunct


_CONTROLS: Final = frozenset({_CONTROL, _CR, _LF})
_HANGUL_PAIRS: Final = frozenset(
    {
        (_L, _L),
        (_L, _V),
        (_L, _LV),
        (_L, _LVT),
        (_LV, _V),
        (_LV, _T),
        (_V, _V),
        (_V, _T),
    }
    | {(_LVT, _T), (_T, _T)}
)
_ATTACHED: Final = frozenset({_EXTEND, _ZWJ, _SPACING_MARK})


class _Context:
    __slots__ = ("emoji", "emoji_zwj", "linked", "regional")

    def __init__(self) -> None:
        self.emoji = False
        self.emoji_zwj = False
        self.linked = 0
        self.regional = 0

    def advance(self, kind: int, *, pictographic: bool, conjunct: int) -> None:
        self.emoji_zwj = kind == _ZWJ and self.emoji
        if pictographic:
            self.emoji = True
        elif kind != _EXTEND:
            self.emoji = False
        if conjunct == _CONSONANT:
            self.linked = 1
        elif conjunct == _LINKER and self.linked:
            self.linked = 2
        elif conjunct != _CONJUNCT_EXTEND:
            self.linked = 0
        self.regional = self.regional + 1 if kind == _RI else 0


def _joined(
    previous: int,
    current: int,
    context: _Context,
    *,
    pictographic: bool,
    conjunct: int,
) -> bool:
    if previous == _CR and current == _LF:
        return True
    if previous in _CONTROLS or current in _CONTROLS:
        return False
    return (
        (previous, current) in _HANGUL_PAIRS
        or current in _ATTACHED
        or previous == _PREPEND
        or (context.linked == _LINKED and conjunct == _CONSONANT)
        or (previous == _ZWJ and context.emoji_zwj and pictographic)
        or (previous == _RI == current and context.regional % 2 == 1)
    )


def grapheme_clusters(text: str) -> list[str]:
    if not text:
        return []
    breaks, pictographs, conjuncts = _grapheme_tables()
    clusters: list[str] = []
    context = _Context()
    start = 0
    previous = 0
    for index, char in enumerate(text):
        code = ord(char)
        current = breaks[code]
        pictographic = bool(pictographs[code])
        conjunct = conjuncts[code]
        if index and not _joined(
            previous, current, context, pictographic=pictographic, conjunct=conjunct
        ):
            clusters.append(text[start:index])
            start = index
        context.advance(current, pictographic=pictographic, conjunct=conjunct)
        previous = current
    clusters.append(text[start:])
    return clusters
