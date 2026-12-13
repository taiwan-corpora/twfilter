from pathlib import Path

from twfilter import Punctuation

SOURCES = sorted(
    (Path(__file__).resolve().parents[1] / "src" / "twfilter").glob("*.py")
)


class TestPunctuation:
    def test_pins_the_ascii_punctuation_set(self) -> None:
        assert "".join(sorted(Punctuation.LATIN)) == "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}"
        assert len(Punctuation.LATIN) == 31

    def test_admits_the_ascii_characters_most_exposed_to_escaping_damage(self) -> None:
        for char in ["#", "@", "_", "{", "}", "$", "^", "`", "|", "\\"]:
            assert char in Punctuation.LATIN, char
        assert Punctuation.offenders("#tag @user snake_case ${var}") == []

    def test_pins_the_taiwan_punctuation_set(self) -> None:
        assert (
            "".join(sorted(Punctuation.TAIWAN))
            == "—…‧─、。〈〉《》「」『』【】〔〕！（），：；？"
        )
        assert len(Punctuation.TAIWAN) == 25

    def test_pins_the_strict_and_wide_inventories(self) -> None:
        assert len(Punctuation.STRICT) == 63
        assert len(Punctuation.WIDE) == 79
        assert Punctuation.WIDE > Punctuation.STRICT

    def test_pins_the_width_folding_table(self) -> None:
        assert len(Punctuation.WIDTH) == 24
        for wide, narrow in Punctuation.WIDTH.items():
            assert ord(wide) - ord(narrow) == 0xFEE0, f"{wide} → {narrow}"


class TestSources:
    def test_spell_every_non_ascii_character_as_an_escape(self) -> None:
        assert SOURCES
        for path in SOURCES:
            assert path.read_bytes().isascii(), path.name
