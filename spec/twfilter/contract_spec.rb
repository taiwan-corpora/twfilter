# frozen_string_literal: true

RSpec.describe "the input and output contract" do
  describe "accepted input" do
    it "coerces anything that responds to to_s" do
      [nil, "", "   ", 42, :symbol].each do |value|
        expect { TWFilter.examine(value) }.not_to(raise_error)
      end
    end

    it "reports empty input rather than raising" do
      expect(rejections(nil)).to(eq([:empty]))
      expect(rejections("   ")).to(eq([:empty]))
    end

    it "reports the absence of Han rather than raising" do
      expect(rejections("LINE Pay 2024")).to(include(:no_han))
    end

    it "accepts text of arbitrary length" do
      expect { TWFilter.examine("這是一個測試句子。" * 20_000) }.not_to(raise_error)
    end

    it "raises Encoding::CompatibilityError for another encoding or unscrubbed bytes" do
      expect { TWFilter.examine("這個政策很重要".encode(Encoding::Big5)) }.to(
        raise_error(Encoding::CompatibilityError)
      )
      expect { TWFilter.examine("這個政策\xC3很重要".dup.force_encoding(Encoding::UTF_8)) }.to(
        raise_error(Encoding::CompatibilityError)
      )
    end
  end

  describe "output" do
    it "serializes every finding in check order" do
      expect(TWFilter.examine("这个信息很重要").to_h).to(
        eq(
          text: "这个信息很重要",
          ok: false,
          tier: nil,
          han: 7,
          evidence: 0,
          findings: [
            {check: "script", code: "simplified", severity: "reject", detail: "这个"},
            {check: "script", code: "unlisted", severity: "reject", detail: "这个"},
            {check: "lexicon", code: "mainland", severity: "reject", detail: "信息"}
          ]
        )
      )
    end

    it "partitions findings into rejects and marks" do
      report = TWFilter.examine("行政院回應了北京的聲明並轉發信息")

      expect(report.rejects + report.marks).to(match_array(report.findings))
    end

    it "serializes to plain data" do
      payload = TWFilter.examine("这个信息很重要").to_h

      expect(payload.keys).to(match_array(%i[text ok tier han evidence findings]))
      expect { JSON.generate(payload) }.not_to(raise_error)
      expect(payload[:findings]).to(all(include(:check, :code, :severity)))
    end

    it "reports the highest character tier reached, or nil when a character is unlisted" do
      expect(TWFilter.examine("我喜歡吃飯").tier).to(eq(0))
      expect(TWFilter.examine("饕餮").tier).to(be > 0)
      expect(TWFilter.examine("这个").tier).to(be_nil)
    end
  end

  describe "policies" do
    it "are value objects that derive without mutating" do
      base = TWFilter::Policy.corpus
      derived = base.with(max_tier: :common)

      expect(base.max_tier).to(eq(:rare))
      expect(derived.max_tier).to(eq(:common))
      expect(derived.han_range).to(eq(base.han_range))
    end

    it "reject Latin words when allow_latin is off" do
      policy = TWFilter::Policy.corpus.with(allow_latin: false)
      report = TWFilter.examine("我們今天要去LINE公司開會討論合作", policy: policy)

      expect(report.reasons).to(eq(["latin: LINE"]))
      expect(TWFilter).to(be_keep("我們今天要去LINE公司開會討論合作"))
    end

    it "mark rather than reject converted orthography when orthography_rejects is off" do
      policy = TWFilter::Policy.corpus.with(orthography_rejects: false)
      report = TWFilter.examine("他站在門裏面等了很久的時間。", policy: policy)

      expect(report).to(be_ok)
      expect(report.marks.map(&:code)).to(eq([:converted_orthography]))
    end

    it "impose no shape constraint under permissive" do
      expect(rejections("好")).to(eq([:too_short]))
      expect(rejections("好", policy: TWFilter::Policy.permissive)).to(be_empty)
    end
  end

  describe "normalization" do
    it "is idempotent" do
      %w[他說“好”... 等等…… 三〜五天 你好,世界. ＰＤＦ檔案].each do |text|
        once = TWFilter.normalize(text)

        expect(TWFilter.normalize(once)).to(eq(once), text)
      end
    end

    it "never introduces a character outside the wide inventory" do
      text = "他說“好”…請看ＰＤＦ・第3.14節，2024年—結束"

      expect(TWFilter::Punctuation.offenders(TWFilter.normalize(text))).to(be_empty)
    end

    it "preserves every Han character" do
      text = "他說“好”……請看ＰＤＦ檔案，第３章。"

      expect(TWFilter::Han.count(TWFilter.normalize(text))).to(eq(TWFilter::Han.count(text)))
    end
  end

  describe "Han counting" do
    it "counts Han characters in every plane and nothing else" do
      expect(
        %W[台北101大樓 Taipei\u{0020}101 \u{20BB7}字 １２３ ㄅㄆㄇ 〇].map { |text|
          TWFilter::Han.count(text)
        }
      )
        .to(
          eq([4, 0, 2, 0, 0, 1])
        )
    end

    it "returns maximal Han runs and the Han share of the code points" do
      expect(TWFilter::Han.runs("臺北101大樓\u{20BB7}字")).to(eq(["臺北", "大樓\u{20BB7}字"]))
      expect(TWFilter::Han.runs("LINE")).to(eq([]))
      expect(TWFilter::Han.ratio("臺北ab")).to(eq(0.5))
      expect(TWFilter::Han.ratio("")).to(eq(0.0))
    end

    it "separates the planes a Taiwanese font renders from the rest of Han" do
      expect(%W[中 \u{3400} \u{20BB7} \u{F934}].map { |char| TWFilter::Han.basic?(char) }).to(
        eq([true, true, false, false])
      )
    end
  end
end
