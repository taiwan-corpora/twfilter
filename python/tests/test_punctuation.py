from twfilter import Punctuation


def normalize(text: str, *, collapse_repeats: bool = True) -> str:
    return Punctuation.normalize(text, collapse_repeats=collapse_repeats)


class TestNormalize:
    def test_maps_western_quotation_marks_onto_corner_brackets(self) -> None:
        assert normalize("他說“好”。") == "他說「好」。"
        assert normalize("他說“我讀了‘論語’”。") == "他說「我讀了『論語』」。"

    def test_leaves_the_latin_apostrophe_alone(self) -> None:
        assert normalize("don't") == "don't"

    def test_maps_the_separator_dot_onto_u2027(self) -> None:
        assert normalize("馬丁·路德") == "馬丁‧路德"
        assert normalize("馬丁・路德") == "馬丁‧路德"

    def test_renders_the_ellipsis_as_exactly_two_code_points(self) -> None:
        assert normalize("等等...") == "等等……"
        assert normalize("等等…") == "等等……"
        assert normalize("等等…………") == "等等……"

    def test_renders_the_dash_as_two_box_drawing_characters(self) -> None:
        assert normalize("他來了—帶著雨傘。") == "他來了──帶著雨傘。"

    def test_widens_halfwidth_punctuation_adjacent_to_han(self) -> None:
        assert normalize("你好,世界.") == "你好，世界。"
        assert normalize("真的嗎?是的!") == "真的嗎？是的！"

    def test_preserves_the_decimal_point_between_digits(self) -> None:
        assert normalize("圓周率是3.14。") == "圓周率是3.14。"

    def test_narrows_fullwidth_latin(self) -> None:
        assert normalize("ＰＤＦ檔案") == "PDF檔案"

    def test_removes_whitespace_between_han_and_around_fullwidth_punctuation(
        self,
    ) -> None:
        assert normalize("你 好 世 界") == "你好世界"
        assert normalize("你好 ， 世界 。") == "你好，世界。"

    def test_collapses_repeated_terminators_unless_asked_not_to(self) -> None:
        assert normalize("真的嗎？？？") == "真的嗎？"
        assert normalize("真的嗎？？？", collapse_repeats=False) == "真的嗎？？？"

    def test_canonicalises_the_wave_dash(self) -> None:
        assert normalize("三〜五天") == "三～五天"

    def test_strips_only_the_whitespace_the_gem_strips(self) -> None:
        assert normalize("\x00 你好 \t") == "你好"
        assert normalize("\u3000你好\u3000") == "\u3000你好\u3000"


class TestOffenders:
    def test_reports_characters_outside_the_inventory(self) -> None:
        assert Punctuation.offenders("你好★世界") == ["★"]
        assert Punctuation.offenders("你好，world 3.14「引號」") == []

    def test_admits_ascii_punctuation_that_survives_normalization(self) -> None:
        assert Punctuation.offenders("email@example.com #tag under_score") == []

    def test_admits_bopomofo_and_its_tone_marks(self) -> None:
        assert Punctuation.offenders("ㄅㄆㄇㄈˊˇˋ˙") == []

    def test_narrows_the_inventory_under_the_strict_setting(self) -> None:
        assert Punctuation.offenders("三～五天", punctuation="wide") == []
        assert Punctuation.offenders("三～五天", punctuation="strict") == ["～"]

    def test_agrees_with_the_character_predicate(self) -> None:
        text = "你好★世界ˊ ㄅ A9～﹏"
        expected = list(
            dict.fromkeys(char for char in text if not Punctuation.is_acceptable(char))
        )
        assert Punctuation.offenders(text) == expected


def test_composes_to_nfc_rewrites_every_occurrence_and_trims_the_ends() -> None:
    assert Punctuation.normalize("café") == "café"
    assert Punctuation.normalize("你好,世界,再見.") == "你好，世界，再見。"
    assert Punctuation.normalize("真的嗎？？？好啊！！！") == "真的嗎？好啊！"
    assert Punctuation.normalize("  你好  ") == "你好"
    assert not Punctuation.normalize(None)


def test_folds_fullwidth_symbols_through_the_width_table() -> None:
    assert Punctuation.normalize("＃標籤＄１００［註］") == "#標籤$100[註]"


def test_lists_each_offending_character_once() -> None:
    assert Punctuation.offenders("你好★★世界") == ["★"]


def test_judges_against_the_wide_inventory_unless_told_otherwise() -> None:
    assert Punctuation.is_acceptable("～")
    assert not Punctuation.is_acceptable("～", inventory=Punctuation.STRICT)
