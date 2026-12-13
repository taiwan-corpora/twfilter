import re
from typing import Final

from ._unicode import HAN


class _Han:
    CHAR: Final = re.compile(f"[{HAN}]")
    RUN: Final = re.compile(f"[{HAN}]+")
    BMP: Final = range(0x4E00, 0xA000)
    EXTENSION_A: Final = range(0x3400, 0x4DC0)

    def is_char(self, char: str) -> bool:
        """Whether the string contains a Han character."""
        return self.CHAR.search(char) is not None

    def count(self, text: str) -> int:
        """Count the Han characters in the text."""
        return len(self.CHAR.findall(text))

    def runs(self, text: str) -> list[str]:
        """Maximal runs of Han characters."""
        return self.RUN.findall(text)

    def ratio(self, text: str) -> float:
        """Share of Han characters among all characters."""
        length = len(text)
        return 0.0 if length == 0 else self.count(text) / length

    def is_basic(self, char: str) -> bool:
        """Whether the character lies in CJK Unified Ideographs or Extension A."""
        code = ord(char[0])
        return code in self.BMP or code in self.EXTENSION_A


Han: Final = _Han()
