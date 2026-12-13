import json

import pytest

import twfilter
from tests.helpers import rejections
from twfilter import Han, Policy, Punctuation


class TestAcceptedInput:
    def test_coerces_anything_with_a_string_form(self) -> None:
        for value in [None, "", "   ", 42, "symbol", object()]:
            twfilter.examine(value)

    def test_reports_empty_input_rather_than_raising(self) -> None:
        assert rejections(None) == ["empty"]
        assert rejections("   ") == ["empty"]

    def test_reports_the_absence_of_han_rather_than_raising(self) -> None:
        assert "no_han" in rejections("LINE Pay 2024")

    def test_accepts_text_of_arbitrary_length(self) -> None:
        twfilter.examine("這是一個測試句子。" * 20_000)

    def test_raises_for_bytes_and_for_lone_surrogates(self) -> None:
        with pytest.raises(TypeError):
            twfilter.examine("這個政策很重要".encode("big5"))
        with pytest.raises(UnicodeEncodeError):
            twfilter.examine("這個政策\udcc3很重要")
        with pytest.raises(UnicodeEncodeError):
            twfilter.normalize("\ud83d\ude00")

    def test_counts_a_supplementary_character_as_one_character(self) -> None:
        report = twfilter.examine("這個字\U00020bb7不在任何字表裡面")
        assert report.han == 12
        assert "unlisted" in report.codes
        assert twfilter.sentences("\U00020bb7。\U00020bb7") == [
            "\U00020bb7。",
            "\U00020bb7",
        ]


class TestOutput:
    def test_serializes_every_finding_in_check_order(self) -> None:
        assert twfilter.examine("这个信息很重要").to_dict() == {
            "text": "这个信息很重要",
            "ok": False,
            "tier": None,
            "han": 7,
            "evidence": 0,
            "findings": [
                {
                    "check": "script",
                    "code": "simplified",
                    "severity": "reject",
                    "detail": "这个",
                },
                {
                    "check": "script",
                    "code": "unlisted",
                    "severity": "reject",
                    "detail": "这个",
                },
                {
                    "check": "lexicon",
                    "code": "mainland",
                    "severity": "reject",
                    "detail": "信息",
                },
            ],
        }

    def test_partitions_findings_into_rejects_and_marks(self) -> None:
        report = twfilter.examine("行政院回應了北京的聲明並轉發信息")
        assert sorted(report.rejects + report.marks, key=report.findings.index) == list(
            report.findings
        )

    def test_serializes_to_plain_data(self) -> None:
        payload = twfilter.examine("这个信息很重要").to_dict()
        assert set(payload) == {"text", "ok", "tier", "han", "evidence", "findings"}
        json.dumps(payload)
        assert all(
            {"check", "code", "severity"} <= set(finding)
            for finding in payload["findings"]
        )

    def test_omits_an_absent_detail(self) -> None:
        assert twfilter.examine("").to_dict()["findings"] == [
            {"check": "shape", "code": "empty", "severity": "reject"}
        ]

    def test_reports_the_highest_tier_reached_or_none_for_an_unlisted_character(
        self,
    ) -> None:
        assert twfilter.examine("我喜歡吃飯").tier == 0
        tier = twfilter.examine("饕餮").tier
        assert tier is not None
        assert tier > 0
        assert twfilter.examine("这个").tier is None

    def test_reports_and_findings_are_frozen(self) -> None:
        report = twfilter.examine("这个信息很重要")
        with pytest.raises(AttributeError):
            report.han = 0  # type: ignore[misc]
        with pytest.raises(AttributeError):
            report.findings[0].code = "other"  # type: ignore[misc]
        assert isinstance(report.findings, tuple)
        assert not hasattr(report, "__dict__")


class TestPolicies:
    def test_are_value_objects_that_derive_without_mutating(self) -> None:
        base = Policy.corpus()
        derived = base.with_(max_tier="common")
        assert base.max_tier == "rare"
        assert derived.max_tier == "common"
        assert derived.han_range == base.han_range
        assert base == Policy.corpus()
        with pytest.raises(AttributeError):
            base.max_tier = "common"  # type: ignore[misc]

    def test_reject_latin_words_when_allow_latin_is_off(self) -> None:
        policy = Policy.corpus().with_(allow_latin=False)
        assert twfilter.examine(
            "我們今天要去LINE公司開會討論合作", policy=policy
        ).reasons == ["latin: LINE"]
        assert twfilter.keep("我們今天要去LINE公司開會討論合作")

    def test_mark_rather_than_reject_converted_orthography_on_request(
        self,
    ) -> None:
        report = twfilter.examine(
            "他站在門裏面等了很久的時間。",
            policy=Policy.corpus().with_(orthography_rejects=False),
        )
        assert report.ok
        assert [finding.code for finding in report.marks] == ["converted_orthography"]

    def test_impose_no_shape_constraint_under_permissive(self) -> None:
        assert rejections("好") == ["too_short"]
        assert rejections("好", policy=Policy.permissive()) == []


class TestNormalization:
    def test_is_idempotent(self) -> None:
        for text in ["他說“好”...", "等等……", "三〜五天", "你好,世界.", "ＰＤＦ檔案"]:
            once = twfilter.normalize(text)
            assert twfilter.normalize(once) == once, text

    def test_never_introduces_a_character_outside_the_wide_inventory(self) -> None:
        text = "他說“好”…請看ＰＤＦ・第3.14節，2024年—結束"
        assert Punctuation.offenders(twfilter.normalize(text)) == []

    def test_preserves_every_han_character(self) -> None:
        text = "他說“好”……請看ＰＤＦ檔案，第３章。"
        assert Han.count(twfilter.normalize(text)) == Han.count(text)


class TestHanCounting:
    def test_counts_han_characters_in_every_plane_and_nothing_else(self) -> None:
        texts = ["台北101大樓", "Taipei 101", "\U00020bb7字", "１２３", "ㄅㄆㄇ", "〇"]
        assert [Han.count(text) for text in texts] == [4, 0, 2, 0, 0, 1]

    def test_separates_the_planes_a_taiwanese_font_renders_from_the_rest_of_han(
        self,
    ) -> None:
        assert [Han.is_basic(char) for char in ["中", "㐀", "\U00020bb7", "老"]] == [
            True,
            True,
            False,
            False,
        ]


def test_han_runs_and_ratio() -> None:
    assert Han.runs("臺北101大樓\U00020bb7字") == ["臺北", "大樓\U00020bb7字"]
    assert Han.runs("LINE") == []
    assert Han.ratio("臺北ab") == 0.5
    assert Han.ratio("") == 0.0
