import hashlib
import json
import os
import re
from functools import cache
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final, Literal

from ._errors import InvalidTableError, MissingTableError
from ._han import Han
from ._version import VERSION

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

type Shape = Literal["chars", "pairs", "terms", "evidence"]

_PAIR: Final = 2
_RATIO: Final = re.compile(r"[0-9]+(?:\.[0-9]+)?")

EVIDENCE_COLUMNS: Final = 12
EVIDENCE_TERM: Final = 0
EVIDENCE_GROUP: Final = 1
EVIDENCE_INTRODUCED: Final = 10
EVIDENCE_RATIO: Final = 11

BUNDLED: Final = Path(str(files(__package__).joinpath("data")))
ADD: Final = ".add"
REMOVE: Final = ".remove"
EXTENSIONS: Final = (".txt", ".tsv")
OPERATION: Final = re.compile(rf"(?:{re.escape(ADD)}|{re.escape(REMOVE)})(?=\.[^.]+\Z)")
SCHEMA: Final[Mapping[str, Shape]] = MappingProxyType(
    {
        "moe_common.txt": "chars",
        "moe_secondary.txt": "chars",
        "moe_rare.txt": "chars",
        "moe_exception.txt": "chars",
        "admitted_uncharted.txt": "chars",
        "simplified_only.txt": "chars",
        "variants_used_in_taiwan.txt": "chars",
        "converted_orthography.txt": "chars",
        "cantonese.txt": "chars",
        "wenyan.txt": "chars",
        "mainland_hard.tsv": "pairs",
        "mainland_soft.tsv": "pairs",
        "mainland_exceptions.tsv": "pairs",
        "regional_hard.tsv": "pairs",
        "taiwan_evidence.tsv": "evidence",
    }
)


def ruby_split(row: str) -> list[str]:
    fields = row.split("\t")
    while fields and not fields[-1]:
        fields.pop()
    return fields


def extname(name: str) -> str:
    stem = name.lstrip(".")
    dot = stem.rfind(".")
    return "" if dot < 0 else stem[dot:]


def _with_suffix(name: str, suffix: str) -> str:
    extension = extname(name)
    stem = name[: len(name) - len(extension)] if extension else name
    return f"{stem}{suffix}{extension}"


def _offender(rows: list[str], shape: Shape) -> str | None:
    match shape:
        case "chars":
            return next(
                (row for row in rows if len(row) != 1 or not Han.is_char(row)), None
            )
        case "pairs":
            return next(
                (
                    row
                    for row in rows
                    if len(ruby_split(row)) < _PAIR or row.startswith("\t")
                ),
                None,
            )
        case "terms":
            return next((row for row in rows if "\t" in row), None)
        case "evidence":
            return next((row for row in rows if not _evidence(row.split("\t"))), None)


def _evidence(fields: list[str]) -> bool:
    return (
        len(fields) == EVIDENCE_COLUMNS
        and fields[EVIDENCE_TERM] != ""
        and fields[EVIDENCE_INTRODUCED] in {"yes", "no"}
        and _RATIO.fullmatch(fields[EVIDENCE_RATIO]) is not None
    )


def _read(path: Path, name: str | None) -> list[str]:
    if not path.exists():
        message = f"missing table: {path}"
        raise MissingTableError(message)
    lines = path.read_bytes().decode("utf-8").split("\n")
    rows = [row for row in (line.removesuffix("\r") for line in lines) if row]
    if name is not None:
        shape = SCHEMA.get(name, "terms")
        offender = _offender(rows, shape)
        if offender is not None:
            quoted = json.dumps(offender, ensure_ascii=False)
            message = f"{path}: expected {shape}, got {quoted}"
            raise InvalidTableError(message)
    return rows


def _optional(path: Path, name: str | None) -> list[str]:
    return _read(path, name) if path.exists() else []


@cache
def _rows(directory: str, overlay: str | None, name: str) -> tuple[str, ...]:
    if overlay is None:
        return tuple(_read(Path(directory) / name, name))
    supplement = Path(overlay)
    source = supplement if (supplement / name).exists() else Path(directory)
    base = _read(source / name, name)
    added = _optional(supplement / _with_suffix(name, ADD), name)
    removed = frozenset(_optional(supplement / _with_suffix(name, REMOVE), None))
    kept = (
        row
        for row in base + added
        if row not in removed and row.split("\t")[0] not in removed
    )
    return tuple(dict.fromkeys(kept))


@cache
def _set(directory: str, overlay: str | None, name: str) -> frozenset[str]:
    return frozenset(_rows(directory, overlay, name))


@cache
def _pairs(directory: str, overlay: str | None, name: str) -> Mapping[str, str]:
    entries: dict[str, str] = {}
    for row in _rows(directory, overlay, name):
        match row.split("\t", 1):
            case [key, value]:
                entries[key] = value
            case _:
                message = (
                    f"wrong element type String (expected array of 2 elements): {row!r}"
                )
                raise ValueError(message)
    return MappingProxyType(entries)


@cache
def _columns(
    directory: str, overlay: str | None, name: str
) -> tuple[tuple[str, ...], ...]:
    return tuple(tuple(ruby_split(row)) for row in _rows(directory, overlay, name))


@cache
def _groups(
    directory: str, overlay: str | None, name: str
) -> Mapping[str, tuple[str, ...]]:
    return MappingProxyType(
        {row[0]: row[1:] for row in _columns(directory, overlay, name) if row}
    )


def _files(directory: Path) -> list[str]:
    return [
        path.name
        for path in directory.iterdir()
        if path.is_file() and extname(path.name) in EXTENSIONS
    ]


class _Tables:
    BUNDLED: Final = BUNDLED
    MANIFEST: Final = "MANIFEST.json"
    ADD: Final = ADD
    REMOVE: Final = REMOVE
    EXTENSIONS: Final = EXTENSIONS
    OPERATION: Final = OPERATION
    SCHEMA: Final = SCHEMA

    def __init__(self) -> None:
        self._dir: str | None = None
        self._overlay: str | None = None

    @property
    def directory(self) -> Path:
        """Directory the tables are read from: the bundled copy unless replaced."""
        return Path(self._directory())

    @directory.setter
    def directory(self, path: str | os.PathLike[str] | None) -> None:
        self._dir = None if path is None else os.fspath(path)
        _reset_all()

    @property
    def overlay(self) -> Path | None:
        """Directory whose tables supplement the bundled copy, or None."""
        overlay = self._supplement()
        return None if overlay is None else Path(overlay)

    @overlay.setter
    def overlay(self, path: str | os.PathLike[str] | None) -> None:
        self._overlay = None if path is None else os.fspath(path)
        _reset_all()

    def rows(self, name: str) -> tuple[str, ...]:
        """Rows of a table, after any overlay."""
        return _rows(self._directory(), self._supplement(), name)

    def set(self, name: str) -> frozenset[str]:
        """Rows of a table as a set."""
        return _set(self._directory(), self._supplement(), name)

    def pairs(self, name: str) -> Mapping[str, str]:
        """First field of each row mapped to the rest of the row."""
        return _pairs(self._directory(), self._supplement(), name)

    def columns(self, name: str) -> tuple[tuple[str, ...], ...]:
        """Tab-separated fields of each row, trailing empty fields dropped."""
        return _columns(self._directory(), self._supplement(), name)

    def groups(self, name: str) -> Mapping[str, tuple[str, ...]]:
        """First field of each row mapped to its remaining fields."""
        return _groups(self._directory(), self._supplement(), name)

    def names(self) -> list[str]:
        """Names of the effective tables, sorted."""
        base = _files(Path(self._directory()))
        overlay = self._supplement()
        extra = (
            [OPERATION.sub("", name, count=1) for name in _files(Path(overlay))]
            if overlay is not None
            else []
        )
        return sorted(dict.fromkeys(base + extra))

    def manifest(self) -> dict[str, Any]:
        """Return the parsed MANIFEST.json of the table directory, or an empty dict."""
        path = Path(self._directory()) / self.MANIFEST
        if not path.exists():
            return {}
        manifest: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return manifest

    def provenance(self) -> dict[str, Any]:
        """Return the version, directories, table count and digest of the tables."""
        digest = hashlib.sha256()
        names = self.names()
        for name in names:
            digest.update(name.encode())
            digest.update("\n".join(self.rows(name)).encode())
        return {
            "version": VERSION,
            "dir": self._directory(),
            "overlay": self._supplement(),
            "tables": len(names),
            "digest": digest.hexdigest()[:16],
        }

    def reset(self) -> None:
        """Drop every cached table."""
        for loader in (_rows, _set, _pairs, _columns, _groups):
            loader.cache_clear()

    def _directory(self) -> str:
        if self._dir is None:
            self._dir = os.environ.get("TWFILTER_DATA_DIR", str(BUNDLED))
        return self._dir

    def _supplement(self) -> str | None:
        if self._overlay is None:
            self._overlay = os.environ.get("TWFILTER_OVERLAY_DIR")
        return self._overlay


Tables: Final = _Tables()


_RESETS: list[Callable[[], None]] = []


def on_reset(action: Callable[[], None]) -> None:
    _RESETS.append(action)


def _reset_all() -> None:
    for action in _RESETS:
        action()
