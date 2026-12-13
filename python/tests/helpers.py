from pathlib import Path

import twfilter
from twfilter import Policy
from twfilter._format import ruby_fixed

REPOSITORY = Path(__file__).resolve().parents[2]
GEM_DATA = REPOSITORY / "lib" / "twfilter" / "data"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
INTRODUCED_AT = 2.0
SMOOTHING = 0.001
PER = 1000


def _rate(count: str, sentences: str) -> float:
    return int(count) / int(sentences) * PER


def _ratio(numerator: float, denominator: float) -> float:
    return (numerator + SMOOTHING) / (denominator + SMOOTHING)


def derived(counts: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    _, _, _, taiwan, taiwan_n, mainland, mainland_n, converted, converted_n = counts
    native = _rate(mainland, mainland_n)
    converter = ruby_fixed(_ratio(_rate(converted, converted_n), native), 3)
    flag = "yes" if float(converter) >= INTRODUCED_AT else "no"
    dominance = ruby_fixed(_ratio(_rate(taiwan, taiwan_n), native), 3)
    return (*counts, converter, flag, dominance)


def codes(text: object, policy: Policy | None = None) -> list[str]:
    return twfilter.examine(text, policy=policy).codes


def rejections(text: object, policy: Policy | None = None) -> list[str]:
    return [finding.code for finding in twfilter.examine(text, policy=policy).rejects]


def marks(text: object, policy: Policy | None = None) -> list[str]:
    return [finding.code for finding in twfilter.examine(text, policy=policy).marks]


def write(directory: Path, name: str, *rows: str) -> None:
    (directory / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
