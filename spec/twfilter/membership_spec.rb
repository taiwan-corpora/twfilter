# frozen_string_literal: true

require_relative "../../tools/evidence/statistics"

# Each table answers one question, and answering it wrongly costs either Taiwanese text or
# purity. These are the membership rules stated in NOTICES.md, enforced against the shipped
# data so a table cannot drift away from the rule that justifies it.
RSpec.describe "table membership" do
  let(:common) { TWFilter::Tables.set("moe_common.txt") }
  let(:charted) do
    TWFilter::Tables.set("moe_common.txt") +
      TWFilter::Tables.set("moe_secondary.txt") +
      TWFilter::Tables.set("moe_rare.txt")
  end

  describe "cantonese.txt" do
    it "excludes every 常用國字, which is by definition in everyday Taiwanese use" do
      offenders = TWFilter::Tables.rows("cantonese.txt").select { |char| common.include?(char) }

      expect(offenders).to(be_empty, "#{offenders.inspect} would reject ordinary Taiwanese text")
    end
  end

  describe "converted_orthography.txt" do
    it "excludes every charted character, leaving only forms Taiwan does not standardise" do
      offenders = TWFilter::Tables.rows("converted_orthography.txt").select { |char| charted.include?(char) }

      expect(offenders).to(be_empty, offenders.inspect)
    end

    it "admits 裏 and 着 through the exception chart rather than through a chart proper" do
      expect(TWFilter::Tables.set("moe_exception.txt")).to(include("裏", "着"))
    end

    it "excludes the forms Taiwan uses in names and technical compounds" do
      expect(TWFilter::Tables.rows("converted_orthography.txt")).not_to(include("峯", "牀"))
    end
  end

  describe "variants_used_in_taiwan.txt" do
    it "holds only charted characters, since an uncharted form is not standard here" do
      offenders = TWFilter::Tables.rows("variants_used_in_taiwan.txt").reject { |char| charted.include?(char) }

      expect(offenders).to(be_empty, offenders.inspect)
    end
  end

  describe "mainland_hard.tsv" do
    it "holds only pairs unattested in Taiwan whose Taiwan form is attested at least 3 times" do
      offenders = TWFilter::Tables
        .columns("mainland_hard.tsv")
        .reject { |_, _, mainland, taiwan| mainland.to_i.zero? && taiwan.to_i >= 3 }

      expect(offenders).to(be_empty, offenders.first(5).inspect)
    end

    it "carries no form the script check already rejects" do
      simplified = TWFilter::Tables.set("simplified_only.txt")
      offenders = TWFilter::Checks::Lexicon
        .hard_terms
        .keys
        .select { |term| term.each_char.any? { |char| simplified.include?(char) } }

      expect(offenders).to(be_empty, offenders.inspect)
    end
  end

  describe "regional_hard.tsv" do
    it "holds only forms unattested in Taiwan whose Taiwan counterpart is attested" do
      offenders = TWFilter::Tables
        .columns("regional_hard.tsv")
        .reject { |_, _, foreign, taiwan| foreign.to_i.zero? && taiwan.to_i >= 3 }

      expect(offenders).to(be_empty, offenders.first(5).inspect)
    end

    it "restores the Cantonese coverage lost by excluding 常用 characters" do
      %w[唔該 唔係 俾我].each { |term|
        expect(TWFilter.keep?("#{term}，我哋聽日再講一次")).to(be(false))
      }
      expect(TWFilter::Tables.rows("cantonese.txt")).not_to(include("唔", "俾"))
    end
  end

  describe "mainland_soft.tsv" do
    it "names a Taiwan form attested at least 3 times, so the pair is a real opposition" do
      offenders = TWFilter::Tables.columns("mainland_soft.tsv").reject { |_, _, _, taiwan| taiwan.to_i >= 3 }

      expect(offenders).to(be_empty, offenders.first(5).inspect)
    end
  end

  describe "mainland_exceptions.tsv" do
    it "masks only terms that are detectors, since the runtime keys the mask by the match" do
      detectors = TWFilter::Checks::Lexicon.hard_terms.keys + TWFilter::Checks::Lexicon.soft_terms.keys
      orphans = TWFilter::Checks::Lexicon.exceptions.keys - detectors

      expect(orphans).to(be_empty, "#{orphans.inspect} can never fire")
    end

    it "holds only masks that contain the term they mask" do
      offenders = TWFilter::Checks::Lexicon.exceptions.flat_map { |term, masks|
        masks.reject { |mask| mask.include?(term) }
      }

      expect(offenders).to(be_empty, offenders.inspect)
    end
  end

  describe "admitted_uncharted.txt" do
    it "holds only characters outside every MOE chart and the exception list" do
      offenders = TWFilter::Tables
        .rows("admitted_uncharted.txt")
        .select { |char| charted.include?(char) || TWFilter::Tables.set("moe_exception.txt").include?(char) }

      expect(offenders).to(be_empty, offenders.inspect)
    end
  end

  describe "erhua.txt" do
    it "holds only multi-character forms that end in the suffix and are not root windows" do
      headed = TWFilter::Tables.set("erhua_headed.txt")
      offenders = TWFilter::Tables
        .rows("erhua.txt")
        .reject { |form| form.length >= 2 && form.end_with?("兒") && !headed.include?(form) }

      expect(offenders).to(be_empty, offenders.inspect)
    end
  end

  describe "erhua_headed.txt" do
    it "holds only two-character windows opened by the suffix character" do
      offenders = TWFilter::Tables.rows("erhua_headed.txt").reject { |window|
        window.length == 2 && window.start_with?("兒")
      }

      expect(offenders).to(be_empty, offenders.inspect)
    end
  end

  describe "taiwan_evidence.tsv" do
    let(:statistics) { TWFilter::Evidence.statistics }

    it "lists each curated term once" do
      expect(statistics.map(&:first).tally.select { |_, n| n > 1 }).to(be_empty)
      expect(statistics.map { |row| row[TWFilter::Evidence::GROUP] }.tally).to(
        eq("lexicon" => 51, "particles" => 7, "markers" => 66, "grammar" => 20)
      )
    end

    it "states ratios that follow from its counts" do
      offenders = statistics.reject { |row| EvidenceStatistics.row(row.first(EvidenceStatistics::COUNTS)) == row }

      expect(offenders).to(be_empty, offenders.first(3).inspect)
    end

    it "flags as introduced exactly the terms whose converter ratio reaches the threshold" do
      flagged, clean = statistics.partition { |row| row[TWFilter::Evidence::INTRODUCED] == "yes" }

      expect(flagged.map { |row| Float(row[9]) }.min).to(be >= EvidenceStatistics::INTRODUCED_AT)
      expect(clean.map { |row| Float(row[9]) }.max).to(be < EvidenceStatistics::INTRODUCED_AT)
    end

    it "holds one character per sentence-final particle" do
      offenders = statistics.select { |row| row[TWFilter::Evidence::GROUP] == "particles" && row.first.length != 1 }

      expect(offenders).to(be_empty, offenders.inspect)
    end

    it "counts 有 + V only when the 有 is not negated" do
      expect(TWFilter::Evidence.count("我昨天有看")).to(eq(1))
      expect(TWFilter::Evidence.count("我昨天沒有看")).to(eq(0))
      expect(TWFilter::Evidence.count("你昨天有沒有看")).to(eq(0))
    end
  end
end
