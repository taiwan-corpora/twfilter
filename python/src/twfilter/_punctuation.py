import re
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, Literal

from ._han import Han
from ._text import coerce
from ._unicode import HAN, SPACE, nfc, strip

if TYPE_CHECKING:
    from collections.abc import Mapping

type Inventory = Literal["strict", "wide"]

_TAIWAN = (
    "\uff0c\u3002\u3001\uff1b\uff1a\uff1f\uff01\u300c\u300d\u300e\u300f\uff08\uff09"
    "\u3014\u3015\u3010\u3011\u300a\u300b\u3008\u3009\u2500\u2500\u2026\u2026\u2027\u2014"
)
_LATIN = ".,;:?!()[]{}\"'-/%&+=*#@_<>|$^`\\"
_SPACE = " \t\u3000\u00a0"
_STRICT_EXTRA = "\u2026\u22ef\uff0e\u00b7\u2500"
_WIDE_EXTRA = (
    "\uff5e~\u2103\u00b0\u203b\u25cb\u25cf\u2013"
    "\u2192\u00a7\u00b1\u00d7\u00f7\u2116\u203c\u2049"
)
_ALPHANUMERIC = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
_WIDTH_NARROW = "\"#$%&'*+-./<=>@[\\]^_`{|}"
_INVISIBLE = (
    *range(0x200B, 0x2010),
    0x2028,
    0x2029,
    0xFEFF,
    *range(0xFE00, 0xFE10),
    0x00AD,
)
_FULLWIDTH_ALPHANUMERIC = ((0xFF10, 0xFF19), (0xFF21, 0xFF3A), (0xFF41, 0xFF5A))
_FULLWIDTH_OFFSET = 0xFEE0
_H = f"[{HAN}]"
_S = f"[{SPACE}]"
_OPENERS = (
    "\uff0c\u3002\u3001\uff1b\uff1a\uff1f"
    "\uff01\u300c\u300e\uff08\u3014\u3010\u300a\u3008"
)
_CLOSING = (
    "\uff0c\u3002\u3001\uff1b\uff1a\uff1f"
    "\uff01\u300d\u300f\uff09\u3015\u3011\u300b\u3009"
)


def _widen(mark: str) -> str:
    return rf"(?<={_H}){re.escape(mark)}(?={_S}|{_H}|\Z)"


def _folding() -> dict[int, str | None]:
    folding: dict[int, str | None] = dict.fromkeys(_INVISIBLE)
    folding.update({ord(char) + _FULLWIDTH_OFFSET: char for char in _WIDTH_NARROW})
    for start, end in _FULLWIDTH_ALPHANUMERIC:
        folding.update(
            {code: chr(code - _FULLWIDTH_OFFSET) for code in range(start, end + 1)}
        )
    folding.update(dict.fromkeys(map(ord, "\u201c\u301d"), "\u300c"))
    folding.update(dict.fromkeys(map(ord, "\u201d\u301e\u301f"), "\u300d"))
    folding[0xFE50] = "\uff0c"
    folding.update(dict.fromkeys(map(ord, "\ufe55\ufe30\ufe13"), "\uff1a"))
    folding.update(dict.fromkeys(map(ord, "\u30fb\uff65"), "\u2027"))
    folding[0x301C] = "\uff5e"
    return folding


_RULES: Final = tuple(
    (re.compile(pattern), replacement)
    for pattern, replacement in (
        (f"\u2018(?=[^\u2019]*{_H})", "\u300e"),
        (f"(?<={_H})\u2019", "\u300f"),
        (f"(?<={_H})[\u00b7\u2022\u2219]|[\u00b7\u2022\u2219](?={_H})", "\u2027"),
        ("(?:\u2026|\u22ef|\u3002\u3002|\\.{3,}|\u30fb{3,}){1,}", "\u2026\u2026"),
        (f"[\u2014\u2015\u2500]{{1,}}|(?<={_H})--(?={_H})", "\u2500\u2500"),
        (_widen(","), "\uff0c"),
        (_widen("."), "\u3002"),
        (_widen("?"), "\uff1f"),
        (_widen("!"), "\uff01"),
        (_widen(";"), "\uff1b"),
        (_widen(":"), "\uff1a"),
        (f"(?<={_H}){_S}+(?={_H})", ""),
        (f"{_S}+(?=[{_CLOSING}])", ""),
        (f"(?<=[{_OPENERS}]){_S}+", ""),
        ("[ \t\u00a0]{2,}", " "),
    )
)


class _Punctuation:
    TAIWAN: Final = frozenset(_TAIWAN)
    LATIN: Final = frozenset(_LATIN)
    SPACE: Final = frozenset(_SPACE)
    STRICT: Final = TAIWAN | LATIN | SPACE | frozenset(_STRICT_EXTRA)
    WIDE: Final = STRICT | frozenset(_WIDE_EXTRA)
    SETS: Final[Mapping[Inventory, frozenset[str]]] = MappingProxyType(
        {"strict": STRICT, "wide": WIDE},
    )
    ALLOWED: Final = WIDE
    BOPOMOFO: Final = (range(0x3100, 0x3130), range(0x31A0, 0x31C0))
    TONE_MARKS: Final = frozenset("\u02ca\u02c7\u02cb\u02d9\u02c9")
    INVISIBLE: Final = re.compile(
        "[\u200b-\u200f\u2028\u2029\ufeff\ufe00-\ufe0f\u00ad]",
    )
    WIDTH: Final[Mapping[str, str]] = MappingProxyType(
        {chr(ord(char) + _FULLWIDTH_OFFSET): char for char in _WIDTH_NARROW},
    )
    COLLAPSE: Final = re.compile("([\uff0c\u3002\uff01\uff1f\uff1b\uff1a])\\1+")

    def __init__(self) -> None:
        self._folding = _folding()
        accepted = (
            self.TONE_MARKS
            | frozenset(_ALPHANUMERIC)
            | frozenset(chr(code) for block in self.BOPOMOFO for code in block)
        )
        self._accepted = {
            name: inventory | accepted for name, inventory in self.SETS.items()
        }

    def normalize(self, text: object, *, collapse_repeats: bool = True) -> str:
        """Return the NFC text with punctuation mapped to the Taiwan standard."""
        value = nfc(coerce(text)).translate(self._folding)
        for pattern, replacement in _RULES:
            value = pattern.sub(replacement, value)
        if collapse_repeats:
            value = self.COLLAPSE.sub(r"\1", value)
        return strip(value)

    def is_acceptable(self, char: str, *, inventory: frozenset[str] = WIDE) -> bool:
        """Return whether a character belongs to the admitted inventory."""
        if Han.is_char(char) or char in inventory or char in self.TONE_MARKS:
            return True
        if re.search("[A-Za-z0-9]", char):
            return True
        code = ord(char[0])
        return any(code in block for block in self.BOPOMOFO)

    def offenders(self, text: str, *, punctuation: Inventory = "wide") -> list[str]:
        """Return the characters outside the inventory, once each, in order."""
        accepted = self._accepted[punctuation]
        remainder = Han.CHAR.sub("", text)
        return list(dict.fromkeys(char for char in remainder if char not in accepted))


Punctuation: Final = _Punctuation()
