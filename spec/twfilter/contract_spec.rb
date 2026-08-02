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

    it "accepts invalid byte sequences after scrubbing" do
      expect { TWFilter.examine("你好\xC3".dup.force_encoding(Encoding::UTF_8).scrub) }.not_to(raise_error)
    end
  end

  describe "output" do
    it "is deterministic" do
      text = "這個政策有沒有經過完整評估？"

      expect(TWFilter.examine(text).to_h).to(eq(TWFilter.examine(text).to_h))
    end

    it "carries a severity on every finding" do
      TWFilter.examine("这个信息很重要北京").findings.each do |finding|
        expect(%i[reject mark]).to(include(finding.severity))
      end
    end

    it "is ok if and only if no finding rejects" do
      %w[
        這個政策有沒有經過完整評估
        这个政策
        請把這個信息轉發給同事
        這個程式的運行狀況穩定良好
      ]
        .each do |text|
          report = TWFilter.examine(text)

          expect(report.ok?).to(eq(report.findings.none?(&:reject?)), text)
        end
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

    it "expose every threshold the checks consult" do
      expect(TWFilter::Policy.corpus.to_h.keys).to(
        include(
          :han_range,
          :min_han_ratio,
          :max_tier,
          :orthography_rejects,
          :foreign_topics_reject,
          :punctuation,
          :soft_lexicon_rejects,
          :evidence_per_100
        )
      )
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
    it "matches a character-by-character scan, including supplementary planes" do
      %W[台北101大樓 Taipei\u{0020}101 \u{20BB7}字 １２３ ㄅㄆㄇ].each do |text|
        expect(TWFilter::Han.count(text)).to(eq(text.each_char.count { |c| c.match?(/\p{Han}/) }), text)
      end
    end
  end
end
