# frozen_string_literal: true

RSpec.describe TWFilter do
  describe ".keep?" do
    it "admits ordinary Taiwanese Mandarin" do
      expect(described_class).to(be_keep("這個政策有沒有經過完整評估？"))
    end

    it "does not penalise an ordinary 了嗎 question" do
      expect(described_class).to(be_keep("你吃飯了嗎？我們等一下再出發。"))
    end
  end

  describe "script inventory" do
    it "rejects simplified characters" do
      expect(rejections("这个政策有没有经过评估？")).to(include(:simplified))
    end

    it "rejects mainland traditional orthography" do
      expect(rejections("他站在門裏面等了很久的時間。")).to(include(:converted_orthography))
    end

    it "rejects characters outside all three MOE charts" do
      expect(rejections("這個字\u{20BB7}不在任何教育部字表裡面。")).to(include(:unlisted))
    end

    it "tiers the dictionary headword characters listed as exceptions" do
      %w[勳 擡 曬 樑 癡 羣 舖 艶 艷 薦 裏 着].each do |char|
        expect(described_class.tier(char)).not_to(be_nil, char)
      end
    end
  end

  describe "lexical origin" do
    it "rejects hard mainland vocabulary" do
      expect(rejections("請把這個信息轉發給所有的同事。")).to(include(:mainland))
    end

    it "marks soft mainland vocabulary under the corpus policy and rejects it under publishable" do
      expect(marks("這個程式的運行狀況非常穩定良好。")).to(include(:mainland_soft))
      expect(described_class).not_to(
        be_keep("這個程式的運行狀況非常穩定。", policy: TWFilter::Policy.publishable)
      )
    end

    it "rejects Cantonese particles" do
      expect(rejections("佢哋唔知道發生咗咩事情呢。")).to(include(:cantonese))
    end

    it "rejects erhua but admits 兒 as a root morpheme" do
      expect(rejections("這事兒辦得挺漂亮的呢。")).to(include(:erhua))
      expect(described_class).to(be_keep("他的女兒今年剛剛考上了大學。"))
      expect(described_class).to(be_keep("兒童樂園今天下午開始免費入場。"))
    end

    it "leaves Taiwanese legal and technical vocabulary alone" do
      %w[
        行政程序法所定之程序應由主管機關依職權進行
        本案設備採購之支持文件應併同送交主管機關
        勞工工作水平與職業安全衛生設施標準有關
        物體之質量與加速度之乘積等於作用力
      ]
        .each { |text| expect(described_class).to(be_keep(text), "#{text} — #{rejections(text)}") }
    end
  end

  describe "mainland subject matter" do
    it "is marked rather than rejected in a corpus" do
      report = described_class.examine("行政院昨天回應了北京的最新聲明內容。")

      expect(report).to(be_ok)
      expect(report.marks.map(&:code)).to(include(:foreign_topic))
    end

    it "is rejected for publishable material" do
      expect(described_class).not_to(
        be_keep("北京的天氣今天特別的寒冷。", policy: TWFilter::Policy.publishable)
      )
    end

    it "does not fire on ROC administrative vocabulary or Taipei addresses" do
      %w[
        請到附近的派出所辦理報案手續
        申請時請攜帶戶口名簿與印章正本
        今年公務人員高考的錄取率創下新低
        臺北市南京東路五段的捷運站出口
      ]
        .each { |text| expect(codes(text)).not_to(include(:foreign_topic), text) }
    end
  end

  describe "positive evidence" do
    it "counts the 有 + V perfective without rejecting" do
      report = described_class.examine("我昨天有去士林夜市吃鹹酥雞。")

      expect(report).to(be_ok)
      expect(report.evidence).to(be > 0)
    end
  end

  describe "policies" do
    it "restricts publishable material to the 常用 chart" do
      expect(described_class).to(
        be_keep("他每天都會去公園散步運動。", policy: TWFilter::Policy.publishable)
      )
      expect(described_class).not_to(
        be_keep("饕餮紋飾在青銅器上十分常見。", policy: TWFilter::Policy.publishable)
      )
    end
  end

  describe "reporting" do
    it "returns every finding and serializes them" do
      report = described_class.examine("这个信息很重要")

      expect(report.rejects.map(&:code)).to(include(:simplified, :mainland))
      expect(report.to_h[:ok]).to(be(false))
      expect(report.reasons).not_to(be_empty)
    end
  end

  describe ".provenance" do
    it "fingerprints the tables in use" do
      expect(described_class.provenance).to(include(version: TWFilter::VERSION, tables: 20))
      expect(described_class.provenance[:digest]).to(match(/\A[0-9a-f]{16}\z/))
    end
  end
end
