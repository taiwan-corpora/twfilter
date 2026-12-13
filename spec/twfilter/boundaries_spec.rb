# frozen_string_literal: true

RSpec.describe "rejection boundaries" do
  let(:corpus) { TWFilter::Policy.corpus }
  let(:publishable) { TWFilter::Policy.publishable }
  let(:permissive) { TWFilter::Policy.permissive }
  let(:policies) { [corpus, publishable, permissive] }
  let(:thirteen) { "我們今天下午去公園散步了嗎" }
  let(:fourteen) { "我們今天下午去公園散步了好嗎" }

  def details(text, code, **options)
    TWFilter.examine(text, **options).findings.filter_map { |finding| finding.detail if finding.code == code }
  end

  describe "empty" do
    it "is the only finding for empty and ASCII whitespace input under every policy" do
      ["", nil, " ", " \t\n", "\0"].each do |text|
        policies.each { |policy| expect(codes(text, policy: policy)).to(eq([:empty]), text.inspect) }
      end
    end

    it "does not cover the ideographic space or punctuation, which have no Han instead" do
      ["\u{3000}", "。", "。，！？"].each do |text|
        expect(rejections(text)).to(eq(%i[no_han too_short low_han_ratio]), text.inspect)
        expect(rejections(text, policy: permissive)).to(eq(%i[no_han too_short]), text.inspect)
      end
    end
  end

  describe "no_han" do
    it "fires on zero Han characters and not on one" do
      expect(rejections("LINE Pay 2024")).to(include(:no_han))
      expect(codes("LINE Pay 好")).not_to(include(:no_han))
      expect(codes("LINE Pay 好", policy: permissive)).to(be_empty)
    end
  end

  describe "too_short and too_long" do
    it "bounds the corpus policy at 6 and 60 Han characters" do
      expect(details("我們去公園", :too_short)).to(eq(["5"]))
      expect(codes("我們去公園走")).to(be_empty)
      expect(codes("好" * 60)).to(be_empty)
      expect(details("好" * 61, :too_long)).to(eq(["61"]))
    end

    it "bounds the publishable policy at 6 and 40 Han characters" do
      expect(details("我們去公園", :too_short, policy: publishable)).to(eq(["5"]))
      expect(codes("我們去公園走", policy: publishable)).to(be_empty)
      expect(codes("好" * 40, policy: publishable)).to(be_empty)
      expect(details("好" * 41, :too_long, policy: publishable)).to(eq(["41"]))
    end

    it "admits one Han character and no upper bound under permissive" do
      expect(codes("好", policy: permissive)).to(be_empty)
      expect(codes("好" * 5000, policy: permissive)).to(be_empty)
      expect(details("LINE", :too_short, policy: permissive)).to(eq(["0"]))
    end

    it "leaves a beginless or endless range open at that end" do
      beginless = corpus.with(han_range: (..60))
      endless = corpus.with(han_range: (6..))

      expect(details("好" * 61, :too_long, policy: beginless)).to(eq(["61"]))
      expect(codes("好", policy: beginless)).to(be_empty)
      expect(codes("LINE", policy: beginless)).not_to(include(:too_short))
      expect(details("我們去公園", :too_short, policy: endless)).to(eq(["5"]))
      expect(codes("好" * 5000, policy: endless)).to(be_empty)
      expect(TWFilter::Sentences).to(be_shaped("好", policy: beginless))
      expect(TWFilter::Sentences).to(be_shaped("好" * 5000, policy: endless))
      expect(details("好" * 60, :too_long, policy: corpus.with(han_range: (6...60)))).to(eq(["60"]))
    end

    it "counts Han characters, not code points" do
      expect(details("我們去公園abcdefghij", :too_short, policy: permissive.with(han_range: (6..60)))).to(
        eq(["5"])
      )
    end
  end

  describe "low_han_ratio" do
    it "admits a ratio equal to the corpus threshold of 0.65 and rejects one below it" do
      expect(codes("#{thirteen}abcdefg")).to(be_empty)
      expect(details("#{thirteen}abcdefgh", :low_han_ratio)).to(eq(["0.62"]))
    end

    it "admits a ratio equal to the publishable threshold of 0.70 and rejects one below it" do
      expect(codes("#{fourteen}abcdef", policy: publishable)).to(be_empty)
      expect(details("#{fourteen}abcdefg", :low_han_ratio, policy: publishable)).to(eq(["0.67"]))
    end

    it "counts punctuation and spaces in the denominator" do
      expect(details("#{thirteen}，。、；：？！", :low_han_ratio)).to(be_empty)
      expect(details("#{thirteen}，。、；：？！ ", :low_han_ratio)).to(eq(["0.62"]))
    end

    it "measures the NFC form, so a decomposed letter counts once" do
      expect(details("#{thirteen}abcdef\u{00E9}", :low_han_ratio)).to(be_empty)
      expect(details("#{thirteen}abcdefe\u{0301}", :low_han_ratio)).to(be_empty)
    end
  end

  describe "junk_characters" do
    it "rejects a mark outside the wide inventory under every policy" do
      policies.each do |policy|
        expect(details("我們今天下午去公園散步★", :junk_characters, policy: policy)).to(eq(["★"]))
      end
    end

    it "admits the wave dash under wide and rejects it under strict" do
      expect(codes("我們今天下午去公園散步～")).to(be_empty)
      expect(details("我們今天下午去公園散步～", :junk_characters, policy: publishable)).to(eq(["～"]))
    end

    it "admits halfwidth and fullwidth sentence punctuation under strict" do
      expect(codes("我們今天下午去公園散步，好嗎？", policy: publishable)).to(be_empty)
      expect(codes("我們今天下午去公園散步,好嗎?", policy: publishable)).to(be_empty)
    end

    it "rejects fullwidth digits and letters until the caller normalizes them" do
      expect(details("我們今天下午搭１２３路公車", :junk_characters)).to(eq(["１２３"]))
      expect(details("我們今天下午搭ＬＩＮＥ公車", :junk_characters)).to(eq(["ＬＩＮＥ"]))
      expect(codes(TWFilter.normalize("我們今天下午搭１２３路公車"))).to(be_empty)
      expect(codes("我們今天下午搭123路公車")).to(be_empty)
    end

    it "rejects kana, Hangul, Cyrillic and emoji" do
      expect(details("我們今天下午去ソウル開會", :junk_characters)).to(eq(["ソウル"]))
      expect(details("我們今天下午去서울開會", :junk_characters)).to(eq(["서울"]))
      expect(details("我們今天下午去公園😀", :junk_characters)).to(eq(["😀"]))
      expect(details("我們今天下午去Москва開會", :junk_characters)).to(eq(["Моск"]))
    end

    it "admits Bopomofo with its tone marks" do
      expect(codes("我們今天下午去公園ㄅㄆㄇˊ")).to(be_empty)
    end

    it "rejects a combining mark that NFC cannot compose onto a Han character" do
      expect(details("這個政策很重要嗎\u{0301}", :junk_characters)).to(eq(["\u{0301}"]))
    end

    it "quotes a repeated offender once" do
      expect(details("我們今天下午去公園★★散步", :junk_characters)).to(eq(["★"]))
    end

    it "quotes a grapheme cluster once when several of its characters offend" do
      expect(details("e\u{0301}\u{0301}我們今天下午去公園", :junk_characters)).to(eq(["e\u{0301}\u{0301}"]))
      expect(details("e\u{0344}我們今天下午去公園", :junk_characters)).to(eq(["e\u{0344}"]))
    end

    it "quotes at most four offenders" do
      expect(details("我們今天下午去公園散步①②③④⑤", :junk_characters)).to(eq(["①②③④"]))
    end
  end

  describe "latin" do
    let(:strict) { corpus.with(allow_latin: false) }

    it "rejects ASCII letters only when allow_latin is off" do
      expect(details("我們今天下午去LINE公司開會", :latin, policy: strict)).to(eq(["LINE"]))
      expect(codes("我們今天下午去LINE公司開會")).to(be_empty)
      expect(codes("我們今天下午去公司開會", policy: strict)).to(be_empty)
    end

    it "leaves fullwidth letters to junk_characters" do
      expect(codes("我們今天下午去ＬＩＮＥ公司開會", policy: strict)).to(eq([:junk_characters]))
    end

    it "quotes a repeated word once" do
      expect(details("我們今天下午去LINE跟LINE開會", :latin, policy: strict)).to(eq(["LINE"]))
    end

    it "quotes at most four words, space-separated" do
      expect(details("我們用A跟B還有C跟D以及E討論", :latin, policy: strict)).to(eq(["A B C D"]))
    end
  end

  describe "simplified" do
    it "fires on one simplified character and not on its traditional form" do
      expect(rejections("我們今天下午去公园散步")).to(eq(%i[simplified unlisted]))
      expect(codes("我們今天下午去公園散步")).to(be_empty)
    end

    it "quotes each character once in every script finding" do
      expect(details("这这个个政策没没有用", :simplified)).to(eq(["这个没"]))
      expect(details("这这个个政策没没有用", :unlisted)).to(eq(["这个没"]))
      expect(details("饕饕餮餮紋飾很常見", :above_tier, policy: publishable)).to(eq(["饕餮"]))
    end

    it "quotes at most four distinct characters" do
      expect(details("这个政策没有经过评估吗", :simplified)).to(eq(["这个没经"]))
    end
  end

  describe "converted_orthography" do
    it "rejects by default and marks when orthography_rejects is off" do
      expect(rejections("我們今天下午去門裏面散步")).to(eq([:converted_orthography]))
      expect(marks("我們今天下午去門裏面散步", policy: corpus.with(orthography_rejects: false))).to(
        eq([:converted_orthography])
      )
      expect(codes("我們今天下午去門裡面散步")).to(be_empty)
      expect(details("我們今天下午去門裏裏面散步", :converted_orthography)).to(eq(["裏"]))
    end
  end

  describe "unlisted" do
    it "fires on an Extension B character in no chart and not on one in the 罕用 chart" do
      expect(details("我們今天下午去\u{20BB7}家散步", :unlisted)).to(eq(["\u{20BB7}"]))
      expect(codes("我們今天下午去\u{201A9}家散步")).to(be_empty)
      expect(TWFilter.tier("\u{201A9}")).to(eq(2))
    end

    it "is not also reported as above_tier" do
      expect(codes("我們今天下午去\u{20BB7}家散步", policy: publishable)).to(eq([:unlisted]))
    end
  end

  describe "above_tier" do
    it "never fires under corpus, which admits every chart" do
      expect(codes("我們今天下午去饕餮家散步")).to(be_empty)
      expect(codes("我們今天下午去\u{201A9}家散步")).to(be_empty)
    end

    it "rejects every chart beyond 常用 under publishable" do
      expect(details("我們今天下午去饕餮家散步", :above_tier, policy: publishable)).to(eq(["饕餮"]))
      expect(details("我們今天下午去\u{201A9}家散步", :above_tier, policy: publishable)).to(eq(["\u{201A9}"]))
    end

    it "admits 次常用 and rejects 罕用 when max_tier is secondary" do
      secondary = corpus.with(max_tier: :secondary)

      expect(codes("我們今天下午去饕餮家散步", policy: secondary)).to(be_empty)
      expect(codes("我們今天下午去\u{201A9}家散步", policy: secondary)).to(eq([:above_tier]))
    end
  end

  describe "the 18 罕用 characters charted only at compatibility code points" do
    let(:unified) { "徚尢㭉𧃒㡼𧙧𠭣梎𤲒㿼䪲𩒖㬈𩅅䵖𦇚𪄅䳸".chars }
    let(:compatibility) {
      TWFilter::Tables
        .rows("moe_rare.txt")
        .select { |char| (0x2F800..0x2FA1F).cover?(char.ord) && unified.include?(char.unicode_normalize(:nfc)) }
    }

    it "are charted at both code points" do
      expect(compatibility.length).to(eq(18))
      expect(compatibility.map { |char| char.unicode_normalize(:nfc) }).to(match_array(unified))
    end

    it "are accepted under corpus and rejected as above_tier under publishable, in either spelling" do
      (unified + compatibility).each do |char|
        text = "這個字#{char}在罕用字表裡"

        expect(TWFilter.tier(char)).to(eq(2), char)
        expect(codes(text)).to(be_empty, char)
        expect(TWFilter.examine(text, policy: publishable).reasons).to(eq(["above_tier: #{char}"]), char)
      end
    end

    it "leave the other compatibility forms at the tier their unified form already had" do
      expect(TWFilter.tier("\u{2F85C}")).to(eq(1))
      expect(TWFilter.tier("\u{2F920}")).to(eq(0))
    end
  end

  describe "mainland" do
    it "fires on a contiguous marker and not on one broken by punctuation" do
      expect(details("這是一份很重要的信息資料", :mainland)).to(eq(["信息"]))
      expect(codes("這是一份很重要的信，息資料")).to(be_empty)
    end

    it "is suppressed inside a mask and fires again on a bare occurrence beside it" do
      expect(codes("攜手互聯網大學開設實戰課程")).to(be_empty)
      expect(details("攜手互聯網大學開設實戰課程也談互聯網", :mainland)).to(eq(["互聯網"]))
      expect(codes("攜手互聯網大學與互聯網大學開課")).to(be_empty)
    end

    it "quotes at most four markers, space-separated" do
      expect(details("信息文檔軟件芯片公交車都是這樣寫的", :mainland)).to(
        eq(["信息 文檔 軟件 芯片"])
      )
    end
  end

  describe "mainland_soft" do
    it "marks under corpus and permissive and rejects under publishable" do
      text = "這個視頻的畫質很不錯喔"

      expect(marks(text)).to(eq([:mainland_soft]))
      expect(marks(text, policy: permissive)).to(eq([:mainland_soft]))
      expect(rejections(text, policy: publishable)).to(eq([:mainland_soft]))
      expect(details("這個視頻跟運行的質量都不錯", :mainland_soft)).to(eq(["視頻 運行 質量"]))
    end
  end

  describe "cantonese" do
    it "fires on one written-Cantonese character" do
      expect(rejections("佢今天下午去公園散步")).to(eq([:cantonese]))
      expect(details("佢佢今天下午去公園散步", :cantonese)).to(eq(["佢"]))
      expect(codes("他今天下午去公園散步")).to(be_empty)
    end
  end

  describe "regional" do
    it "fires on a Hong Kong form built from 常用 characters and not on the Taiwan counterpart" do
      expect(details("我們今天下午唔該你幫忙一下", :regional)).to(eq(["唔該"]))
      expect(rejections("我們今天下午唔該你幫忙一下")).to(eq([:regional]))
      expect(codes("我們今天下午謝謝你幫忙一下")).to(be_empty)
      expect(details("這家店的雪櫃裡有三文治", :regional)).to(eq(["雪櫃 三文治"]))
    end
  end

  describe "foreign_topic" do
    it "marks under corpus and rejects under publishable" do
      expect(marks("我們今天下午去北京開會")).to(eq([:foreign_topic]))
      expect(rejections("我們今天下午去北京開會", policy: publishable)).to(eq([:foreign_topic]))
      expect(details("我們今天下午去北京跟上海開會", :foreign_topic)).to(eq(["北京 上海"]))
    end

    it "is suppressed by every address suffix" do
      %w[北京路 北京西路 北京二段路 北京西二段路 北京街 北京夜市].each do |place|
        expect(codes("我們今天下午去#{place}開會")).to(be_empty, place)
      end
    end

    it "fires only when bare occurrences outnumber addresses" do
      expect(codes("我們今天下午去北京路跟北京街開會")).to(be_empty)
      expect(marks("我們今天下午去北京西路跟北京開會")).to(eq([:foreign_topic]))
    end
  end

  describe "erhua" do
    it "rejects each listed form" do
      %w[事兒 玩兒 點兒].each do |form|
        expect(details("他說的#{form}我們都知道", :erhua)).to(eq([form]), form)
      end
    end

    it "does not reject 這兒, which the list leaves out" do
      expect(codes("我們這兒的天氣很好喔")).to(be_empty)
    end

    it "skips a form whose 兒 opens a root and still finds a later offender" do
      expect(codes("我們不出來玩兒藝節看看嗎")).to(be_empty)
      expect(details("我們不出來玩兒藝節，玩兒一下再回去", :erhua)).to(eq(["玩兒"]))
    end
  end

  describe "literary_density" do
    it "needs at least 8 Han characters" do
      expect(codes("吾矣好好好好好")).to(be_empty)
      expect(details("吾矣好好好好好好", :literary_density)).to(eq(["25%"]))
    end

    it "needs at least 2 particle hits" do
      expect(codes("吾好好好好好好好好")).to(be_empty)
    end

    it "needs a density above 0.05, not equal to it" do
      expect(codes("吾矣#{"好" * 38}")).to(be_empty)
      expect(details("吾矣#{"好" * 37}", :literary_density)).to(eq(["5%"]))
      expect(codes("吾矣#{"好" * 39}")).to(be_empty)
    end

    it "counts only Han characters in the density" do
      expect(codes("吾矣#{"好" * 38}\u{0301}")).to(eq([:junk_characters]))
    end

    it "follows a custom policy" do
      loose = corpus.with(wenyan_min_han: 6, wenyan_min_hits: 1, wenyan_max_density: 0.1)

      expect(details("吾好好好好好", :literary_density, policy: loose)).to(eq(["17%"]))
      expect(details("吾好好好好好好好好好", :literary_density, policy: loose)).to(be_empty)
      expect(details("吾好好好好", :literary_density, policy: loose)).to(be_empty)
    end
  end

  describe "check names" do
    it "attributes every code to the check that emits it" do
      checks = {
        "" => [:shape],
        "我們今天下午去公园散步" => %i[script script],
        "這是一份很重要的信息資料" => [:lexicon],
        "他說的事兒我們都知道" => [:erhua],
        "吾矣好好好好好好" => [:wenyan]
      }

      checks.each { |text, names| expect(TWFilter.examine(text).findings.map(&:check)).to(eq(names), text) }
    end
  end

  describe "Unicode forms" do
    it "gives the same findings for precomposed and decomposed input and quotes each spelling" do
      composed = "這是caf\u{00E9}的說明文字內容"
      decomposed = "這是cafe\u{0301}的說明文字內容"

      expect(codes(decomposed)).to(eq(codes(composed)))
      expect(details(composed, :junk_characters)).to(eq(["\u{00E9}"]))
      expect(details(decomposed, :junk_characters)).to(eq(["e\u{0301}"]))
    end
  end
end
