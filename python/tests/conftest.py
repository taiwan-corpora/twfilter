from typing import TYPE_CHECKING

import pytest

import twfilter

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


@pytest.fixture
def overlay(tmp_path: Path) -> Iterator[Path]:
    try:
        yield tmp_path
    finally:
        twfilter.Tables.overlay = None
        twfilter.Tables.directory = None
