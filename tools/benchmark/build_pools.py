# /// script
# requires-python = ">=3.12"
# ///

import csv
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import OrderedDict
from pathlib import Path

if sys.version_info < (3, 12):
    sys.exit("Python 3.12 or later is required")

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

HAN_RANGES = [
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0x20000, 0x323AF),
    (0x3007, 0x3007),
    (0x3005, 0x3005),
    (0x2E80, 0x2FDF),
]


def han_count(text):
    n = 0
    for ch in text:
        c = ord(ch)
        for lo, hi in HAN_RANGES:
            if lo <= c <= hi:
                n += 1
                break
    return n


SPLIT = re.compile(r"(?<=[。！？；!?])(?![」』）》〉\"'”’])")
CANTONESE = set("佢哋唔咗嘅喺嚟啲咁冇乜嘢睇諗攞啱嗰嘞喎噉嚿")

stats = OrderedDict()


def note(key, value):
    stats[key] = value
    print(f"{key}: {value}", file=sys.stderr)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def part_of(key_text):
    return "dev" if int(sha(key_text)[:8], 16) % 2 == 0 else "test"


def segments(block):
    for line in block.replace("\r", "\n").split("\n"):
        for piece in SPLIT.split(line):
            piece = piece.strip().strip("　").strip()
            if piece:
                yield piece


def keep_shape(text):
    h = han_count(text)
    return 6 <= h <= 60


def cv_lines(path):
    with open(path, encoding="utf-8-sig") as f:
        return [line.strip() for line in f if line.strip()]


def finish(name, items):
    note(f"{name}.segments", len(items))
    shaped = [t for t in items if keep_shape(t)]
    note(f"{name}.han_6_60", len(shaped))
    unique = list(OrderedDict.fromkeys(shaped))
    note(f"{name}.dedup", len(unique))
    return unique


def opencc(config, lines):
    proc = subprocess.run(
        ["opencc", "-c", config],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    out = proc.stdout.split("\n")
    if out and out[-1] == "":
        out.pop()
    assert len(out) == len(lines), (config, len(out), len(lines))
    return out


tw_files = [
    "sentence-collector.txt",
    "setences.txt",
    "taipei_city_gov.txt",
    "chatlogs.txt",
    "lms.txt",
]
native = OrderedDict()
for f in tw_files:
    lines = cv_lines(SRC / "cv_zh-TW" / f)
    note(f"cv_tw/{f}.lines", len(lines))
    for t in finish(f"cv_tw/{f}", lines):
        native.setdefault(t, f"cv_zh-TW/{f}")

with zipfile.ZipFile(SRC / "moj" / "FaLv.zip") as archive:
    tree = ET.parse(archive.open("FalV.xml"))
law_items = []
laws = 0
for law in tree.getroot().iter("法規"):
    laws += 1
    preamble = law.find("前言")
    if preamble is not None and preamble.text:
        law_items.extend(segments(preamble.text))
    for art in law.iter("條文內容"):
        if art.text:
            law_items.extend(segments(art.text))
note("moj_law.statutes", laws)
for t in finish("moj_law", law_items):
    native.setdefault(t, "moj_law/FalV.xml")

csv.field_size_limit(10**9)
ntpc_items = []
records = 0
with open(SRC / "ntpc" / "news.csv", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        records += 1
        if row.get("SubCategory") == "test":
            continue
        ntpc_items.extend(segments(row["Content"]))
note("ntpc_press.records", records)
for t in finish("ntpc_press", ntpc_items):
    native.setdefault(t, "ntpc_press/news.csv")
note("tw_native.after_cross_source_dedup", len(native))

cv_tw_texts = [t for t, s in native.items() if s.startswith("cv_zh-TW")]
tw_as_simplified = set(opencc("t2s.json", cv_tw_texts))
tw_set = set(native)

cn_items = []
for f in ["sentence-collector.txt", "wiki.zh-cn.txt"]:
    lines = cv_lines(SRC / "cv_zh-CN" / f)
    note(f"cv_cn/{f}.lines", len(lines))
    for t in finish(f"cv_cn/{f}", lines):
        cn_items.append((t, f"cv_zh-CN/{f}"))
cn_unique = OrderedDict()
for t, s in cn_items:
    cn_unique.setdefault(t, s)
note("cv_cn.after_cross_source_dedup", len(cn_unique))
leak = [t for t in cn_unique if t in tw_as_simplified]
for t in leak:
    del cn_unique[t]
note("cv_cn.dropped_as_converted_from_zh_TW", len(leak))
cn_texts = list(cn_unique)
variants = {v: opencc(f"{v}.json", cn_texts) for v in ("s2t", "s2tw", "s2twp")}
cn_rows = []
for i, orig in enumerate(cn_texts):
    for v in ("s2t", "s2tw", "s2twp"):
        cn_rows.append(
            {
                "text": variants[v][i],
                "original": orig,
                "source": cn_unique[orig],
                "variant": v,
            }
        )
same_as_tw = sum(1 for r in cn_rows if r["text"] in tw_set)
note("cv_cn.converted_identical_to_a_native_sentence", same_as_tw)
cn_rows = [r for r in cn_rows if r["text"] not in tw_set]

hk_lines = cv_lines(SRC / "cv_zh-HK" / "sentence-collector.txt")
hk_items = finish("cv_hk/sentence-collector.txt", hk_lines)
note("cv_hk/sentence-collector.txt.lines", len(hk_lines))
hk_overlap = [t for t in hk_items if t in tw_set]
note("cv_hk.dropped_identical_to_native", len(hk_overlap))
hk_items = [t for t in hk_items if t not in tw_set]

rows = []
for t, s in native.items():
    rows.append(
        {
            "text": t,
            "label": "tw_native",
            "source": s,
            "variant": s.split("/")[0],
            "part": part_of(t),
            "key": sha(t),
        }
    )
for r in cn_rows:
    rows.append(
        {
            "text": r["text"],
            "label": "mainland_converted",
            "source": r["source"],
            "variant": r["variant"],
            "part": part_of(r["original"]),
            "key": sha(r["original"]),
            "original": r["original"],
        }
    )
for t in hk_items:
    rows.append(
        {
            "text": t,
            "label": "hk",
            "source": "cv_zh-HK/sentence-collector.txt",
            "variant": "cv_zh-HK",
            "part": part_of(t),
            "key": sha(t),
            "cantonese_heuristic": any(c in CANTONESE for c in t),
        }
    )

for r in rows:
    r["han"] = han_count(r["text"])

with open(OUT / "pool_all.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

CAPS = {
    "cv_zh-TW": None,
    "moj_law": 2500,
    "ntpc_press": 2500,
    "s2t": 10000,
    "s2tw": 10000,
    "s2twp": 10000,
    "cv_zh-HK": 10000,
}
selected = []
for part in ("dev", "test"):
    for variant, cap in CAPS.items():
        group = [r for r in rows if r["part"] == part and r["variant"] == variant]
        group.sort(key=lambda r: r["key"])
        chosen = group if cap is None else group[:cap]
        note(f"pool.{part}.{variant}", len(group))
        note(f"benchmark.{part}.{variant}", len(chosen))
        selected.extend(chosen)

with open(OUT / "benchmark.jsonl", "w", encoding="utf-8") as f:
    for r in selected:
        out = {
            k: r[k] for k in ("text", "label", "source", "variant", "part") if k in r
        }
        for k in ("original", "cantonese_heuristic", "han"):
            if k in r:
                out[k] = r[k]
        f.write(json.dumps(out, ensure_ascii=False) + "\n")

with open(OUT / "build_counts.json", "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=1)
