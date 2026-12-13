# frozen_string_literal: true

RSpec.describe TWFilter::Subject do
  let(:compatibility) { "我們去意大\u{F9DD}旅行了三個星期" }

  it "judges a CJK compatibility ideograph as the unified character" do
    expect(codes("\u{F934}師說這個政策很重要")).not_to(include(:unlisted))
    expect(TWFilter.tier("\u{F934}師")).to(eq(0))
  end

  it "takes the corpus policy unless told otherwise" do
    expect(described_class.new("好").policy).to(eq(TWFilter::Policy.corpus))
  end

  it "leaves text in an encoding other than UTF-8 as it is" do
    text = "東京".encode(Encoding::Shift_JIS)

    expect(described_class.new(text).text).to(equal(text))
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

  it "returns a fragment it cannot locate, or an empty one, as given" do
    subject = described_class.new("這是cafe\u{0301}的說明")

    expect(subject.original("不在這裡")).to(eq("不在這裡"))
    expect(subject.original("")).to(eq(""))
    expect(subject.original("caf\u{00E9}")).to(eq("cafe\u{0301}"))
  end

  it "searches and measures the NFC form" do
    subject = described_class.new("這是cafe\u{0301}")

    expect(subject.include?("caf\u{00E9}")).to(be(true))
    expect(subject.include?("cafe")).to(be(false))
    expect(subject.ratio).to(eq(2.fdiv(6)))
    expect(described_class.new("").ratio).to(eq(0.0))
  end

  it "lists the characters of the NFC form" do
    expect(described_class.new("臺北cafe\u{0301}").chars).to(eq(["臺", "北", "c", "a", "f", "\u{00E9}"]))
  end

  it "maps a cluster whose NFC form is longer than one character" do
    expect(
      TWFilter.examine("e\u{0344}的信息系統說明文件").findings.find { |entry| entry.code == :mainland }.detail
    )
      .to(eq("信息"))
  end

  it "leaves text that is already in NFC untouched" do
    subject = described_class.new("這個政策有沒有經過完整評估")

    expect(subject.text).to(equal(subject.source))
  end
end
