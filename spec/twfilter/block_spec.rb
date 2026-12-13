# frozen_string_literal: true

RSpec.describe TWFilter::Block do
  describe ".judge" do
    it "keeps a window whose members pass and which carries Taiwan evidence" do
      window = Array.new(10) { "這是高雄的政策說明。" }

      expect(described_class.judge(window).length).to(eq(10))
    end

    it "keeps nothing from an empty window" do
      expect(described_class.judge([])).to(eq([]))
    end

    it "keeps a window whose failing share equals the tolerance and drops one above it" do
      passing = "這是高雄的政策說明。"
      failing = "这是大陆的政策说明。"
      policy = TWFilter::Policy.corpus.with(block_tolerance: 0.2)

      expect(described_class.judge(Array.new(8, passing) + Array.new(2, failing), policy: policy)).to(
        eq(Array.new(8, passing))
      )
      expect(described_class.judge(Array.new(7, passing) + Array.new(3, failing), policy: policy)).to(be_empty)
    end

    it "drops a window contaminated by a single failing member" do
      expect(described_class.judge(Array.new(10) { "这是大陆的政策说明。" })).to(be_empty)
    end

    it "drops a window that carries no Taiwan evidence" do
      expect(described_class.judge(Array.new(10) { "今天天氣很好我們出去走走。" })).to(be_empty)
    end

    it "tolerates failing members up to the policy share and drops only those" do
      window = Array.new(9) { "這是高雄的政策說明。" } + ["这是大陆的政策说明。"]
      policy = TWFilter::Policy.corpus.with(block_tolerance: 0.1)

      expect(described_class.judge(window, policy: policy)).to(eq(window.first(9)))
    end

    it "treats an integer evidence rate like the equal float" do
      window = ["我昨天有看電影。"] + Array.new(149, "今天天氣很好我們出去走走。")

      [1, 1.0].each do |rate|
        policy = TWFilter::Policy.corpus.with(evidence_per_100: rate)

        expect(described_class.judge(window, policy: policy)).to(be_empty, rate.inspect)
        expect(described_class.judge(window.first(100), policy: policy).length).to(eq(100), rate.inspect)
      end
    end

    it "counts evidence per sentence, so no term spans two of them" do
      split = ["我們明天要去臺", "南找朋友吃飯。"]
      whole = ["我們明天要去臺南", "南投也很漂亮。"]

      expect(TWFilter::Evidence.count(split.join)).to(eq(1))
      expect(described_class.judge(split)).to(be_empty)
      expect(described_class.judge(whole)).to(eq(whole))
    end

    it "sums the evidence of every sentence in the window" do
      window = ["我們搭捷運去行政院開會。"] + Array.new(199, "今天天氣很好我們出去走走。")

      expect(described_class.judge(window).length).to(eq(200))
      expect(described_class.judge(window + ["今天天氣很好我們出去走走。"])).to(be_empty)
    end

    it "selects evidence terms at the policy dominance threshold" do
      window = Array.new(10, "這是臺灣的政策說明。")
      recall = TWFilter::Policy.corpus.with(evidence_dominance: 2.0)

      expect(described_class.judge(window)).to(be_empty)
      expect(described_class.judge(window, policy: recall)).to(eq(window))
    end

    it "requires the policy evidence rate per 100 sentences" do
      window = Array.new(10) { "這是高雄的政策說明。" }

      expect(described_class.judge(window, policy: TWFilter::Policy.corpus.with(evidence_per_100: 100.0)).length).to(
        eq(10)
      )
      expect(described_class.judge(window, policy: TWFilter::Policy.corpus.with(evidence_per_100: 101.0))).to(be_empty)
    end
  end

  describe ".each_kept" do
    let(:lines) {
      Array.new(4) { "這是高雄的政策說明。" } +
        ["这是大陆的政策说明。"] +
        Array.new(4) { "這是高雄的政策說明。" }
    }

    it "judges consecutive windows of the given size, including a short last one" do
      expect(described_class.each_kept(lines, size: 5).to_a).to(eq(lines.last(4)))
    end

    it "judges no empty trailing window when the lines fill the windows exactly" do
      expect(described_class.each_kept(Array.new(10, "這是高雄的政策說明。"), size: 5).to_a.length).to(eq(10))
      expect(described_class.each_kept([], size: 5).to_a).to(eq([]))
    end

    it "judges windows of SIZE lines unless told otherwise" do
      expect(described_class.each_kept(lines).to_a).to(
        eq(described_class.each_kept(lines, size: described_class::SIZE).to_a)
      )
    end

    it "yields to a block" do
      kept = []
      described_class.each_kept(lines, size: 5) { |line| kept << line }

      expect(kept).to(eq(lines.last(4)))
    end

    it "applies the given policy to every window, with or without a block" do
      short = Array.new(7, "高雄好")
      policy = TWFilter::Policy.corpus.with(han_range: (1..60))
      kept = []
      described_class.each_kept(short, size: 5, policy: policy) { |line| kept << line }

      expect(described_class.each_kept(short, size: 5).to_a).to(be_empty)
      expect(described_class.each_kept(short, size: 5, policy: policy).to_a).to(eq(short))
      expect(kept).to(eq(short))
      expect(described_class.judge(short, policy: policy)).to(eq(short))
    end
  end
end
