# /// script
# requires-python = ">=3.14"
# dependencies = ["opencc==1.4.2"]
# ///

"""Count the curated evidence terms in three sentence corpora.

Each corpus is JSON Lines with one sentence per record and at least the fields
"unit" (the site) and "text". Only sites whose CRC-32 is even (half A) are read,
so the other half stays held out for evaluation. A term is counted in its own
spelling in the Taiwanese and the converted corpus, and in its OpenCC t2s form
in the original mainland corpus. Occurrences are non-overlapping substrings.

Writes tools/input/evidence/counts.tsv, one row per term:
term, table, simplified, taiwan, taiwan_sentences, mainland, mainland_sentences,
converted, converted_sentences.
"""

import argparse
import json
import sys
import zlib
from pathlib import Path

import opencc

if sys.version_info < (3, 14):
    sys.exit("Python 3.14 or later is required")

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "input/evidence"
TABLES = ("lexicon", "particles", "markers", "grammar")
HALF = 0


def curated() -> list[tuple[str, str]]:
    return [
        (term, table)
        for table in TABLES
        for term in (INPUT / f"{table}.txt").read_text(encoding="utf-8").split()
    ]


def count(path: Path, forms: list[str]) -> tuple[list[int], int]:
    counts = [0] * len(forms)
    sentences = 0
    with path.open(encoding="utf-8") as source:
        for line in source:
            record = json.loads(line)
            if zlib.crc32(record["unit"].encode()) % 2 != HALF:
                continue
            sentences += 1
            text = record["text"]
            for index, form in enumerate(forms):
                if form in text:
                    counts[index] += text.count(form)
    return counts, sentences


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--taiwan", type=Path, required=True)
    parser.add_argument("--mainland", type=Path, required=True)
    parser.add_argument("--converted", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=INPUT / "counts.tsv")
    arguments = parser.parse_args()

    terms = curated()
    converter = opencc.OpenCC("t2s")
    spelled = [term for term, _ in terms]
    simplified = [converter.convert(term) for term in spelled]
    taiwan, taiwan_n = count(arguments.taiwan, spelled)
    mainland, mainland_n = count(arguments.mainland, simplified)
    converted, converted_n = count(arguments.converted, spelled)

    rows = [
        "\t".join(
            map(
                str,
                (
                    term,
                    table,
                    simplified[index],
                    taiwan[index],
                    taiwan_n,
                    mainland[index],
                    mainland_n,
                    converted[index],
                    converted_n,
                ),
            )
        )
        for index, (term, table) in enumerate(terms)
    ]
    arguments.out.write_text("".join(f"{row}\n" for row in rows), encoding="utf-8")
    print(f"wrote {arguments.out}: {len(rows)} terms", file=sys.stderr)


if __name__ == "__main__":
    main()
