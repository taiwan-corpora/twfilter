# /// script
# requires-python = ">=3.14"
# dependencies = ["pyarrow==26.0.1"]
# ///

import io
import json
import shutil
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "lib/twfilter/data"
MANIFEST = "MANIFEST.json"
PARQUET = "data"
RAW = (".txt", ".tsv")
DECIMALS = 3

TEXT = pa.string()
COUNT = pa.int64()
RATIO = pa.float64()
FLAG = pa.bool_()
LIST = pa.list_(pa.string())

CHARACTER = (("character", TEXT),)
TERM = (("term", TEXT),)
MAINLAND = (
    ("mainland", TEXT),
    ("taiwan", TEXT),
    ("mainland_count", COUNT),
    ("taiwan_count", COUNT),
)
REGIONAL = (
    ("regional", TEXT),
    ("taiwan", TEXT),
    ("regional_count", COUNT),
    ("taiwan_count", COUNT),
)
EXCEPTIONS = (("term", TEXT), ("masks", LIST))
EVIDENCE = (
    ("term", TEXT),
    ("group", TEXT),
    ("simplified", TEXT),
    ("taiwan_count", COUNT),
    ("taiwan_sentences", COUNT),
    ("mainland_count", COUNT),
    ("mainland_sentences", COUNT),
    ("converted_count", COUNT),
    ("converted_sentences", COUNT),
    ("converter_ratio", RATIO),
    ("introduced", FLAG),
    ("dominance", RATIO),
)

SCHEMAS = {
    "admitted_uncharted.txt": CHARACTER,
    "cantonese.txt": CHARACTER,
    "converted_orthography.txt": CHARACTER,
    "erhua.txt": TERM,
    "erhua_headed.txt": TERM,
    "foreign_topics.txt": TERM,
    "mainland_exceptions.tsv": EXCEPTIONS,
    "mainland_hard.tsv": MAINLAND,
    "mainland_soft.tsv": MAINLAND,
    "moe_common.txt": CHARACTER,
    "moe_exception.txt": CHARACTER,
    "moe_rare.txt": CHARACTER,
    "moe_secondary.txt": CHARACTER,
    "regional_hard.tsv": REGIONAL,
    "simplified_only.txt": CHARACTER,
    "taiwan_evidence.tsv": EVIDENCE,
    "variants_used_in_taiwan.txt": CHARACTER,
    "wenyan.txt": CHARACTER,
}

FLAGS = {"yes": True, "no": False}


class TableError(ValueError):
    pass


def tables() -> list[str]:
    names = sorted(json.loads((DATA / MANIFEST).read_text())["tables"])
    unknown = [name for name in names if name not in SCHEMAS]
    if unknown:
        raise TableError(f"no Parquet schema for {', '.join(unknown)}")
    return names


def parquet_name(name: str) -> str:
    return f"{PARQUET}/{Path(name).stem}.parquet"


def schema(name: str) -> pa.Schema:
    return pa.schema(
        [pa.field(column, kind, nullable=False) for column, kind in SCHEMAS[name]]
    )


def records(text: str) -> list[list[str]]:
    if not text.endswith("\n") or "\r" in text:
        raise TableError("expected LF line endings and a final newline")
    lines = text[:-1].split("\n")
    if "" in lines:
        raise TableError("empty line")
    return [line.split("\t") for line in lines]


def parse(kind: pa.DataType, field: str) -> object:
    if kind == COUNT:
        value = int(field)
        if str(value) != field:
            raise TableError(f"not a canonical integer: {field!r}")
        return value
    if kind == RATIO:
        return float(field)
    if kind == FLAG:
        if field not in FLAGS:
            raise TableError(f"not yes or no: {field!r}")
        return FLAGS[field]
    return field


def render(kind: pa.DataType, value: object) -> str:
    if kind == RATIO:
        return f"{value:.{DECIMALS}f}"
    if kind == FLAG:
        return "yes" if value else "no"
    if kind == LIST:
        return "\t".join(value)
    return str(value)


def columns(name: str, text: str) -> dict[str, list[object]]:
    layout = SCHEMAS[name]
    variadic = layout[-1][1] == LIST
    fixed = len(layout) - variadic
    result: dict[str, list[object]] = {column: [] for column, _ in layout}
    for number, fields in enumerate(records(text), start=1):
        if len(fields) <= fixed if variadic else len(fields) != fixed:
            raise TableError(f"{name}:{number}: wrong number of fields: {len(fields)}")
        values = [*fields[:fixed], fields[fixed:]] if variadic else fields
        for (column, kind), value in zip(layout, values, strict=True):
            result[column].append(value if kind == LIST else parse(kind, value))
    return result


def unparse(name: str, table: pa.Table) -> str:
    layout = SCHEMAS[name]
    rows = zip(*(table.column(column).to_pylist() for column, _ in layout), strict=True)
    return "".join(
        "\t".join(
            render(kind, value) for (_, kind), value in zip(layout, row, strict=True)
        )
        + "\n"
        for row in rows
    )


def build(name: str, text: str) -> bytes:
    table = pa.table(columns(name, text), schema=schema(name))
    if unparse(name, table) != text:
        raise TableError(f"{name}: typed columns do not reproduce the raw file")
    sink = io.BytesIO()
    pq.write_table(
        table,
        sink,
        row_group_size=max(table.num_rows, 1),
        version="2.6",
        data_page_version="1.0",
        compression="zstd",
        compression_level=9,
        use_dictionary=False,
        write_statistics=True,
        store_schema=True,
    )
    return sink.getvalue()


def stale(target: Path) -> list[str]:
    names = tables()
    problems = []
    for name in [*names, MANIFEST]:
        path = target / name
        if not path.is_file() or path.read_bytes() != (DATA / name).read_bytes():
            problems.append(f"{name}: differs from lib/twfilter/data/{name}")
    raw = {
        path.name for path in target.iterdir() if path.is_file() and path.suffix in RAW
    }
    problems += [f"{name}: not a table of the gem" for name in sorted(raw - set(names))]
    expected = {parquet_name(name) for name in names}
    found = {f"{PARQUET}/{path.name}" for path in (target / PARQUET).glob("*.parquet")}
    problems += [f"{name}: not a table of the gem" for name in sorted(found - expected)]
    for name in names:
        path = target / parquet_name(name)
        text = (DATA / name).read_text(encoding="utf-8")
        if not path.is_file():
            problems.append(f"{parquet_name(name)}: missing")
            continue
        table = pq.read_table(path)
        if table.schema.remove_metadata() != schema(name):
            problems.append(
                f"{parquet_name(name)}: schema {table.schema.remove_metadata()}"
            )
        elif unparse(name, table) != text:
            problems.append(f"{parquet_name(name)}: rows differ from {name}")
        elif path.read_bytes() != build(name, text):
            problems.append(f"{parquet_name(name)}: not the bytes this tool writes")
    return problems


def sync(target: Path) -> None:
    names = tables()
    (target / PARQUET).mkdir(parents=True, exist_ok=True)
    for name in [*names, MANIFEST]:
        shutil.copyfile(DATA / name, target / name)
    for path in target.iterdir():
        if path.is_file() and path.suffix in RAW and path.name not in names:
            path.unlink()
    for path in (target / PARQUET).glob("*.parquet"):
        if f"{PARQUET}/{path.name}" not in {parquet_name(name) for name in names}:
            path.unlink()
    for name in names:
        (target / parquet_name(name)).write_bytes(
            build(name, (DATA / name).read_text(encoding="utf-8"))
        )


if __name__ == "__main__":
    arguments = [argument for argument in sys.argv[1:] if argument != "--check"]
    if len(arguments) != 1:
        sys.exit("usage: uv run tools/dataset_tables.py [--check] DATASET_DIR")
    target = Path(arguments[0])
    if "--check" in sys.argv[1:]:
        problems = stale(target)
        if problems:
            sys.exit(
                f"{target} is out of sync with lib/twfilter/data; run uv run tools/dataset_tables.py {target}:\n"
                + "\n".join(problems)
            )
        print(f"{target} holds the tables of the gem and their Parquet files")
    else:
        sync(target)
        print(
            f"wrote {len(tables())} tables, {MANIFEST} and their Parquet files into {target}"
        )
