# frozen_string_literal: true

RSpec.describe "table sources" do
  around do |example|
    Dir.mktmpdir { |directory|
      @overlay = Pathname(directory)
      example.run
    }
  ensure
    TWFilter::Tables.overlay = nil
    TWFilter::Tables.dir = nil
  end

  def write(name, *rows) = @overlay.join(name).write("#{rows.join("\n")}\n")

  describe "the bundled copy" do
    it "is the default" do
      expect(TWFilter::Tables.dir).to(eq(TWFilter::Tables::BUNDLED))
      expect(TWFilter::Tables.overlay).to(be_nil)
    end
  end

  describe "a replacement directory" do
    it "supplants the bundled tables entirely" do
      write("wenyan.txt", "矣")
      TWFilter::Tables.dir = @overlay

      expect(TWFilter::Tables.rows("wenyan.txt")).to(eq(["矣"]))
    end

    it "ignores files and directories that are not tables, as in a checkout of the dataset" do
      TWFilter::Tables::BUNDLED.children.each { |path| FileUtils.cp(path, @overlay) }
      %w[README.md LICENSE NOTICES.md .gitattributes].each { |name| @overlay.join(name).write("text\twith tab\n") }
      @overlay.join("licenses").mkpath
      @overlay.join("folder.txt").mkpath
      bundled = TWFilter.provenance
      TWFilter::Tables.dir = @overlay

      expect(TWFilter::Tables.names).to(
        eq(TWFilter::Tables::BUNDLED.children.map { |path| path.basename.to_s }.grep(/\.(txt|tsv)\z/).sort)
      )
      expect(TWFilter.provenance[:digest]).to(eq(bundled[:digest]))
    end

    it "has an empty manifest when the directory carries none" do
      write("wenyan.txt", "矣")
      TWFilter::Tables.dir = @overlay

      expect(TWFilter::Tables.manifest).to(eq({}))
    end

    it "drops the derived patterns along with the tables" do
      TWFilter::Tables::BUNDLED.children.each { |path| FileUtils.cp(path, @overlay) }
      @overlay.join("erhua.txt").write("事兒\n這兒\n")
      expect(TWFilter::Checks::Erhua.offender("我們這兒很好")).to(be_nil)
      TWFilter::Tables.dir = @overlay

      expect(TWFilter::Checks::Erhua.offender("我們這兒很好")).to(eq("這兒"))
    end

    it "ignores blank lines" do
      write("wenyan.txt", "矣", "", "哉")
      TWFilter::Tables.dir = @overlay

      expect(TWFilter::Tables.rows("wenyan.txt")).to(eq(%w[矣 哉]))
    end

    it "raises for a table it does not provide" do
      TWFilter::Tables.dir = @overlay

      expect { TWFilter::Tables.rows("wenyan.txt") }.to(raise_error(TWFilter::MissingTableError, /wenyan/))
    end
  end

  describe "an overlay" do
    it "adds rows without touching the bundled copy" do
      write("cantonese.add.txt", "冧")
      before = TWFilter::Tables.rows("cantonese.txt").length
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.rows("cantonese.txt")).to(include("冧"))
      expect(TWFilter::Tables.rows("cantonese.txt").length).to(eq(before + 1))
    end

    it "keeps each row once when an added row is already there" do
      write("cantonese.add.txt", "佢")
      before = TWFilter::Tables.rows("cantonese.txt").length
      TWFilter::Tables.overlay = @overlay.to_s

      expect(TWFilter::Tables.overlay).to(eq(@overlay))
      expect(TWFilter::Tables.rows("cantonese.txt").length).to(eq(before))
      expect(TWFilter::Tables.names.count("cantonese.txt")).to(eq(1))
    end

    it "drops every derived pattern and count when it changes" do
      write("erhua.add.txt", "這兒")
      write("taiwan_evidence.add.tsv", "哇\tparticles\t哇\t9\t100\t0\t100\t0\t100\t1.000\tno\t90001.000")
      write("admitted_uncharted.add.txt", "\u{20BB7}")
      expect(
        [
          TWFilter::Checks::Erhua.offender("我們這兒很好"),
          TWFilter::Evidence.count("好哇"),
          TWFilter.tier("\u{20BB7}")
        ]
      )
        .to(
          eq([nil, 0, nil])
        )
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Checks::Erhua.offender("我們這兒很好")).to(eq("這兒"))
      expect(TWFilter::Evidence.count("好哇")).to(eq(1))
      expect(TWFilter.tier("\u{20BB7}")).to(eq(0))
      expect(TWFilter.reset!).to(equal(TWFilter))
    end

    it "freezes the rows it merges" do
      write("cantonese.add.txt", "冧")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.rows("cantonese.txt")).to(be_frozen)
    end

    it "matches the longest erhua form that starts at a position" do
      write("erhua.add.txt", "玩兒命")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Checks::Erhua.offender("他開車真是玩兒命")).to(eq("玩兒命"))
    end

    it "keeps a character at the most common tier of the charts that list it" do
      write("moe_rare.add.txt", "的")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter.tier("的")).to(eq(TWFilter::TIERS.fetch(:common)))
    end

    it "removes rows by key" do
      write("foreign_topics.remove.txt", "北京")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.rows("foreign_topics.txt")).not_to(include("北京"))
    end

    it "removes a pair by its full row" do
      write("mainland_hard.remove.tsv", TWFilter::Tables.rows("mainland_hard.tsv").first)
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Checks::Lexicon.hard_terms).not_to(have_key("信息"))
    end

    it "removes a keyed pair by its first field alone" do
      write("mainland_hard.remove.tsv", "信息")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Checks::Lexicon.hard_terms).not_to(have_key("信息"))
    end

    it "takes the operation from the last suffix before the extension only" do
      write("house.address.add.txt", "自訂用語")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.names).to(include("house.address.txt"))
    end

    it "is read from TWFILTER_OVERLAY_DIR when no overlay is set" do
      write("cantonese.add.txt", "冧")
      allow(ENV).to(receive(:[]).and_call_original)
      allow(ENV).to(receive(:[]).with("TWFILTER_OVERLAY_DIR").and_return(@overlay.to_s))
      TWFilter::Tables.overlay = nil

      expect(TWFilter::Tables.overlay).to(eq(@overlay))
      expect(TWFilter::Tables.rows("cantonese.txt")).to(include("冧"))
    end

    it "is read from TWFILTER_OVERLAY_DIR in a fresh process" do
      write("mainland_hard.add.tsv", "贊助商\t贊助廠商")
      lib = Pathname(__dir__).join("../../lib").expand_path.to_s
      script = "require \"twfilter\"; print TWFilter.keep?(\"這個活動的贊助商是一家大公司\")"
      output = IO.popen({"TWFILTER_OVERLAY_DIR" => @overlay.to_s}, ["ruby", "-I", lib, "-e", script], &:read)

      expect(output).to(eq("false"))
    end

    it "replaces a whole table when the name carries no suffix" do
      write("wenyan.txt", "哉")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.rows("wenyan.txt")).to(eq(["哉"]))
    end

    it "changes the verdict, not merely the table" do
      expect(TWFilter).to(be_keep("這個活動的贊助商是一家大公司。"))

      write("mainland_hard.add.tsv", "贊助商\t贊助廠商")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter).not_to(be_keep("這個活動的贊助商是一家大公司。"))
      expect(TWFilter.examine("這個活動的贊助商是一家大公司。").reasons).to(
        include("mainland: 贊助商")
      )
    end

    it "is reported by provenance, with a digest that differs from the bundled one" do
      bundled = TWFilter.provenance

      write("cantonese.add.txt", "冧")
      TWFilter::Tables.overlay = @overlay
      extended = TWFilter.provenance

      expect(bundled[:overlay]).to(be_nil)
      expect(extended[:overlay]).to(eq(@overlay.to_s))
      expect(extended[:digest]).not_to(eq(bundled[:digest]))
    end
  end

  describe "validation" do
    it "rejects a character table whose rows are not single Han characters" do
      write("wenyan.txt", "矣哉")
      TWFilter::Tables.dir = @overlay

      expect { TWFilter::Tables.rows("wenyan.txt") }.to(raise_error(TWFilter::InvalidTableError, /chars.*矣哉/))
    end

    it "rejects a pair table whose rows carry a single field" do
      write("mainland_hard.add.tsv", "信息")
      TWFilter::Tables.overlay = @overlay

      expect { TWFilter::Tables.rows("mainland_hard.tsv") }.to(raise_error(TWFilter::InvalidTableError, /pairs/))
    end

    it "rejects a character row that is not Han, naming the file and the row" do
      write("wenyan.txt", "矣", "a")
      TWFilter::Tables.dir = @overlay

      expect { TWFilter::Tables.rows("wenyan.txt") }.to(
        raise_error(
          TWFilter::InvalidTableError,
          /#{Regexp.escape(@overlay.join("wenyan.txt").to_s)}: expected chars, got "a"/
        )
      )
    end

    it "rejects a pair row whose first field is empty or whose fields are not tab-separated" do
      ["\t資訊", "信息 資訊"].each do |row|
        write("mainland_hard.add.tsv", row)
        TWFilter::Tables.overlay = @overlay

        expect { TWFilter::Tables.rows("mainland_hard.tsv") }.to(raise_error(TWFilter::InvalidTableError), row)
      end
    end

    it "validates a whole table replaced by the overlay" do
      write("wenyan.txt", "矣哉")
      TWFilter::Tables.overlay = @overlay

      expect { TWFilter::Tables.rows("wenyan.txt") }.to(raise_error(TWFilter::InvalidTableError))
    end

    it "rejects a term table whose rows carry tabs" do
      write("foreign_topics.add.txt", "北京\t首都")
      TWFilter::Tables.overlay = @overlay

      expect { TWFilter::Tables.rows("foreign_topics.txt") }.to(raise_error(TWFilter::InvalidTableError, /terms/))
    end

    it "keeps a space inside a field and removes a pair by a first field that carries one" do
      write("mainland_soft.add.tsv", "電子 郵箱\t電子郵件\t0\t5")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.columns("mainland_soft.tsv").last).to(eq(["電子 郵箱", "電子郵件", "0", "5"]))
      expect(TWFilter::Tables.pairs("mainland_soft.tsv").fetch("電子 郵箱")).to(eq("電子郵件\t0\t5"))

      write("mainland_soft.remove.tsv", "電子 郵箱")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.pairs("mainland_soft.tsv")).not_to(have_key("電子 郵箱"))
    end

    it "drops trailing empty fields from a pair row" do
      write("mainland_hard.add.tsv", "贊助商\t贊助廠商\t\t")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.columns("mainland_hard.tsv").last).to(eq(%w[贊助商 贊助廠商]))
      expect(TWFilter::Checks::Lexicon.taiwan_form("贊助商")).to(eq("贊助廠商"))
    end

    it "accepts a table name it does not know, treating it as terms" do
      write("house_style.txt", "自訂用語")
      TWFilter::Tables.overlay = @overlay

      expect(TWFilter::Tables.rows("house_style.txt")).to(eq(["自訂用語"]))
    end
  end
end
