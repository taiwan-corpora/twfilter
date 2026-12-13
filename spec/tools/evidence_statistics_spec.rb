# frozen_string_literal: true

require_relative "../../tools/evidence/statistics"

RSpec.describe EvidenceStatistics do
  let(:fixtures) { Pathname(__dir__).join("../fixtures") }
  let(:rows) { described_class.rows(fixtures.join("evidence_counts.tsv").readlines).to_h { |row| [row.first, row] } }

  it "appends the converter ratio, the introduced flag and the dominance to the counts" do
    expect(rows.values.map { |row| "#{row.join("\t")}\n" }.join).to(eq(fixtures.join("taiwan_evidence.tsv").read))
    expect(rows.fetch("甲")).to(eq(%w[甲 lexicon 甲 2998 100000 10 1000 10 1000 1.000 no 2.998]))
  end

  it "flags a term as introduced from a converter ratio of 2.000 and not at 1.999" do
    expect(rows.fetch("乙").last(3)).to(eq(%w[2.000 yes 1.000]))
    expect(rows.fetch("丙").last(3)).to(eq(%w[1.999 no 1.000]))
    expect(rows.fetch("癸").last(3)).to(eq(%w[49.951 yes 99.901]))
  end

  it "writes dominance on both sides of 3.0 and of 2.0" do
    expect(%w[丁 甲 壬 戊].map { |term| rows.fetch(term).last }).to(eq(%w[3.000 2.998 2.000 1.999]))
  end

  it "keeps a ratio finite when a form is absent" do
    expect(rows.fetch("己").last(3)).to(eq(%w[1.000 no 1.000]))
    expect(rows.fetch("庚").last).to(eq("50001.000"))
  end

  it "compares rates, so corpora of different sizes give the same ratio" do
    expect(rows.fetch("辛").last(3)).to(eq(rows.fetch("丁").last(3)))
  end

  it "refuses a row without nine count fields or with a count that is not an integer" do
    expect { described_class.row(%w[甲 lexicon 甲 1 2]) }.to(raise_error(ArgumentError))
    expect { described_class.row(%w[甲 lexicon 甲 x 1000 1 1000 1 1000]) }.to(raise_error(ArgumentError))
  end
end
