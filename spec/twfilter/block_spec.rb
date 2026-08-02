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
  end
end
