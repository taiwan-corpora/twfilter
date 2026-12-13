# frozen_string_literal: true

RSpec.describe TWFilter::Punctuation do
  def normalize(text, **options) = described_class.normalize(text, **options)

  describe ".normalize" do
    it "maps Western quotation marks onto 「」 and 『』" do
      expect(normalize("他說“好”。")).to(eq("他說「好」。"))
      expect(normalize("他說“我讀了‘論語’”。")).to(eq("他說「我讀了『論語』」。"))
    end

    it "leaves the Latin apostrophe alone" do
      expect(normalize("don't")).to(eq("don't"))
    end

    it "maps the separator dot onto U+2027" do
      expect(normalize("馬丁·路德")).to(eq("馬丁‧路德"))
      expect(normalize("馬丁・路德")).to(eq("馬丁‧路德"))
    end

    it "renders the ellipsis as exactly two code points" do
      expect(normalize("等等...")).to(eq("等等……"))
      expect(normalize("等等…")).to(eq("等等……"))
      expect(normalize("等等…………")).to(eq("等等……"))
    end

    it "renders the dash as two box-drawing characters" do
      expect(normalize("他來了—帶著雨傘。")).to(eq("他來了──帶著雨傘。"))
    end

    it "widens halfwidth punctuation adjacent to Han" do
      expect(normalize("你好,世界.")).to(eq("你好，世界。"))
      expect(normalize("真的嗎?是的!")).to(eq("真的嗎？是的！"))
    end

    it "preserves the decimal point between digits" do
      expect(normalize("圓周率是3.14。")).to(eq("圓周率是3.14。"))
    end

    it "narrows fullwidth Latin" do
      expect(normalize("ＰＤＦ檔案")).to(eq("PDF檔案"))
    end

    it "removes whitespace between Han and around fullwidth punctuation" do
      expect(normalize("你 好 世 界")).to(eq("你好世界"))
      expect(normalize("你好 ， 世界 。")).to(eq("你好，世界。"))
    end

    it "collapses repeated terminators unless asked not to" do
      expect(normalize("真的嗎？？？")).to(eq("真的嗎？"))
      expect(normalize("真的嗎？？？", collapse_repeats: false)).to(eq("真的嗎？？？"))
    end

    it "composes to NFC, rewrites every occurrence and trims the ends" do
      expect(normalize("cafe\u{0301}")).to(eq("caf\u{00E9}"))
      expect(normalize("你好,世界,再見.")).to(eq("你好，世界，再見。"))
      expect(normalize("真的嗎？？？好啊！！！")).to(eq("真的嗎？好啊！"))
      expect(normalize("  你好  ")).to(eq("你好"))
      expect(normalize(nil)).to(eq(""))
      expect(normalize("＃標籤＄１００［註］")).to(eq("#標籤$100[註]"))
    end

    it "canonicalises the wave dash" do
      expect(normalize("三〜五天")).to(eq("三～五天"))
    end
  end

  describe ".offenders" do
    it "reports characters outside the inventory" do
      expect(described_class.offenders("你好★世界")).to(eq(["★"]))
      expect(described_class.offenders("你好，world 3.14「引號」")).to(be_empty)
    end

    it "admits ASCII punctuation that survives normalization" do
      expect(described_class.offenders("email@example.com #tag under_score")).to(be_empty)
    end

    it "admits Bopomofo and its tone marks" do
      expect(described_class.offenders("ㄅㄆㄇㄈˊˇˋ˙")).to(be_empty)
    end

    it "narrows the inventory under the strict setting" do
      expect(described_class.offenders("三～五天", punctuation: :wide)).to(be_empty)
      expect(described_class.offenders("三～五天", punctuation: :strict)).to(eq(["～"]))
    end

    it "lists each offending character once" do
      expect(described_class.offenders("你好★★世界")).to(eq(["★"]))
    end
  end

  describe ".acceptable?" do
    it "judges against the wide inventory unless told otherwise" do
      expect(described_class.acceptable?("～")).to(be(true))
      expect(described_class.acceptable?("～", set: described_class::SETS.fetch(:strict))).to(be(false))
    end
  end
end
