# /// script
# requires-python = ">=3.14"
# ///

import json
import sys
from contextlib import ExitStack
from typing import Any, TextIO

import twfilter

if sys.version_info < (3, 14):
    sys.exit("Python 3.14 or later is required")

POLICIES = {
    "corpus": twfilter.Policy.corpus(),
    "publishable": twfilter.Policy.publishable(),
    "permissive": twfilter.Policy.permissive(),
}

BLOCK_POLICIES = {
    "corpus": twfilter.Policy.corpus(),
    "tolerant": twfilter.Policy.corpus().with_(block_tolerance=0.1),
    "recall": twfilter.Policy.corpus().with_(evidence_dominance=2.0),
}


def dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def report(result: twfilter.Report) -> dict[str, Any]:
    return {
        "text": result.text,
        "ok": result.ok,
        "tier": result.tier,
        "han": result.han,
        "evidence": result.evidence,
        "findings": [
            [finding.check, finding.code, finding.severity, finding.detail]
            for finding in result.findings
        ],
    }


def row(text: str) -> dict[str, Any]:
    record: dict[str, Any] = {
        "normalize": twfilter.normalize(text),
        "sentences": twfilter.sentences(text),
        "tier": twfilter.tier(text),
    }
    for name, policy in POLICIES.items():
        record[name] = report(twfilter.examine(text, policy=policy))
    record["normalized"] = report(twfilter.examine(record["normalize"]))
    return record


def blocks(source_file: TextIO, output: TextIO) -> None:
    windows: dict[str, list[str]] = {}
    counts: dict[str, int] = {}

    def emit(source: str) -> None:
        record: dict[str, Any] = {"source": source, "window": counts.get(source, 0)}
        for name, policy in BLOCK_POLICIES.items():
            record[name] = twfilter.Block.judge(windows[source], policy=policy)
        output.write(dump(record) + "\n")
        counts[source] = counts.get(source, 0) + 1
        windows[source] = []

    for line in source_file:
        data = json.loads(line)
        source = data["source"]
        windows.setdefault(source, []).append(data["text"])
        if len(windows[source]) == twfilter.Block.SIZE:
            emit(source)
    for source in list(windows):
        if windows[source]:
            emit(source)


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(
            "usage: python tools/conformance/dump.py rows|blocks|provenance INPUT OUTPUT"
        )
    mode = sys.argv[1]
    with ExitStack() as stack:
        output = (
            stack.enter_context(open(sys.argv[3], "w", encoding="utf-8", newline="\n"))
            if len(sys.argv) > 3
            else sys.stdout
        )
        match mode:
            case "rows":
                with open(sys.argv[2], encoding="utf-8") as source_file:
                    for line in source_file:
                        output.write(dump(row(json.loads(line)["text"])) + "\n")
            case "blocks":
                with open(sys.argv[2], encoding="utf-8") as source_file:
                    blocks(source_file, output)
            case "provenance":
                output.write(dump(twfilter.provenance()) + "\n")
            case _:
                sys.exit(f"unknown mode {mode}")


if __name__ == "__main__":
    main()
