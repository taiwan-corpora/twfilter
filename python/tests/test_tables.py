import hashlib
import json
import unicodedata
from typing import TYPE_CHECKING

import pytest

import twfilter
from tests.helpers import GEM_DATA
from twfilter import TIERS, Checks, Evidence, MissingTableError, Tables

if TYPE_CHECKING:
    from pathlib import Path

BUNDLED_FILES = sorted(path.name for path in Tables.BUNDLED.iterdir())


class TestCharts:
    def test_carry_the_official_cardinalities_plus_the_unified_forms_no_chart_holds(
        self,
    ) -> None:
        assert len(Tables.rows("moe_common.txt")) == 4808
        assert len(Tables.rows("moe_secondary.txt")) == 6343
        assert len(Tables.rows("moe_rare.txt")) == 18_356 + 18

    def test_partition_the_character_space(self) -> None:
        common = Tables.set("moe_common.txt")
        secondary = Tables.set("moe_secondary.txt")
        rare = Tables.set("moe_rare.txt")
        assert not common & secondary
        assert not common & rare
        assert not secondary & rare

    def test_accept_the_nfc_form_of_every_character_at_its_tier_or_lower(
        self,
    ) -> None:
        levels = {
            "moe_common.txt": TIERS["common"],
            "moe_secondary.txt": TIERS["secondary"],
            "moe_rare.txt": TIERS["rare"],
            "moe_exception.txt": TIERS["common"],
            "admitted_uncharted.txt": TIERS["common"],
        }
        offenders: list[str] = []
        for name, level in levels.items():
            for char in Tables.rows(name):
                tier = twfilter.tier(unicodedata.normalize("NFC", char))
                if tier is None or tier > level:
                    offenders.append(f"{name} U+{ord(char):04X}")
        assert offenders == []


def test_the_derived_simplified_set_excludes_the_variants_standard_in_taiwan() -> None:
    assert not Tables.set("variants_used_in_taiwan.txt") & Tables.set(
        "simplified_only.txt"
    )


class TestLexicalDetectors:
    def test_assign_each_marker_to_one_band_only(self) -> None:
        assert not set(Checks.Lexicon.hard_terms) & set(Checks.Lexicon.soft_terms)

    def test_expose_the_taiwan_form_as_a_bare_term(self) -> None:
        assert Checks.Lexicon.taiwan_form("運行") == "執行"
        assert Checks.Lexicon.taiwan_form("信息") == "資訊"
        assert all(
            "\t" not in (form or "") for form in Checks.Lexicon.hard_terms.values()
        )

    def test_name_a_distinct_taiwan_form_for_every_marker(self) -> None:
        for band in (Checks.Lexicon.hard_terms, Checks.Lexicon.soft_terms):
            for mainland, taiwan in band.items():
                assert mainland != taiwan
                assert taiwan

    def test_never_contain_a_substring_of_positive_taiwan_evidence(self) -> None:
        detectors = [*Checks.Lexicon.hard_terms, *Checks.Lexicon.foreign_topics]
        assert [
            term for term in Evidence.terms() if any(bad in term for bad in detectors)
        ] == []


class TestBundledCopy:
    def test_ships_the_18_tables_and_the_manifest(self) -> None:
        assert (
            len([name for name in BUNDLED_FILES if name.endswith((".txt", ".tsv"))])
            == 18
        )
        assert "MANIFEST.json" in BUNDLED_FILES

    def test_matches_the_manifest_checksums(self) -> None:
        manifest = Tables.manifest()
        assert manifest["version"] == twfilter.VERSION
        assert sorted(manifest["tables"]) == Tables.names()
        for name, entry in manifest["tables"].items():
            assert (
                hashlib.sha256((Tables.directory / name).read_bytes()).hexdigest()
                == entry["sha256"]
            ), name
            assert len(Tables.rows(name)) == entry["rows"], name

    @pytest.mark.skipif(not GEM_DATA.exists(), reason="needs the repository checkout")
    def test_is_byte_identical_to_the_gem_tables(self) -> None:
        assert sorted(path.name for path in GEM_DATA.iterdir()) == BUNDLED_FILES
        for name in BUNDLED_FILES:
            assert (Tables.BUNDLED / name).read_bytes() == (
                GEM_DATA / name
            ).read_bytes(), name

    @pytest.mark.skipif(not GEM_DATA.exists(), reason="needs the repository checkout")
    def test_matches_the_sha256_recorded_in_the_gem_manifest(self) -> None:
        manifest = json.loads((GEM_DATA / "MANIFEST.json").read_text(encoding="utf-8"))
        for name, entry in manifest["tables"].items():
            assert (
                hashlib.sha256((Tables.BUNDLED / name).read_bytes()).hexdigest()
                == entry["sha256"]
            ), name


class TestDir:
    def test_can_be_redirected_and_restored(self, tmp_path: Path) -> None:
        (tmp_path / "wenyan.txt").write_text("矣\n", encoding="utf-8")
        try:
            Tables.directory = tmp_path
            assert Tables.rows("wenyan.txt") == ("矣",)
        finally:
            Tables.directory = None
        assert Tables.directory == Tables.BUNDLED

    def test_raises_a_typed_error_for_a_missing_table(self) -> None:
        with pytest.raises(MissingTableError, match=r"nothing\.txt"):
            Tables.rows("nothing.txt")


def test_pairs_split_each_row_at_its_first_tab_only() -> None:
    pairs = Tables.pairs("mainland_hard.tsv")
    assert pairs["信息"] == "資訊\t0\t2612"
    assert len(pairs) == len(Tables.rows("mainland_hard.tsv"))


def test_pairs_raise_for_a_table_whose_rows_carry_no_tab() -> None:
    with pytest.raises(ValueError, match="expected array of 2 elements"):
        Tables.pairs("foreign_topics.txt")
