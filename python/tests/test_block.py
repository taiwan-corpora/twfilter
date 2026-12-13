from twfilter import Block, Evidence, Policy

PASSING = "這是高雄的政策說明。"
PLAIN = "今天天氣很好我們出去走走。"
FAILING = "这是大陆的政策说明。"


class TestJudge:
    def test_keeps_a_window_whose_members_pass_and_which_carries_taiwan_evidence(
        self,
    ) -> None:
        assert len(Block.judge([PASSING] * 10)) == 10

    def test_drops_a_window_contaminated_by_a_single_failing_member(self) -> None:
        assert Block.judge([FAILING] * 10) == []

    def test_drops_a_window_that_carries_no_taiwan_evidence(self) -> None:
        assert Block.judge(["今天天氣很好我們出去走走。"] * 10) == []

    def test_tolerates_failing_members_up_to_the_policy_share_and_drops_only_those(
        self,
    ) -> None:
        window = [PASSING] * 9 + [FAILING]
        assert (
            Block.judge(window, policy=Policy.corpus().with_(block_tolerance=0.1))
            == window[:9]
        )

    def test_requires_the_policy_evidence_rate_per_100_sentences(self) -> None:
        window = [PASSING] * 10
        assert (
            len(
                Block.judge(
                    window, policy=Policy.corpus().with_(evidence_per_100=100.0)
                )
            )
            == 10
        )
        assert (
            Block.judge(window, policy=Policy.corpus().with_(evidence_per_100=101.0))
            == []
        )


class TestEachKept:
    LINES = [PASSING] * 4 + [FAILING] + [PASSING] * 4

    def test_judges_consecutive_windows_of_the_given_size_including_a_short_last_one(
        self,
    ) -> None:
        assert list(Block.each_kept(self.LINES, size=5)) == self.LINES[-4:]

    def test_yields_lazily(self) -> None:
        kept = Block.each_kept(self.LINES, size=5)
        assert next(kept) == PASSING
        assert len([PASSING, *kept]) == 4


class TestEdges:
    def test_keeps_nothing_from_an_empty_window(self) -> None:
        assert Block.judge([]) == []

    def test_keeps_a_window_whose_failing_share_equals_the_tolerance(self) -> None:
        policy = Policy.corpus().with_(block_tolerance=0.2)
        window = [PASSING] * 8 + [FAILING] * 2
        assert Block.judge(window, policy=policy) == [PASSING] * 8
        assert Block.judge([PASSING] * 7 + [FAILING] * 3, policy=policy) == []

    def test_judges_no_empty_trailing_window(self) -> None:
        assert len(list(Block.each_kept([PASSING] * 10, size=5))) == 10
        assert list(Block.each_kept([], size=5)) == []


def test_each_kept_yields_the_kept_lines_themselves() -> None:
    assert list(Block.each_kept(TestEachKept.LINES, size=5)) == TestEachKept.LINES[-4:]


def test_applies_the_given_policy_to_every_window() -> None:
    short = ["高雄好"] * 7
    policy = Policy.corpus().with_(han_range=(1, 60))
    assert list(Block.each_kept(short, size=5)) == []
    assert list(Block.each_kept(short, size=5, policy=policy)) == short
    assert Block.judge(short, policy=policy) == short


def test_an_integer_evidence_rate_behaves_like_the_equal_float() -> None:
    window = ["我昨天有看電影。"] + [PLAIN] * 149
    for rate in (1, 1.0):
        policy = Policy.corpus().with_(evidence_per_100=rate)
        assert Block.judge(window, policy=policy) == [], rate
        assert len(Block.judge(window[:100], policy=policy)) == 100, rate


def test_counts_evidence_per_sentence_so_no_term_spans_two() -> None:
    split = ["我們明天要去臺", "南找朋友吃飯。"]
    whole = ["我們明天要去臺南", "南投也很漂亮。"]
    assert Evidence.count("".join(split)) == 1
    assert Block.judge(split) == []
    assert Block.judge(whole) == whole


def test_sums_the_evidence_of_every_sentence_in_the_window() -> None:
    window = ["我們搭捷運去行政院開會。"] + [PLAIN] * 199
    assert len(Block.judge(window)) == 200
    assert Block.judge([*window, PLAIN]) == []


def test_selects_evidence_terms_at_the_policy_dominance_threshold() -> None:
    window = ["這是臺灣的政策說明。"] * 10
    recall = Policy.corpus().with_(evidence_dominance=2.0)
    assert Block.judge(window) == []
    assert Block.judge(window, policy=recall) == window


def test_judges_windows_of_size_lines_unless_told_otherwise() -> None:
    lines = TestEachKept.LINES
    assert list(Block.each_kept(lines)) == list(Block.each_kept(lines, size=Block.SIZE))
