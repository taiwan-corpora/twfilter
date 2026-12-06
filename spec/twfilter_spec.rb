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

    it "accepts 〇 at the 常用 tier" do
      expect(described_class).to(be_keep("復興南路二段二八〇號前面"))
      expect(described_class.tier("〇")).to(eq(0))
      expect(described_class).to(be_keep("民國一〇五年的資料", policy: TWFilter::Policy.publishable))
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

    it "leaves Taiwanese legal and technical vocabulary alone" do
      %w[
        行政程序法所定之程序應由主管機關依職權進行
        本案設備採購之支持文件應併同送交主管機關
        勞工工作水平與職業安全衛生設施標準有關
        物體之質量與加速度之乘積等於作用力
      ]
        .each { |text| expect(described_class).to(be_keep(text), "#{text} — #{rejections(text)}") }
    end

    it "marks rather than rejects the pairs Taiwanese writers use" do
      {
        "錄像" => "擅長以版畫與錄像作為創作形式",
        "複印" => "得申請閱覽、抄寫、複印或攝影",
        "身份證" => "請出示身份證或學生證後入場",
        "初中" => "他初中畢業便踏入修車的行業"
      }.each do |term, text|
        report = described_class.examine(text)

        expect(report).to(be_ok, "#{term}: #{report.reasons}")
        expect(report.marks.map(&:detail)).to(include(term))
      end
    end

    it "suppresses a hard marker inside an attested longer string" do
      %w[
        電子書已上架博客來與其他通路
        應於期限屆滿三個月內存入專戶
        即可寄出所申請的公文檔案資料
        都是殊勝難得的解脫機會
        依所標示數字段票收費
        沿線散步綠帶寬度拓寬至五公尺
        年初中央修正公布都市更新條例
        彰化縣民憑身份證明便能享有優惠
        攜手互聯網大學開設實戰課程
      ]
        .each { |text| expect(codes(text)).not_to(include(:mainland), text) }
    end

    it "still rejects the bare marker" do
      expect(rejections("我常在博客上寫文章")).to(include(:mainland))
      expect(rejections("互聯網改變了生活方式")).to(include(:mainland))
    end

    it "suppresses a soft marker inside an attested longer string" do
      %w[
        長年受限於洪水平原管制規定
        透過新北市之治水平臺稽查
        增加社交互動的機會
        記入交互計算之項目
        召集成立工作小組
        於範圍內核定之特權
        認定課稅事實時應以實質為準
        利用區塊鏈接技術確保資料真實
        訪視頻率每月一次
        某種地形的立體透視圖
      ]
        .each { |text| expect(codes(text)).not_to(include(:mainland_soft), text) }
    end
  end

  describe "erhua" do
    it "rejects the listed forms" do
      %w[這事兒辦得挺漂亮的呢 我們出去玩兒一下吧 再多吃一點兒飯菜吧].each do |text|
        expect(rejections(text)).to(include(:erhua), text)
      end
    end

    it "admits 兒 as a root morpheme, in names and in forms attested in Taiwanese writing" do
      %w[
        他的女兒今年剛剛考上了大學
        兒童樂園今天下午開始免費入場
        今年的幸運兒已經抽出來了
        十三行博物館獻給星兒一份禮物
        山陀兒颱風新北市災害應變中心
        我們等了一會兒終於來了
        後厝漁港到底在哪兒呢
        不出來玩兒藝節看看表演嗎
        喜憨兒庇護工場推出新產品
      ]
        .each { |text| expect(codes(text)).not_to(include(:erhua), text) }
    end

    it "reports the form in the detail" do
      expect(
        described_class.examine("這事兒辦得挺漂亮的呢").findings.find { |entry| entry.code == :erhua }.detail
      )
        .to(eq("事兒"))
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

  describe "literary Chinese" do
    it "rejects a span dense in literary particles" do
      report = described_class.examine("吾嘗終日而思矣不如須臾之所學也")

      expect(report.reasons).to(eq(["literary_density: 13%"]))
    end

    it "admits modern prose with a single classical particle" do
      expect(codes("他在演講中引用了學而時習之不亦說乎這句話")).not_to(include(:literary_density))
      expect(codes("他說這件事就到此為止矣")).not_to(include(:literary_density))
    end
  end

  describe "positive evidence" do
    it "counts the 有 + V perfective without rejecting" do
      report = described_class.examine("我昨天有去士林夜市吃鹹酥雞。")

      expect(report).to(be_ok)
      expect(report.evidence).to(be > 0)
    end

    it "counts the 蛤 particle only apart from a Han neighbour" do
      expect(TWFilter::Evidence.hits("文蛤與蛤蜊都是在地漁產")).not_to(include("蛤"))
      expect(TWFilter::Evidence.hits("蛤？你剛剛說什麼")).to(include("蛤"))
    end

    it "reports the rate per 100 Han characters and the institutions named" do
      expect(TWFilter::Evidence.per_100("我昨天有去行政院")).to(eq(25.0))
      expect(TWFilter::Evidence.per_100("LINE Pay")).to(eq(0.0))
      expect(TWFilter::Evidence.markers("我昨天有去臺北的行政院")).to(eq(%w[臺北 行政院]))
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
      expect(report.reasons).to(eq(["simplified: 这个", "unlisted: 这个", "mainland: 信息"]))
      expect(report.codes).to(eq(%i[simplified unlisted mainland]))
    end
  end

  describe ".sentences" do
    it "splits normalized text into sentences" do
      expect(described_class.sentences(described_class.normalize("他說“好。”我走了..."))).to(
        eq(["他說「好。」", "我走了……"])
      )
    end
  end

  describe ".tier" do
    it "returns the highest MOE chart index of the span" do
      expect([described_class.tier("散步"), described_class.tier("饕餮"), described_class.tier("这个")]).to(
        eq([0, 1, nil])
      )
      expect(TWFilter::Checks::Script.tier("饕")).to(eq(1))
    end
  end

  describe ".provenance" do
    it "fingerprints the tables in use" do
      expect(described_class.provenance).to(include(version: TWFilter::VERSION, tables: 21))
      expect(described_class.provenance[:digest]).to(match(/\A[0-9a-f]{16}\z/))
    end
  end
end
