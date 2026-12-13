import os
import shutil
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

import twfilter
from tests.helpers import write
from twfilter import Checks, InvalidTableError, MissingTableError, Tables

if TYPE_CHECKING:
    from pathlib import Path


def test_the_bundled_copy_is_the_default() -> None:
    assert Tables.directory == Tables.BUNDLED
    assert Tables.overlay is None


class TestReplacementDirectory:
    def test_supplants_the_bundled_tables_entirely(self, overlay: Path) -> None:
        write(overlay, "wenyan.txt", "矣")
        Tables.directory = overlay
        assert Tables.rows("wenyan.txt") == ("矣",)

    def test_ignores_files_and_directories_that_are_not_tables(
        self, overlay: Path
    ) -> None:
        for path in Tables.BUNDLED.iterdir():
            shutil.copy(path, overlay)
        for name in ["README.md", "LICENSE", "NOTICES.md", ".gitattributes"]:
            (overlay / name).write_text("text\twith tab\n", encoding="utf-8")
        (overlay / "licenses").mkdir()
        (overlay / "folder.txt").mkdir()
        bundled = twfilter.provenance()
        Tables.directory = overlay
        expected = sorted(
            path.name
            for path in Tables.BUNDLED.iterdir()
            if path.suffix in (".txt", ".tsv")
        )
        assert Tables.names() == expected
        assert twfilter.provenance()["digest"] == bundled["digest"]

    def test_raises_for_a_table_it_does_not_provide(self, overlay: Path) -> None:
        Tables.directory = overlay
        with pytest.raises(MissingTableError, match="wenyan"):
            Tables.rows("wenyan.txt")


class TestOverlay:
    def test_adds_rows_without_touching_the_bundled_copy(self, overlay: Path) -> None:
        write(overlay, "cantonese.add.txt", "冧")
        before = len(Tables.rows("cantonese.txt"))
        Tables.overlay = overlay
        assert "冧" in Tables.rows("cantonese.txt")
        assert len(Tables.rows("cantonese.txt")) == before + 1

    def test_removes_rows_by_key(self, overlay: Path) -> None:
        write(overlay, "foreign_topics.remove.txt", "北京")
        Tables.overlay = overlay
        assert "北京" not in Tables.rows("foreign_topics.txt")

    def test_removes_a_keyed_pair_by_its_first_field_alone(self, overlay: Path) -> None:
        write(overlay, "mainland_hard.remove.tsv", "信息")
        Tables.overlay = overlay
        assert "信息" not in Checks.Lexicon.hard_terms

    def test_takes_the_operation_from_the_last_suffix_before_the_extension_only(
        self, overlay: Path
    ) -> None:
        write(overlay, "house.address.add.txt", "自訂用語")
        Tables.overlay = overlay
        assert "house.address.txt" in Tables.names()

    def test_is_read_from_the_environment_in_a_fresh_process(
        self, overlay: Path
    ) -> None:
        write(overlay, "mainland_hard.add.tsv", "贊助商\t贊助廠商")
        sentence = "這個活動的贊助商是一家大公司"
        script = f"import twfilter; print(twfilter.keep('{sentence}'), end='')"
        environment = {**os.environ, "TWFILTER_OVERLAY_DIR": str(overlay)}
        output = subprocess.run(
            [sys.executable, "-c", script],
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        assert output == "False"

    def test_replaces_a_whole_table_when_the_name_carries_no_suffix(
        self, overlay: Path
    ) -> None:
        write(overlay, "wenyan.txt", "哉")
        Tables.overlay = overlay
        assert Tables.rows("wenyan.txt") == ("哉",)

    def test_changes_the_verdict_not_merely_the_table(self, overlay: Path) -> None:
        assert twfilter.keep("這個活動的贊助商是一家大公司。")
        write(overlay, "mainland_hard.add.tsv", "贊助商\t贊助廠商")
        Tables.overlay = overlay
        assert not twfilter.keep("這個活動的贊助商是一家大公司。")
        assert (
            "mainland: 贊助商"
            in twfilter.examine("這個活動的贊助商是一家大公司。").reasons
        )

    def test_is_reported_by_provenance_with_a_digest_that_differs_from_the_bundled_one(
        self, overlay: Path
    ) -> None:
        bundled = twfilter.provenance()
        write(overlay, "cantonese.add.txt", "冧")
        Tables.overlay = overlay
        extended = twfilter.provenance()
        assert bundled["overlay"] is None
        assert extended["overlay"] == str(overlay)
        assert extended["digest"] != bundled["digest"]

    def test_reset_drops_derived_patterns_as_well_as_tables(
        self, overlay: Path
    ) -> None:
        assert twfilter.keep("這個活動的贊助商是一家大公司。")
        write(overlay, "mainland_hard.add.tsv", "贊助商\t贊助廠商")
        os.environ["TWFILTER_OVERLAY_DIR"] = str(overlay)
        try:
            assert twfilter.keep("這個活動的贊助商是一家大公司。")
            twfilter.reset()
            assert not twfilter.keep("這個活動的贊助商是一家大公司。")
        finally:
            del os.environ["TWFILTER_OVERLAY_DIR"]


class TestValidation:
    def test_rejects_a_character_table_whose_rows_are_not_single_han_characters(
        self, overlay: Path
    ) -> None:
        write(overlay, "wenyan.txt", "矣哉")
        Tables.directory = overlay
        with pytest.raises(InvalidTableError, match=r"chars.*矣哉"):
            Tables.rows("wenyan.txt")

    def test_rejects_a_pair_table_whose_rows_carry_a_single_field(
        self, overlay: Path
    ) -> None:
        write(overlay, "mainland_hard.add.tsv", "信息")
        Tables.overlay = overlay
        with pytest.raises(InvalidTableError, match="pairs"):
            Tables.rows("mainland_hard.tsv")

    def test_rejects_a_term_table_whose_rows_carry_tabs(self, overlay: Path) -> None:
        write(overlay, "foreign_topics.add.txt", "北京\t首都")
        Tables.overlay = overlay
        with pytest.raises(InvalidTableError, match="terms"):
            Tables.rows("foreign_topics.txt")

    def test_accepts_a_table_name_it_does_not_know_treating_it_as_terms(
        self, overlay: Path
    ) -> None:
        write(overlay, "house_style.txt", "自訂用語")
        Tables.overlay = overlay
        assert Tables.rows("house_style.txt") == ("自訂用語",)

    def test_reads_lines_as_the_gem_does(self, overlay: Path) -> None:
        (overlay / "house_style.txt").write_bytes("甲\r\n\n乙\r丙\n\n丁\r".encode())
        Tables.overlay = overlay
        assert Tables.rows("house_style.txt") == ("甲", "乙\r丙", "丁")


def test_a_replacement_directory_without_a_manifest_has_an_empty_one(
    overlay: Path,
) -> None:
    write(overlay, "wenyan.txt", "矣")
    Tables.directory = overlay
    assert Tables.manifest() == {}


def test_the_overlay_is_read_from_the_environment_when_none_is_set(
    overlay: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(overlay, "cantonese.add.txt", "冧")
    monkeypatch.setenv("TWFILTER_OVERLAY_DIR", str(overlay))
    Tables.overlay = None
    assert Tables.overlay == overlay
    assert "冧" in Tables.rows("cantonese.txt")


def test_a_pair_row_drops_trailing_empty_fields(overlay: Path) -> None:
    write(overlay, "mainland_hard.add.tsv", "贊助商\t贊助廠商\t\t")
    Tables.overlay = overlay
    assert Tables.columns("mainland_hard.tsv")[-1] == ("贊助商", "贊助廠商")
    assert Checks.Lexicon.taiwan_form("贊助商") == "贊助廠商"


def test_a_replacement_directory_drops_the_derived_patterns(overlay: Path) -> None:
    for path in Tables.BUNDLED.iterdir():
        shutil.copy(path, overlay)
    (overlay / "erhua.txt").write_text("事兒\n這兒\n", encoding="utf-8")
    assert Checks.Erhua.offender("我們這兒很好") is None
    Tables.directory = overlay
    assert Checks.Erhua.offender("我們這兒很好") == "這兒"


def test_blank_lines_are_ignored(overlay: Path) -> None:
    write(overlay, "wenyan.txt", "矣", "", "哉")
    Tables.directory = overlay
    assert Tables.rows("wenyan.txt") == ("矣", "哉")


def test_an_added_row_already_present_is_kept_once(overlay: Path) -> None:
    write(overlay, "cantonese.add.txt", "佢")
    before = len(Tables.rows("cantonese.txt"))
    Tables.overlay = str(overlay)
    assert Tables.overlay == overlay
    assert len(Tables.rows("cantonese.txt")) == before
    assert Tables.names().count("cantonese.txt") == 1


def test_an_overlay_drops_every_derived_pattern_and_count(overlay: Path) -> None:
    write(overlay, "erhua.add.txt", "這兒")
    write(
        overlay,
        "taiwan_evidence.add.tsv",
        "哇\tparticles\t哇\t9\t100\t0\t100\t0\t100\t1.000\tno\t90001.000",
    )
    write(overlay, "admitted_uncharted.add.txt", "\U00020bb7")
    assert Checks.Erhua.offender("我們這兒很好") is None
    assert twfilter.Evidence.count("好哇") == 0
    assert twfilter.tier("\U00020bb7") is None
    Tables.overlay = overlay
    assert Checks.Erhua.offender("我們這兒很好") == "這兒"
    assert twfilter.Evidence.count("好哇") == 1
    assert twfilter.tier("\U00020bb7") == 0


def test_a_character_row_that_is_not_han_is_rejected_by_file_and_row(
    overlay: Path,
) -> None:
    write(overlay, "wenyan.txt", "矣", "a")
    Tables.directory = overlay
    expected = f'{overlay / "wenyan.txt"}: expected chars, got "a"'
    with pytest.raises(InvalidTableError) as raised:
        Tables.rows("wenyan.txt")
    assert str(raised.value) == expected


@pytest.mark.parametrize("row", ["\t資訊", "信息 資訊"])
def test_a_pair_row_needs_a_first_field_and_a_tab(overlay: Path, row: str) -> None:
    write(overlay, "mainland_hard.add.tsv", row)
    Tables.overlay = overlay
    with pytest.raises(InvalidTableError):
        Tables.rows("mainland_hard.tsv")


def test_a_table_replaced_by_the_overlay_is_validated(overlay: Path) -> None:
    write(overlay, "wenyan.txt", "矣哉")
    Tables.overlay = overlay
    with pytest.raises(InvalidTableError):
        Tables.rows("wenyan.txt")


def test_a_pair_is_removed_by_its_full_row(overlay: Path) -> None:
    write(overlay, "mainland_hard.remove.tsv", Tables.rows("mainland_hard.tsv")[0])
    Tables.overlay = overlay
    assert "信息" not in Checks.Lexicon.hard_terms


def test_a_space_inside_a_field_is_kept_and_a_pair_removed_by_it(
    overlay: Path,
) -> None:
    write(overlay, "mainland_soft.add.tsv", "電子 郵箱\t電子郵件\t0\t5")
    Tables.overlay = overlay
    assert Tables.columns("mainland_soft.tsv")[-1] == (
        "電子 郵箱",
        "電子郵件",
        "0",
        "5",
    )
    assert Tables.pairs("mainland_soft.tsv")["電子 郵箱"] == "電子郵件\t0\t5"
    write(overlay, "mainland_soft.remove.tsv", "電子 郵箱")
    Tables.overlay = overlay
    assert "電子 郵箱" not in Tables.pairs("mainland_soft.tsv")


def test_the_longest_erhua_form_that_starts_at_a_position_matches(
    overlay: Path,
) -> None:
    write(overlay, "erhua.add.txt", "玩兒命")
    Tables.overlay = overlay
    assert Checks.Erhua.offender("他開車真是玩兒命") == "玩兒命"


def test_a_character_keeps_the_most_common_tier_of_the_charts_that_list_it(
    overlay: Path,
) -> None:
    write(overlay, "moe_rare.add.txt", "的")
    Tables.overlay = overlay
    assert twfilter.tier("的") == twfilter.TIERS["common"]


GOOD_EVIDENCE = "高雄\tmarkers\t高雄\t1\t10\t0\t10\t0\t10\t1.000\tno\t101.000"


def test_an_evidence_row_with_a_trailing_empty_field_is_rejected(
    overlay: Path,
) -> None:
    write(overlay, "taiwan_evidence.tsv", GOOD_EVIDENCE + "\t")
    Tables.directory = overlay
    with pytest.raises(InvalidTableError):
        twfilter.Evidence.terms()


def test_an_evidence_row_with_an_integer_dominance_is_accepted(
    overlay: Path,
) -> None:
    write(overlay, "taiwan_evidence.tsv", GOOD_EVIDENCE.replace("101.000", "101"))
    Tables.directory = overlay
    assert twfilter.Evidence.terms() == ("高雄",)


def test_the_directory_is_read_from_the_environment_when_none_is_set(
    overlay: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(overlay, "wenyan.txt", "矣")
    monkeypatch.setenv("TWFILTER_DATA_DIR", str(overlay))
    Tables.directory = None
    assert Tables.rows("wenyan.txt") == ("矣",)
