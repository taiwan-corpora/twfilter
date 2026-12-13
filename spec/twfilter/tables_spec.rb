# frozen_string_literal: true

RSpec.describe TWFilter::Tables do
  describe "the MOE character charts" do
    it "carries the official cardinalities, plus the unified forms no chart holds" do
      expect(described_class.rows("moe_common.txt").length).to(eq(4808))
      expect(described_class.rows("moe_secondary.txt").length).to(eq(6343))
      expect(described_class.rows("moe_rare.txt").length).to(eq(18_356 + 18))
    end

    it "partitions the character space" do
      common = described_class.set("moe_common.txt")
      secondary = described_class.set("moe_secondary.txt")
      rare = described_class.set("moe_rare.txt")

      expect(common & secondary).to(be_empty)
      expect(common & rare).to(be_empty)
      expect(secondary & rare).to(be_empty)
    end

    it "accepts the NFC form of every listed character at its tier or a more common one" do
      levels = {
        "moe_common.txt" => TWFilter::TIERS.fetch(:common),
        "moe_secondary.txt" => TWFilter::TIERS.fetch(:secondary),
        "moe_rare.txt" => TWFilter::TIERS.fetch(:rare),
        "moe_exception.txt" => TWFilter::TIERS.fetch(:common),
        "admitted_uncharted.txt" => TWFilter::TIERS.fetch(:common)
      }
      offenders = levels.flat_map { |name, level|
        described_class.rows(name).filter_map { |char|
          unified = char.unicode_normalize(:nfc)
          tier = TWFilter.tier(unified)
          format("%s U+%04X → U+%04X %s", name, char.ord, unified.ord, unified) if tier.nil? || tier > level
        }
      }

      expect(offenders).to(be_empty, "#{offenders.length} offenders:\n#{offenders.join("\n")}")
    end
  end

  describe "the derived simplified set" do
    it "excludes the variants that are standard in Taiwan" do
      overlap = described_class.set("variants_used_in_taiwan.txt") & described_class.set("simplified_only.txt")

      expect(overlap).to(be_empty)
    end
  end

  describe "the lexical detectors" do
    it "assigns each marker to one band only" do
      hard = TWFilter::Checks::Lexicon.hard_terms.keys.to_set
      soft = TWFilter::Checks::Lexicon.soft_terms.keys.to_set

      expect(hard & soft).to(be_empty)
    end

    it "exposes the Taiwan form as a bare term, without the attestation columns" do
      expect(TWFilter::Checks::Lexicon.taiwan_form("運行")).to(eq("執行"))
      expect(TWFilter::Checks::Lexicon.taiwan_form("信息")).to(eq("資訊"))
      expect(TWFilter::Checks::Lexicon.taiwan_form("不存在")).to(be_nil)
      TWFilter::Checks::Lexicon.hard_terms.each_value { |form| expect(form).not_to(include("\t")) }
    end

    it "names a distinct Taiwan form for every marker" do
      %i[hard_terms soft_terms].each do |band|
        TWFilter::Checks::Lexicon.public_send(band).each do |mainland, taiwan|
          expect(mainland).not_to(eq(taiwan), "#{band}: #{mainland}")
          expect(taiwan.to_s).not_to(be_empty, "#{band}: #{mainland}")
        end
      end
    end

    it "never contains a substring of positive Taiwan evidence" do
      detectors = TWFilter::Checks::Lexicon.hard_terms.keys + TWFilter::Checks::Lexicon.foreign_topics
      collisions = TWFilter::Evidence.terms.select { |term| detectors.any? { |bad| term.include?(bad) } }

      expect(collisions).to(be_empty, collisions.first(5).inspect)
    end
  end

  describe "the build" do
    it "reproduces the shipped tables byte for byte from tools/input" do
      Dir.mktmpdir do |directory|
        root = Pathname(__dir__).join("../..").expand_path
        output = IO.popen(
          {"TWFILTER_BUILD_OUT" => directory},
          ["ruby", root.join("tools/build_tables.rb").to_s],
          err: File::NULL,
          &:read
        )

        expect($?.success?).to(be(true), output)
        shipped = described_class::BUNDLED.children.map { |path| path.basename.to_s }.sort
        expect(Pathname(directory).children.map { |path| path.basename.to_s }.sort).to(eq(shipped))
        shipped.each do |name|
          expect(Pathname(directory).join(name).binread).to(eq(described_class::BUNDLED.join(name).binread), name)
        end
      end
    end
  end

  describe ".pairs" do
    it "splits each row at its first tab only" do
      pairs = described_class.pairs("mainland_hard.tsv")

      expect(pairs.fetch("信息")).to(eq("資訊\t0\t2612"))
      expect(pairs.length).to(eq(described_class.rows("mainland_hard.tsv").length))
    end

    it "raises for a table whose rows carry no tab" do
      expect { described_class.pairs("foreign_topics.txt") }.to(raise_error(ArgumentError))
    end
  end

  describe ".set" do
    it "answers membership from a set, not by scanning the rows" do
      expect(described_class.set("moe_rare.txt")).to(be_a(Set))
    end
  end

  describe ".manifest" do
    it "records a checksum for every shipped table" do
      manifest = described_class.manifest

      expect(manifest["version"]).to(eq(TWFilter::VERSION))
      expect(manifest["tables"].keys).to(match_array(described_class.names))
      manifest["tables"].each do |name, entry|
        expect(entry["sha256"]).to(eq(Digest::SHA256.hexdigest(described_class.dir.join(name).read)), name)
      end
    end
  end

  describe "the evidence table" do
    it "rejects a row that is not twelve fields with a yes/no flag and a decimal dominance" do
      Dir.mktmpdir do |directory|
        described_class.dir = directory
        good = "高雄\tmarkers\t高雄\t1\t10\t0\t10\t0\t10\t1.000\tno\t101.000"
        [
          good.sub("\tno\t", "\tmaybe\t"),
          good.sub("101.000", "1e3"),
          good.sub("101.000", "１０１"),
          good.sub("\t101.000", ""),
          "#{good}\t",
          "\t#{good.split("\t", 2).last}"
        ].each do |row|
          Pathname(directory).join("taiwan_evidence.tsv").write("#{row}\n")
          TWFilter.reset!

          expect { TWFilter::Evidence.terms }.to(raise_error(TWFilter::InvalidTableError), row)
        end

        Pathname(directory).join("taiwan_evidence.tsv").write("#{good}\n")
        TWFilter.reset!

        expect(TWFilter::Evidence.terms).to(eq(%w[高雄]))

        Pathname(directory).join("taiwan_evidence.tsv").write("#{good.sub("101.000", "101")}\n")
        TWFilter.reset!

        expect(TWFilter::Evidence.terms).to(eq(%w[高雄]))
      ensure
        described_class.dir = nil
      end
    end
  end

  describe ".dir" do
    it "can be redirected and restored" do
      Dir.mktmpdir do |directory|
        Pathname(directory).join("wenyan.txt").write("矣\n")
        described_class.dir = directory

        expect(described_class.rows("wenyan.txt")).to(eq(["矣"]))
      ensure
        described_class.dir = nil
      end

      expect(described_class.dir).to(eq(described_class::BUNDLED))
    end

    it "is read from TWFILTER_DATA_DIR when none is set" do
      Dir.mktmpdir do |directory|
        Pathname(directory).join("wenyan.txt").write("矣\n")
        allow(ENV).to(receive(:fetch).and_call_original)
        allow(ENV).to(receive(:fetch).with("TWFILTER_DATA_DIR", anything).and_return(directory))
        described_class.dir = nil

        expect(described_class.rows("wenyan.txt")).to(eq(["矣"]))
      ensure
        described_class.dir = nil
      end
    end

    it "raises a typed error for a missing table" do
      expect { described_class.rows("nothing.txt") }.to(raise_error(TWFilter::MissingTableError, /nothing\.txt/))
    end
  end
end
