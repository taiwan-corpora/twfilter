import time
from typing import TYPE_CHECKING

from twfilter import Policy, Sentences

if TYPE_CHECKING:
    from collections.abc import Callable


def split(text: str, *, clause: bool = True) -> list[str]:
    return Sentences.split(text, clause=clause)


def fastest(action: Callable[[], object], repeats: int = 7) -> float:
    return min(timed(action) for _ in range(repeats))


def timed(action: Callable[[], object]) -> float:
    started = time.perf_counter()
    action()
    return time.perf_counter() - started


class TestSplit:
    def test_breaks_on_terminal_punctuation(self) -> None:
        assert split("我來了。他走了。") == ["我來了。", "他走了。"]

    def test_keeps_a_closing_bracket_with_its_own_sentence(self) -> None:
        assert split("他說：「好。」我走了。") == ["他說：「好。」", "我走了。"]

    def test_treats_the_six_dot_ellipsis_as_one_terminator(self) -> None:
        assert split("等等……然後呢？") == ["等等……", "然後呢？"]

    def test_does_not_break_on_the_enumeration_comma(self) -> None:
        assert split("蘋果、香蕉、橘子都很好吃。") == ["蘋果、香蕉、橘子都很好吃。"]

    def test_breaks_on_the_semicolon_only_when_clause_splitting_is_enabled(
        self,
    ) -> None:
        assert split("他來了；我走了。") == ["他來了；", "我走了。"]
        assert split("他來了；我走了。", clause=False) == ["他來了；我走了。"]

    def test_keeps_a_trailing_fragment_that_carries_no_terminator(self) -> None:
        assert split("我來了。他還在路上") == ["我來了。", "他還在路上"]

    def test_does_not_break_inside_a_run_of_terminators(self) -> None:
        assert split("真的嗎？！") == ["真的嗎？！"]

    def test_returns_a_document_without_terminators_as_one_piece(self) -> None:
        text = "第一項" * 5000
        assert split(text) == [text]

    def test_loses_no_character_and_duplicates_none(self) -> None:
        text = "他說：「好。」我走了……真的嗎？！那就這樣；再見。尾巴"
        assert "".join(split(text)) == text

    def test_runs_in_time_linear_by_the_fastest_of_7_runs_at_1x_and_8x(self) -> None:
        unit = "這是一個測試句子，用來量測分句的速度。"
        small = fastest(lambda: split(unit * 1_000))
        large = fastest(lambda: split(unit * 8_000))
        assert large / max(small, 1e-6) < 24.0


class TestShaped:
    def test_applies_the_han_count_and_ratio_of_the_policy(self) -> None:
        assert Sentences.is_shaped("這個政策有沒有經過完整的評估？")
        assert not Sentences.is_shaped("好。")
        assert not Sentences.is_shaped("abcdefghijklmnop 你好嗎？")


class TestSplitEdges:
    def test_returns_nothing_for_empty_or_blank_gaps(self) -> None:
        assert split("") == []
        assert Sentences.split(None) == []
        assert split(" \n\t ") == []
        assert split("我來了。  他走了。") == ["我來了。", "他走了。"]


class TestTerminal:
    def test_is_true_only_when_the_text_ends_in_a_terminator(self) -> None:
        assert all(
            Sentences.is_terminal(text)
            for text in ["好。", "好！", "好？", "好……", "好‼", "好⁉"]
        )
        assert not any(
            Sentences.is_terminal(text) for text in ["好；", "好」", "好。」", "好", ""]
        )


class TestShapedEdges:
    def test_rejects_empty_text(self) -> None:
        assert not Sentences.is_shaped("")
        assert not Sentences.is_shaped("", policy=Policy.permissive())

    def test_includes_both_ends_of_the_han_range_and_the_ratio_threshold(
        self,
    ) -> None:
        assert Sentences.is_shaped("我們去公園走")
        assert Sentences.is_shaped("好" * 60)
        assert not Sentences.is_shaped("好" * 61)
        assert Sentences.is_shaped("我們今天下午去公園散步了嗎abcdefg")
        assert not Sentences.is_shaped("我們今天下午去公園散步了嗎abcdefgh")


def test_collapses_whitespace_inside_a_sentence() -> None:
    assert split("我 \n\t 來了。") == ["我 來了。"]


def test_collapses_every_whitespace_run() -> None:
    assert split("我  來  了。") == ["我 來 了。"]


def test_trims_the_whitespace_around_a_trailing_fragment() -> None:
    assert split("你好。再見  ") == ["你好。", "再見"]
