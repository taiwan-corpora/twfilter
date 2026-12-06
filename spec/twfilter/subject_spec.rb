# frozen_string_literal: true

RSpec.describe TWFilter::Subject do
  let(:compatibility) { "我們去意大\u{F9DD}旅行了三個星期" }

  it "judges a CJK compatibility ideograph as the unified character" do
    expect(codes("\u{F934}師說這個政策很重要")).not_to(include(:unlisted))
    expect(TWFilter.tier("\u{F934}師")).to(eq(0))
  end

  it "returns the caller's text unchanged" do
    expect(TWFilter.examine(compatibility).text).to(eq(compatibility))
  end

  it "quotes the caller's spelling in every detail" do
    finding = TWFilter.examine(compatibility).findings.find { |entry| entry.code == :mainland }

    expect(finding.detail).to(eq("意大\u{F9DD}"))
    expect(compatibility).to(include(finding.detail))
  end

  it "maps decomposed sequences back to the caller's grapheme clusters" do
    text = "這是cafe\u{0301}的信息系統說明"
    report = TWFilter.examine(text)

    expect(report.findings.map(&:detail)).to(
      all(satisfy { |detail| detail.nil? || text.include?(detail) || detail.match?(/\A\d/) })
    )
    expect(report.findings.find { |entry| entry.code == :mainland }.detail).to(eq("信息"))
  end

  it "leaves text that is already in NFC untouched" do
    subject = described_class.new("這個政策有沒有經過完整評估")

    expect(subject.text).to(equal(subject.source))
  end
end
