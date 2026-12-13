import re
from typing import Final

from ._han import Han
from ._policy import Policy
from ._text import coerce
from ._unicode import SPACE, strip

_CORPUS = Policy.corpus()


class _Sentences:
    TERMINATORS: Final = "\u3002\uff01\uff1f\u2026\u203c\u2049"
    CLAUSE: Final = "\uff1b"
    CLOSERS: Final = "\u300d\u300f\uff09\u3015\u3011\u300b\u3009\u201d\u2019"
    PIECES: Final = {
        True: re.compile(
            f"[^{TERMINATORS}{CLAUSE}]*[{TERMINATORS}{CLAUSE}]+[{CLOSERS}]*|[^{TERMINATORS}{CLAUSE}]+"
        ),
        False: re.compile(
            f"[^{TERMINATORS}]*[{TERMINATORS}]+[{CLOSERS}]*|[^{TERMINATORS}]+"
        ),
    }
    _WHITESPACE: Final = re.compile(f"[{SPACE}]+")

    def split(self, text: object, *, clause: bool = True) -> list[str]:
        """Sentences of the text; with clause, the semicolon also ends one."""
        pieces = (
            strip(self._WHITESPACE.sub(" ", piece))
            for piece in self.PIECES[clause].findall(coerce(text))
        )
        return [piece for piece in pieces if piece]

    def is_terminal(self, text: str) -> bool:
        """Whether the text ends in a terminator."""
        return any(text.endswith(mark) for mark in self.TERMINATORS)

    def is_shaped(self, text: str, *, policy: Policy | None = None) -> bool:
        """Whether the Han count and ratio meet the policy."""
        policy = _CORPUS if policy is None else policy
        return (
            policy.covers(Han.count(text)) and Han.ratio(text) >= policy.min_han_ratio
        )


Sentences: Final = _Sentences()
