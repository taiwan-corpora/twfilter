# frozen_string_literal: true

RSpec.describe TWFilter::Block do
  describe ".judge" do
    it "keeps a window whose members pass and which carries Taiwan evidence" do
      window = Array.new(10) { "這是臺灣的政策說明。" }

      expect(described_class.judge(window).length).to(eq(10))
    end

    it "drops a window contaminated by a single failing member" do
      expect(described_class.judge(Array.new(10) { "这是大陆的政策说明。" })).to(be_empty)
    end

    it "drops a window that carries no Taiwan evidence" do
      expect(described_class.judge(Array.new(10) { "今天天氣很好我們出去走走。" })).to(be_empty)
    end

    it "tolerates failing members up to the policy share and drops only those" do
      window = Array.new(9) { "這是臺灣的政策說明。" } + ["这是大陆的政策说明。"]
      policy = TWFilter::Policy.corpus.with(block_tolerance: 0.1)

      expect(described_class.judge(window, policy: policy)).to(eq(window.first(9)))
    end

    it "requires the policy evidence rate per 100 sentences" do
      window = Array.new(10) { "這是臺灣的政策說明。" }

      expect(described_class.judge(window, policy: TWFilter::Policy.corpus.with(evidence_per_100: 100.0)).length).to(
        eq(10)
      )
      expect(described_class.judge(window, policy: TWFilter::Policy.corpus.with(evidence_per_100: 101.0))).to(be_empty)
    end
  end

  describe ".each_kept" do
    let(:lines) {
      Array.new(4) { "這是臺灣的政策說明。" } +
        ["这是大陆的政策说明。"] +
        Array.new(4) { "這是臺灣的政策說明。" }
    }

    it "judges consecutive windows of the given size, including a short last one" do
      expect(described_class.each_kept(lines, size: 5).to_a).to(eq(lines.last(4)))
    end

    it "yields to a block" do
      kept = []
      described_class.each_kept(lines, size: 5) { |line| kept << line }

      expect(kept.length).to(eq(4))
    end
  end
end
