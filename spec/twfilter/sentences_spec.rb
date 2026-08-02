# frozen_string_literal: true

RSpec.describe TWFilter::Sentences do
  def split(text, **options) = described_class.split(text, **options)

  describe ".split" do
    it "breaks on terminal punctuation" do
      expect(split("我來了。他走了。")).to(eq(["我來了。", "他走了。"]))
    end

    it "keeps a closing bracket with its own sentence" do
      expect(split("他說：「好。」我走了。")).to(eq(["他說：「好。」", "我走了。"]))
    end

    it "treats the six-dot ellipsis as one terminator" do
      expect(split("等等……然後呢？")).to(eq(["等等……", "然後呢？"]))
    end

    it "does not break on the enumeration comma" do
      expect(split("蘋果、香蕉、橘子都很好吃。")).to(eq(["蘋果、香蕉、橘子都很好吃。"]))
    end

    it "breaks on the semicolon only when clause splitting is enabled" do
      expect(split("他來了；我走了。")).to(eq(["他來了；", "我走了。"]))
      expect(split("他來了；我走了。", clause: false)).to(eq(["他來了；我走了。"]))
    end

    it "keeps a trailing fragment that carries no terminator" do
      expect(split("我來了。他還在路上")).to(eq(["我來了。", "他還在路上"]))
    end

    it "does not break inside a run of terminators" do
      expect(split("真的嗎？！")).to(eq(["真的嗎？！"]))
    end

    it "returns a document without terminators as one piece" do
      text = "第一項" * 5000

      expect(split(text)).to(eq([text]))
    end

    it "loses no character and duplicates none" do
      text = "他說：「好。」我走了……真的嗎？！那就這樣；再見。尾巴"

      expect(split(text).join).to(eq(text))
    end

    it "runs in time linear in document length" do
      unit = "這是一個測試句子，用來量測分句的速度。"
      small = timed { split(unit * 2_000) }
      large = timed { split(unit * 8_000) }

      expect(large / [small, 1e-6].max).to(be < 12.0)
    end
  end

  describe ".shaped?" do
    it "applies the han count and ratio of the policy" do
      expect(described_class).to(be_shaped("這個政策有沒有經過完整的評估？"))
      expect(described_class).not_to(be_shaped("好。"))
      expect(described_class).not_to(be_shaped("abcdefghijklmnop 你好嗎？"))
    end
  end

  def timed
    started = Process.clock_gettime(Process::CLOCK_MONOTONIC)
    yield
    Process.clock_gettime(Process::CLOCK_MONOTONIC) - started
  end
end
