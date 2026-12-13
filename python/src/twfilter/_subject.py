from typing import TYPE_CHECKING

from ._finding import DETAIL_SAMPLE
from ._han import Han
from ._policy import Policy
from ._text import coerce
from ._unicode import grapheme_clusters, is_nfc, nfc, strip

if TYPE_CHECKING:
    from collections.abc import Iterable

_CORPUS = Policy.corpus()


class Subject:
    """The examined span: the caller's text, its NFC form and every origin."""

    __slots__ = ("_chars", "_han_chars", "_origins", "policy", "source", "text")

    def __init__(self, text: object, policy: Policy | None = None) -> None:
        self.source = coerce(text)
        self.policy = _CORPUS if policy is None else policy
        self.text, self._origins = Subject.normalize(self.source)
        self._chars: list[str] | None = None
        self._han_chars: list[str] | None = None

    @staticmethod
    def normalize(source: str) -> tuple[str, tuple[tuple[int, int], ...] | None]:
        """Return the NFC form and, if it differs, the source span of each character."""
        if is_nfc(source):
            return source, None
        parts: list[str] = []
        origins: list[tuple[int, int]] = []
        offset = 0
        for cluster in grapheme_clusters(source):
            normalized = nfc(cluster)
            origins.extend([(offset, offset + len(cluster))] * len(normalized))
            parts.append(normalized)
            offset += len(cluster)
        text = "".join(parts)
        whole = nfc(source)
        if text != whole:
            return whole, None
        return text, tuple(origins)

    @property
    def chars(self) -> list[str]:
        if self._chars is None:
            self._chars = list(self.text)
        return self._chars

    @property
    def han_chars(self) -> list[str]:
        if self._han_chars is None:
            self._han_chars = Han.CHAR.findall(self.text)
        return self._han_chars

    @property
    def han(self) -> int:
        return len(self.han_chars)

    @property
    def ratio(self) -> float:
        return 0.0 if not self.text else self.han / len(self.text)

    def is_empty(self) -> bool:
        return not strip(self.text)

    def include(self, term: str) -> bool:
        return term in self.text

    def __contains__(self, term: str) -> bool:
        return term in self.text

    def masked(self, exceptions: Iterable[str]) -> str:
        text = self.text
        for allowed in exceptions:
            text = text.replace(allowed, "")
        return text

    def original(self, fragment: str) -> str:
        if self._origins is None:
            return fragment
        start = self.text.find(fragment)
        if start < 0 or not fragment:
            return fragment
        first = self._origins[start]
        last = self._origins[start + len(fragment) - 1]
        return self.source[first[0] : last[1]]

    def quote(self, fragments: Iterable[str], separator: str = "") -> str:
        quoted = dict.fromkeys(self.original(fragment) for fragment in fragments)
        return separator.join(list(quoted)[:DETAIL_SAMPLE])
