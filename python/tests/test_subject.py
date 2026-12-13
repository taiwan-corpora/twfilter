import twfilter
from tests.helpers import codes
from twfilter import Subject

COMPATIBILITY = "我們去意大利旅行了三個星期"


def test_judges_a_cjk_compatibility_ideograph_as_the_unified_character() -> None:
    assert "unlisted" not in codes("老師說這個政策很重要")
    assert twfilter.tier("老師") == 0


def test_returns_the_callers_text_unchanged() -> None:
    assert twfilter.examine(COMPATIBILITY).text == COMPATIBILITY


def test_quotes_the_callers_spelling_in_every_detail() -> None:
    finding = next(
        entry
        for entry in twfilter.examine(COMPATIBILITY).findings
        if entry.code == "mainland"
    )
    assert finding.detail == "意大利"
    assert finding.detail in COMPATIBILITY


def test_maps_decomposed_sequences_back_to_the_callers_grapheme_clusters() -> None:
    text = "這是cafe\u0301的信息系統說明"
    report = twfilter.examine(text)
    for detail in (finding.detail for finding in report.findings):
        assert detail is None or detail in text or detail[0].isdigit()
    assert (
        next(entry for entry in report.findings if entry.code == "mainland").detail
        == "信息"
    )


def test_leaves_text_that_is_already_in_nfc_untouched() -> None:
    subject = Subject("這個政策有沒有經過完整評估")
    assert subject.text is subject.source


def test_quotes_a_whole_cluster_when_a_variation_selector_follows_a_han_character() -> (
    None
):
    report = twfilter.examine("葛\U000e0100城的信息老")
    assert "信息" in [finding.detail for finding in report.findings]
    assert Subject("葛\U000e0100老").original("葛") == "葛\U000e0100"


def test_returns_a_fragment_it_cannot_locate_or_an_empty_one_as_given() -> None:
    subject = Subject("這是café的說明")
    assert subject.original("不在這裡") == "不在這裡"
    assert not subject.original("")
    assert subject.original("café") == "café"


def test_searches_and_measures_the_nfc_form() -> None:
    subject = Subject("這是café")
    assert subject.include("café")
    assert "café" in subject
    assert not subject.include("cafe")
    assert subject.ratio == 2 / 6
    assert Subject("").ratio == 0.0


def test_lists_the_characters_of_the_nfc_form() -> None:
    assert Subject("臺北café").chars == ["臺", "北", "c", "a", "f", "é"]


def test_maps_a_cluster_whose_nfc_form_is_longer_than_one_character() -> None:
    report = twfilter.examine("ë́的信息系統說明文件")
    found = [
        finding.detail for finding in report.findings if finding.code == "mainland"
    ]
    assert found == ["信息"]


def test_takes_the_corpus_policy_unless_told_otherwise() -> None:
    assert Subject("好").policy == twfilter.Policy.corpus()
