# frozen_string_literal: true

# Character sets are string literals, and a formatter that rewrites quoting can silently
# change them: an unescaped # before @ or { turns the rest of the literal into
# interpolation. These specs pin the exact contents so such a rewrite fails the suite.
RSpec.describe "character inventories" do
  describe TWFilter::Punctuation do
    it "pins the ASCII punctuation set" do
      expect(described_class::LATIN.to_a.sort.join).to(eq("!\"\#$%&'()*+,-./:;<=>?@[\\]^_`{|}"))
      expect(described_class::LATIN.size).to(eq(31))
    end

    it "admits the ASCII characters most exposed to interpolation damage" do
      %w[# @ _ { } $ ^ ` | \\].each { |char| expect(described_class::LATIN).to(include(char), char) }
      expect(described_class.offenders("#tag @user snake_case ${var}")).to(be_empty)
    end

    it "pins the Taiwan punctuation set" do
      expect(described_class::TAIWAN.to_a.sort.join).to(
        eq("—…‧─、。〈〉《》「」『』【】〔〕！（），：；？")
      )
      expect(described_class::TAIWAN.size).to(eq(25))
    end

    it "pins the strict and wide inventories" do
      expect(described_class::STRICT.size).to(eq(63))
      expect(described_class::WIDE.size).to(eq(79))
      expect(described_class::WIDE).to(be > described_class::STRICT)
    end

    it "pins the width-folding table" do
      expect(described_class::WIDTH.length).to(eq(24))
      described_class::WIDTH.each do |wide, narrow|
        expect(wide.ord - narrow.ord).to(eq(0xFEE0), "#{wide} → #{narrow}")
      end
    end

    it "keeps every rule well formed" do
      described_class::RULES.each do |pattern, replacement|
        expect(pattern).to(be_a(Regexp).or(be_a(String)))
        expect(replacement).to(be_a(String).or(be_a(Hash)).or(be_a(Proc)))
      end

      expect(described_class::RULES.length).to(eq(24))
    end
  end

  describe TWFilter::Checks::Erhua do
    it "pins the marker" do
      expect(described_class::MARK).to(eq("兒"))
      expect(described_class::MARK.length).to(eq(1))
    end
  end

  describe TWFilter::Han do
    it "pins the block boundaries" do
      expect(described_class::BMP).to(eq(0x4E00..0x9FFF))
      expect(described_class::EXTENSION_A).to(eq(0x3400..0x4DBF))
    end
  end

  describe "every shipped string literal" do
    it "contains no interpolation artefact" do
      Dir[File.expand_path("../../lib/**/*.rb", __dir__)].each do |file|
        source = File.read(file)

        expect(source).not_to(match(/(?<!\\)#[@$][A-Za-z_]/), "#{file}: bare #@ or #$ interpolation shorthand")
      end
    end
  end
end
