import re

import twfilter
from tests.helpers import codes, marks, rejections
from twfilter import Checks, Evidence, Policy


class TestKeep:
    def test_admits_ordinary_taiwanese_mandarin(self) -> None:
        assert twfilter.keep("這個政策有沒有經過完整評估？")

    def test_does_not_penalise_an_ordinary_question(self) -> None:
        assert twfilter.keep("你吃飯了嗎？我們等一下再出發。")


class TestScriptInventory:
    def test_rejects_simplified_characters(self) -> None:
        assert "simplified" in rejections("这个政策有没有经过评估？")

    def test_rejects_mainland_traditional_orthography(self) -> None:
        assert "converted_orthography" in rejections("他站在門裏面等了很久的時間。")

    def test_rejects_characters_outside_all_three_moe_charts(self) -> None:
        assert "unlisted" in rejections("這個字\U00020bb7不在任何教育部字表裡面。")

    def test_tiers_the_dictionary_headword_characters_listed_as_exceptions(
        self,
    ) -> None:
        for char in "勳擡曬樑癡羣舖艶艷薦裏着":
            assert twfilter.tier(char) is not None, char

    def test_accepts_the_zero_sign_at_the_common_tier(self) -> None:
        assert twfilter.keep("復興南路二段二八〇號前面")
        assert twfilter.tier("〇") == 0
        assert twfilter.keep("民國一〇五年的資料", policy=Policy.publishable())


class TestLexicalOrigin:
    def test_rejects_hard_mainland_vocabulary(self) -> None:
        assert "mainland" in rejections("請把這個信息轉發給所有的同事。")

    def test_marks_soft_vocabulary_under_corpus_and_rejects_it_under_publishable(
        self,
    ) -> None:
        assert "mainland_soft" in marks("這個程式的運行狀況非常穩定良好。")
        assert not twfilter.keep(
            "這個程式的運行狀況非常穩定。", policy=Policy.publishable()
        )

    def test_rejects_cantonese_particles(self) -> None:
        assert "cantonese" in rejections("佢哋唔知道發生咗咩事情呢。")

    def test_leaves_taiwanese_legal_and_technical_vocabulary_alone(self) -> None:
        for text in [
            "行政程序法所定之程序應由主管機關依職權進行",
            "本案設備採購之支持文件應併同送交主管機關",
            "勞工工作水平與職業安全衛生設施標準有關",
            "物體之質量與加速度之乘積等於作用力",
        ]:
            assert twfilter.keep(text), f"{text} — {rejections(text)}"

    def test_marks_rather_than_rejects_the_pairs_taiwanese_writers_use(self) -> None:
        for term, text in {
            "錄像": "擅長以版畫與錄像作為創作形式",
            "複印": "得申請閱覽、抄寫、複印或攝影",
            "身份證": "請出示身份證或學生證後入場",
            "初中": "他初中畢業便踏入修車的行業",
        }.items():
            report = twfilter.examine(text)
            assert report.ok, f"{term}: {report.reasons}"
            assert term in [finding.detail for finding in report.marks]

    def test_suppresses_a_hard_marker_inside_an_attested_longer_string(self) -> None:
        for text in [
            "電子書已上架博客來與其他通路",
            "應於期限屆滿三個月內存入專戶",
            "即可寄出所申請的公文檔案資料",
            "都是殊勝難得的解脫機會",
            "依所標示數字段票收費",
            "沿線散步綠帶寬度拓寬至五公尺",
            "年初中央修正公布都市更新條例",
            "彰化縣民憑身份證明便能享有優惠",
            "攜手互聯網大學開設實戰課程",
        ]:
            assert "mainland" not in codes(text), text

    def test_still_rejects_the_bare_marker(self) -> None:
        assert "mainland" in rejections("我常在博客上寫文章")
        assert "mainland" in rejections("互聯網改變了生活方式")

    def test_suppresses_a_soft_marker_inside_an_attested_longer_string(self) -> None:
        for text in [
            "長年受限於洪水平原管制規定",
            "透過新北市之治水平臺稽查",
            "增加社交互動的機會",
            "記入交互計算之項目",
            "召集成立工作小組",
            "於範圍內核定之特權",
            "認定課稅事實時應以實質為準",
            "利用區塊鏈接技術確保資料真實",
            "訪視頻率每月一次",
            "某種地形的立體透視圖",
        ]:
            assert "mainland_soft" not in codes(text), text


class TestErhua:
    def test_rejects_the_listed_forms(self) -> None:
        for text in [
            "這事兒辦得挺漂亮的呢",
            "我們出去玩兒一下吧",
            "再多吃一點兒飯菜吧",
        ]:
            assert "erhua" in rejections(text), text

    def test_admits_the_suffix_as_a_root_in_names_and_in_attested_forms(self) -> None:
        for text in [
            "他的女兒今年剛剛考上了大學",
            "兒童樂園今天下午開始免費入場",
            "今年的幸運兒已經抽出來了",
            "十三行博物館獻給星兒一份禮物",
            "山陀兒颱風新北市災害應變中心",
            "我們等了一會兒終於來了",
            "後厝漁港到底在哪兒呢",
            "不出來玩兒藝節看看表演嗎",
            "喜憨兒庇護工場推出新產品",
        ]:
            assert "erhua" not in codes(text), text

    def test_reports_the_form_in_the_detail(self) -> None:
        findings = twfilter.examine("這事兒辦得挺漂亮的呢").findings
        assert (
            next(finding for finding in findings if finding.code == "erhua").detail
            == "事兒"
        )


class TestMainlandSubjectMatter:
    def test_is_marked_rather_than_rejected_in_a_corpus(self) -> None:
        report = twfilter.examine("行政院昨天回應了北京的最新聲明內容。")
        assert report.ok
        assert "foreign_topic" in [finding.code for finding in report.marks]

    def test_is_rejected_for_publishable_material(self) -> None:
        assert not twfilter.keep(
            "北京的天氣今天特別的寒冷。", policy=Policy.publishable()
        )

    def test_does_not_fire_on_roc_administrative_vocabulary_or_taipei_addresses(
        self,
    ) -> None:
        for text in [
            "請到附近的派出所辦理報案手續",
            "申請時請攜帶戶口名簿與印章正本",
            "今年公務人員高考的錄取率創下新低",
            "臺北市南京東路五段的捷運站出口",
        ]:
            assert "foreign_topic" not in codes(text), text


class TestLiteraryChinese:
    def test_rejects_a_span_dense_in_literary_particles(self) -> None:
        assert twfilter.examine("吾嘗終日而思矣不如須臾之所學也").reasons == [
            "literary_density: 13%"
        ]

    def test_admits_modern_prose_with_a_single_classical_particle(self) -> None:
        assert "literary_density" not in codes(
            "他在演講中引用了學而時習之不亦說乎這句話"
        )
        assert "literary_density" not in codes("他說這件事就到此為止矣")


class TestPositiveEvidence:
    def test_counts_the_perfective_without_rejecting(self) -> None:
        report = twfilter.examine("我昨天有看到他在士林夜市吃鹹酥雞。")
        assert report.ok
        assert report.evidence > 0

    def test_counts_the_particle_only_apart_from_a_han_neighbour(self) -> None:
        assert "蛤" not in Evidence.hits("文蛤與蛤蜊都是在地漁產", dominance=1.0)
        assert "蛤" in Evidence.hits("蛤？你剛剛說什麼", dominance=1.0)

    def test_reports_the_rate_per_100_han_characters_and_the_institutions_named(
        self,
    ) -> None:
        assert Evidence.per_100("我搭捷運去行政院") == 25.0
        assert Evidence.per_100("LINE Pay") == 0.0
        assert Evidence.markers("我昨天有去臺北的行政院") == ["臺北", "行政院"]
        assert Evidence.hits("我昨天有去臺北的行政院") == ["行政院"]


class TestPolicies:
    def test_restricts_publishable_material_to_the_common_chart(self) -> None:
        assert twfilter.keep("他每天都會去公園散步運動。", policy=Policy.publishable())
        assert not twfilter.keep(
            "饕餮紋飾在青銅器上十分常見。", policy=Policy.publishable()
        )


class TestReporting:
    def test_returns_every_finding_and_serializes_them(self) -> None:
        report = twfilter.examine("这个信息很重要")
        assert {"simplified", "mainland"} <= {
            finding.code for finding in report.rejects
        }
        assert report.to_dict()["ok"] is False
        assert report.reasons == [
            "simplified: 这个",
            "unlisted: 这个",
            "mainland: 信息",
        ]
        assert report.codes == ["simplified", "unlisted", "mainland"]


class TestSentences:
    def test_splits_normalized_text_into_sentences(self) -> None:
        assert twfilter.sentences(twfilter.normalize("他說“好。”我走了...")) == [
            "他說「好。」",
            "我走了……",
        ]


class TestTier:
    def test_returns_the_highest_moe_chart_index_of_the_span(self) -> None:
        assert [
            twfilter.tier("散步"),
            twfilter.tier("饕餮"),
            twfilter.tier("这个"),
        ] == [0, 1, None]
        assert Checks.Script.tier("饕") == 1


class TestProvenance:
    def test_fingerprints_the_tables_in_use(self) -> None:
        provenance = twfilter.provenance()
        assert provenance["version"] == twfilter.VERSION
        assert provenance["tables"] == 18
        assert re.fullmatch("[0-9a-f]{16}", provenance["digest"])

    def test_matches_the_gem_digest_for_the_bundled_tables(self) -> None:
        assert twfilter.provenance()["digest"] == "945e46e2c4042173"


def test_wenyan_density_per_han_character_and_zero_without_han() -> None:
    assert Checks.Wenyan.density(twfilter.Subject("吾矣好好")) == 0.5
    assert Checks.Wenyan.density(twfilter.Subject("LINE")) == 0.0


def test_a_topic_counts_only_outside_an_address() -> None:
    assert not Checks.Lexicon.is_topic("臺北的天氣很好", "北京")
    assert not Checks.Lexicon.is_topic("北京路的店", "北京")
    assert Checks.Lexicon.is_topic("北京路跟北京", "北京")


def test_tier_takes_the_highest_tier_and_ignores_characters_that_are_not_han() -> None:
    texts = ["饕餮散步", "散步饕餮散步", "散步abc", "abc"]
    assert [twfilter.tier(text) for text in texts] == [1, 1, 0, 0]
    assert twfilter.tier(None) == 0
    assert Checks.Script.tier("\U00020bb7") is None


def test_evidence_hits_plain_terms_and_unknown_forms_have_no_taiwan_form() -> None:
    assert Evidence.hits("我們搭捷運去行政院開會") == ["捷運", "行政院"]
    assert Checks.Lexicon.taiwan_form("不存在") is None


def test_provenance_pins_the_bundled_tables() -> None:
    provenance = twfilter.provenance()
    assert provenance["digest"] == "945e46e2c4042173"
    assert provenance["dir"] == str(twfilter.Tables.BUNDLED)
    assert provenance["overlay"] is None


def test_normalize_and_sentences_pass_their_options_through() -> None:
    assert twfilter.normalize("真的嗎？？？", collapse_repeats=False) == "真的嗎？？？"
    assert twfilter.sentences("他來了；我走了。", clause=False) == ["他來了；我走了。"]


def _detail(text: str, code: str) -> str | None:
    found = [f.detail for f in twfilter.examine(text).findings if f.code == code]
    return found[0] if found else None


def test_quotes_the_longest_listed_form_that_starts_at_a_position() -> None:
    assert _detail("辦公室需要一臺新的打印機。", "mainland") == "打印機"


def test_quotes_the_callers_spelling_of_an_erhua_form() -> None:
    text = "他玩兒\U000e0100得很開心cafe\u0301"
    assert _detail(text, "erhua") == "玩兒\U000e0100"


def test_counts_only_the_addresses_that_the_topic_itself_opens() -> None:
    assert "foreign_topic" in marks("北京的朋友搬到中山路了。")


def test_reports_the_literary_density_as_a_whole_percentage() -> None:
    findings = Checks.Wenyan.call(twfilter.Subject("吾矣哉汝吾矣哉汝"))
    assert [finding.detail for finding in findings] == ["100%"]


def test_every_check_returns_a_list_of_findings() -> None:
    for findings in (
        Checks.Shape.call(twfilter.Subject("")),
        Checks.Erhua.call(twfilter.Subject("這事兒辦得挺漂亮的呢")),
        Checks.Wenyan.call(twfilter.Subject("吾矣哉汝吾矣哉汝")),
    ):
        assert isinstance(findings, list)
        assert [type(finding) for finding in findings] == [twfilter.Finding]
