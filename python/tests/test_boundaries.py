import unicodedata

import pytest

import twfilter
from tests.helpers import codes, marks, rejections
from twfilter import Policy, Tables

CORPUS = Policy.corpus()
PUBLISHABLE = Policy.publishable()
PERMISSIVE = Policy.permissive()
POLICIES = (CORPUS, PUBLISHABLE, PERMISSIVE)
THIRTEEN = "我們今天下午去公園散步了嗎"
FOURTEEN = "我們今天下午去公園散步了好嗎"
EIGHTEEN = "徚尢㭉𧃒㡼𧙧𠭣梎𤲒㿼䪲𩒖㬈𩅅䵖𦇚𪄅䳸"
COMPATIBILITY = [
    char
    for char in Tables.rows("moe_rare.txt")
    if 0x2F800 <= ord(char) <= 0x2FA1F
    and unicodedata.normalize("NFC", char) in EIGHTEEN
]


def details(text: object, code: str, policy: Policy | None = None) -> list[str | None]:
    report = twfilter.examine(text, policy=policy)
    return [finding.detail for finding in report.findings if finding.code == code]


class TestEmpty:
    @pytest.mark.parametrize("text", ["", None, " ", " \t\n", "\0"])
    def test_is_the_only_finding_for_empty_and_ascii_whitespace_input(
        self, text: str | None
    ) -> None:
        for policy in POLICIES:
            assert codes(text, policy) == ["empty"]

    @pytest.mark.parametrize("text", ["　", "。", "。，！？"])
    def test_does_not_cover_the_ideographic_space_or_punctuation(
        self, text: str
    ) -> None:
        assert rejections(text) == ["no_han", "too_short", "low_han_ratio"]
        assert rejections(text, PERMISSIVE) == ["no_han", "too_short"]


class TestNoHan:
    def test_fires_on_zero_han_characters_and_not_on_one(self) -> None:
        assert "no_han" in rejections("LINE Pay 2024")
        assert "no_han" not in codes("LINE Pay 好")
        assert codes("LINE Pay 好", PERMISSIVE) == []


class TestLength:
    def test_bounds_the_corpus_policy_at_6_and_60(self) -> None:
        assert details("我們去公園", "too_short") == ["5"]
        assert codes("我們去公園走") == []
        assert codes("好" * 60) == []
        assert details("好" * 61, "too_long") == ["61"]

    def test_bounds_the_publishable_policy_at_6_and_40(self) -> None:
        assert details("我們去公園", "too_short", PUBLISHABLE) == ["5"]
        assert codes("我們去公園走", PUBLISHABLE) == []
        assert codes("好" * 40, PUBLISHABLE) == []
        assert details("好" * 41, "too_long", PUBLISHABLE) == ["41"]

    def test_admits_one_han_character_and_no_upper_bound_under_permissive(
        self,
    ) -> None:
        assert codes("好", PERMISSIVE) == []
        assert codes("好" * 5000, PERMISSIVE) == []
        assert details("LINE", "too_short", PERMISSIVE) == ["0"]

    def test_counts_han_characters_not_code_points(self) -> None:
        policy = PERMISSIVE.with_(han_range=(6, 60))
        assert details("我們去公園abcdefghij", "too_short", policy) == ["5"]


class TestLowHanRatio:
    def test_admits_the_corpus_threshold_and_rejects_below_it(self) -> None:
        assert codes(f"{THIRTEEN}abcdefg") == []
        assert details(f"{THIRTEEN}abcdefgh", "low_han_ratio") == ["0.62"]

    def test_admits_the_publishable_threshold_and_rejects_below_it(self) -> None:
        assert codes(f"{FOURTEEN}abcdef", PUBLISHABLE) == []
        assert details(f"{FOURTEEN}abcdefg", "low_han_ratio", PUBLISHABLE) == ["0.67"]

    def test_counts_punctuation_and_spaces_in_the_denominator(self) -> None:
        assert details(f"{THIRTEEN}，。、；：？！", "low_han_ratio") == []
        assert details(f"{THIRTEEN}，。、；：？！ ", "low_han_ratio") == ["0.62"]

    def test_measures_the_nfc_form(self) -> None:
        assert details(f"{THIRTEEN}abcdefé", "low_han_ratio") == []
        assert details(f"{THIRTEEN}abcdefé", "low_han_ratio") == []


class TestJunkCharacters:
    def test_rejects_a_mark_outside_the_wide_inventory_under_every_policy(
        self,
    ) -> None:
        for policy in POLICIES:
            assert details("我們今天下午去公園散步★", "junk_characters", policy) == [
                "★"
            ]

    def test_admits_the_wave_dash_under_wide_and_rejects_it_under_strict(
        self,
    ) -> None:
        assert codes("我們今天下午去公園散步～") == []
        assert details("我們今天下午去公園散步～", "junk_characters", PUBLISHABLE) == [
            "～"
        ]

    def test_admits_halfwidth_and_fullwidth_sentence_punctuation_under_strict(
        self,
    ) -> None:
        assert codes("我們今天下午去公園散步，好嗎？", PUBLISHABLE) == []
        assert codes("我們今天下午去公園散步,好嗎?", PUBLISHABLE) == []

    def test_rejects_fullwidth_digits_and_letters_until_normalized(self) -> None:
        assert details("我們今天下午搭１２３路公車", "junk_characters") == ["１２３"]
        assert details("我們今天下午搭ＬＩＮＥ公車", "junk_characters") == ["ＬＩＮＥ"]
        assert codes(twfilter.normalize("我們今天下午搭１２３路公車")) == []
        assert codes("我們今天下午搭123路公車") == []

    def test_rejects_kana_hangul_cyrillic_and_emoji(self) -> None:
        assert details("我們今天下午去ソウル開會", "junk_characters") == ["ソウル"]
        assert details("我們今天下午去서울開會", "junk_characters") == ["서울"]
        assert details("我們今天下午去公園😀", "junk_characters") == ["😀"]
        assert details("我們今天下午去Москва開會", "junk_characters") == ["Моск"]

    def test_admits_bopomofo_with_its_tone_marks(self) -> None:
        assert codes("我們今天下午去公園ㄅㄆㄇˊ") == []

    def test_rejects_a_combining_mark_nfc_cannot_compose(self) -> None:
        assert details("這個政策很重要嗎́", "junk_characters") == ["́"]

    def test_quotes_at_most_four_offenders(self) -> None:
        assert details("我們今天下午去公園散步①②③④⑤", "junk_characters") == ["①②③④"]


class TestLatin:
    STRICT = CORPUS.with_(allow_latin=False)

    def test_rejects_ascii_letters_only_when_allow_latin_is_off(self) -> None:
        assert details("我們今天下午去LINE公司開會", "latin", self.STRICT) == ["LINE"]
        assert codes("我們今天下午去LINE公司開會") == []
        assert codes("我們今天下午去公司開會", self.STRICT) == []

    def test_leaves_fullwidth_letters_to_junk_characters(self) -> None:
        assert codes("我們今天下午去ＬＩＮＥ公司開會", self.STRICT) == [
            "junk_characters"
        ]

    def test_quotes_at_most_four_words(self) -> None:
        assert details("我們用A跟B還有C跟D以及E討論", "latin", self.STRICT) == [
            "A B C D"
        ]


class TestScript:
    def test_simplified_fires_on_one_character_and_not_its_traditional_form(
        self,
    ) -> None:
        assert rejections("我們今天下午去公园散步") == ["simplified", "unlisted"]
        assert codes("我們今天下午去公園散步") == []

    def test_simplified_quotes_at_most_four_distinct_characters(self) -> None:
        assert details("这个政策没有经过评估吗", "simplified") == ["这个没经"]

    def test_converted_orthography_rejects_or_marks(self) -> None:
        text = "我們今天下午去門裏面散步"
        assert rejections(text) == ["converted_orthography"]
        lenient = CORPUS.with_(orthography_rejects=False)
        assert marks(text, lenient) == ["converted_orthography"]
        assert codes("我們今天下午去門裡面散步") == []

    def test_unlisted_fires_on_extension_b_outside_every_chart(self) -> None:
        assert details("我們今天下午去\U00020bb7家散步", "unlisted") == ["\U00020bb7"]
        assert codes("我們今天下午去\U000201a9家散步") == []
        assert twfilter.tier("\U000201a9") == 2

    def test_unlisted_is_not_also_above_tier(self) -> None:
        assert codes("我們今天下午去\U00020bb7家散步", PUBLISHABLE) == ["unlisted"]

    def test_above_tier_never_fires_under_corpus(self) -> None:
        assert codes("我們今天下午去饕餮家散步") == []
        assert codes("我們今天下午去\U000201a9家散步") == []

    def test_above_tier_rejects_every_chart_beyond_common_under_publishable(
        self,
    ) -> None:
        assert details("我們今天下午去饕餮家散步", "above_tier", PUBLISHABLE) == [
            "饕餮"
        ]
        assert details("我們今天下午去\U000201a9家散步", "above_tier", PUBLISHABLE) == [
            "\U000201a9"
        ]

    def test_above_tier_follows_a_secondary_limit(self) -> None:
        secondary = CORPUS.with_(max_tier="secondary")
        assert codes("我們今天下午去饕餮家散步", secondary) == []
        assert codes("我們今天下午去\U000201a9家散步", secondary) == ["above_tier"]


class TestEighteenRareCharacters:
    def test_are_charted_at_both_code_points(self) -> None:
        assert len(COMPATIBILITY) == 18
        normalized = sorted(
            unicodedata.normalize("NFC", char) for char in COMPATIBILITY
        )
        assert normalized == sorted(EIGHTEEN)

    @pytest.mark.parametrize("char", [*EIGHTEEN, *COMPATIBILITY])
    def test_are_accepted_under_corpus_and_above_tier_under_publishable(
        self, char: str
    ) -> None:
        text = f"這個字{char}在罕用字表裡"
        assert twfilter.tier(char) == 2
        assert codes(text) == []
        assert twfilter.examine(text, policy=PUBLISHABLE).reasons == [
            f"above_tier: {char}"
        ]

    def test_leave_the_other_compatibility_forms_at_their_tier(self) -> None:
        assert twfilter.tier("\U0002f85c") == 1
        assert twfilter.tier("\U0002f920") == 0


class TestLexicon:
    def test_mainland_fires_on_a_contiguous_marker_only(self) -> None:
        assert details("這是一份很重要的信息資料", "mainland") == ["信息"]
        assert codes("這是一份很重要的信，息資料") == []

    def test_mainland_mask_and_bare_occurrence(self) -> None:
        assert codes("攜手互聯網大學開設實戰課程") == []
        assert details("攜手互聯網大學開設實戰課程也談互聯網", "mainland") == ["互聯網"]

    def test_mainland_quotes_at_most_four_markers(self) -> None:
        text = "信息文檔軟件芯片公交車都是這樣寫的"
        assert details(text, "mainland") == ["信息 文檔 軟件 芯片"]

    def test_mainland_soft_marks_or_rejects_by_policy(self) -> None:
        text = "這個視頻的畫質很不錯喔"
        assert marks(text) == ["mainland_soft"]
        assert marks(text, PERMISSIVE) == ["mainland_soft"]
        assert rejections(text, PUBLISHABLE) == ["mainland_soft"]
        assert details("這個視頻跟運行的質量都不錯", "mainland_soft") == [
            "視頻 運行 質量"
        ]

    def test_cantonese_fires_on_one_character(self) -> None:
        assert rejections("佢今天下午去公園散步") == ["cantonese"]
        assert codes("他今天下午去公園散步") == []

    def test_regional_fires_on_a_hong_kong_form_of_common_characters(self) -> None:
        assert details("我們今天下午唔該你幫忙一下", "regional") == ["唔該"]
        assert codes("我們今天下午唔該你幫忙一下") == ["regional"]
        assert codes("我們今天下午謝謝你幫忙一下") == []
        assert details("這家店的雪櫃裡有三文治", "regional") == ["雪櫃 三文治"]

    def test_foreign_topic_marks_or_rejects_by_policy(self) -> None:
        assert marks("我們今天下午去北京開會") == ["foreign_topic"]
        assert rejections("我們今天下午去北京開會", PUBLISHABLE) == ["foreign_topic"]

    @pytest.mark.parametrize(
        "place",
        ["北京路", "北京西路", "北京二段路", "北京西二段路", "北京街", "北京夜市"],
    )
    def test_foreign_topic_is_suppressed_by_every_address_suffix(
        self, place: str
    ) -> None:
        assert codes(f"我們今天下午去{place}開會") == []

    def test_foreign_topic_fires_only_when_bare_occurrences_outnumber_addresses(
        self,
    ) -> None:
        assert codes("我們今天下午去北京路跟北京街開會") == []
        assert marks("我們今天下午去北京西路跟北京開會") == ["foreign_topic"]


class TestErhua:
    @pytest.mark.parametrize("form", ["事兒", "玩兒", "點兒"])
    def test_rejects_each_listed_form(self, form: str) -> None:
        assert details(f"他說的{form}我們都知道", "erhua") == [form]

    def test_does_not_reject_the_unlisted_form(self) -> None:
        assert codes("我們這兒的天氣很好喔") == []

    def test_skips_a_headed_form_and_finds_a_later_offender(self) -> None:
        assert codes("我們不出來玩兒藝節看看嗎") == []
        assert details("我們不出來玩兒藝節，玩兒一下再回去", "erhua") == ["玩兒"]


class TestLiteraryDensity:
    def test_needs_at_least_8_han_characters(self) -> None:
        assert codes("吾矣好好好好好") == []
        assert details("吾矣好好好好好好", "literary_density") == ["25%"]

    def test_needs_at_least_2_particle_hits(self) -> None:
        assert codes("吾好好好好好好好好") == []

    def test_needs_a_density_above_the_threshold(self) -> None:
        assert codes("吾矣" + "好" * 38) == []
        assert details("吾矣" + "好" * 37, "literary_density") == ["5%"]

    def test_counts_only_han_characters(self) -> None:
        assert codes("吾矣" + "好" * 38 + "́") == ["junk_characters"]

    def test_follows_a_custom_policy(self) -> None:
        loose = CORPUS.with_(
            wenyan_min_han=6, wenyan_min_hits=1, wenyan_max_density=0.1
        )
        assert details("吾好好好好好", "literary_density", loose) == ["17%"]
        assert details("吾好好好好好好好好好", "literary_density", loose) == []
        assert details("吾好好好好", "literary_density", loose) == []


def test_precomposed_and_decomposed_input_give_the_same_findings() -> None:
    composed = "這是café的說明文字內容"
    decomposed = "這是café的說明文字內容"
    assert codes(decomposed) == codes(composed)
    assert details(composed, "junk_characters") == ["é"]
    assert details(decomposed, "junk_characters") == ["é"]


class TestDetails:
    def test_quote_each_offender_once(self) -> None:
        assert details("我們今天下午去公園★★散步", "junk_characters") == ["★"]
        strict = CORPUS.with_(allow_latin=False)
        assert details("我們今天下午去LINE跟LINE開會", "latin", strict) == ["LINE"]
        assert details("我們今天下午去門裏裏面散步", "converted_orthography") == ["裏"]
        assert details("佢佢今天下午去公園散步", "cantonese") == ["佢"]

    def test_lexicon_details_and_severities(self) -> None:
        assert codes("攜手互聯網大學與互聯網大學開課") == []
        assert rejections("我們今天下午唔該你幫忙一下") == ["regional"]
        assert details("我們今天下午去北京跟上海開會", "foreign_topic") == ["北京 上海"]

    def test_literary_density_below_the_threshold(self) -> None:
        assert codes("吾矣" + "好" * 39) == []

    def test_attribute_every_code_to_the_check_that_emits_it(self) -> None:
        checks = {
            "": ["shape"],
            "我們今天下午去公园散步": ["script", "script"],
            "這是一份很重要的信息資料": ["lexicon"],
            "他說的事兒我們都知道": ["erhua"],
            "吾矣好好好好好好": ["wenyan"],
        }
        for text, names in checks.items():
            found = [finding.check for finding in twfilter.examine(text).findings]
            assert found == names, text


def test_script_findings_quote_each_character_once() -> None:
    assert details("这这个个政策没没有用", "simplified") == ["这个没"]
    assert details("这这个个政策没没有用", "unlisted") == ["这个没"]
    assert details("饕饕餮餮紋飾很常見", "above_tier", PUBLISHABLE) == ["饕餮"]


def test_a_none_end_leaves_the_han_range_open() -> None:
    beginless = CORPUS.with_(han_range=(None, 60))
    endless = CORPUS.with_(han_range=(6, None))
    assert details("好" * 61, "too_long", beginless) == ["61"]
    assert codes("好", beginless) == []
    assert "too_short" not in codes("LINE", beginless)
    assert details("我們去公園", "too_short", endless) == ["5"]
    assert codes("好" * 5000, endless) == []
    assert twfilter.Sentences.is_shaped("好", policy=beginless)
    assert twfilter.Sentences.is_shaped("好" * 5000, policy=endless)


def test_a_grapheme_cluster_is_quoted_once_when_several_characters_offend() -> None:
    text = "é́我們今天下午去公園"
    assert details(text, "junk_characters") == ["é́"]
    assert details("ë́我們今天下午去公園", "junk_characters") == ["ë́"]
