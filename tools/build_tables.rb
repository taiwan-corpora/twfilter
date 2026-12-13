#!/usr/bin/env ruby
# frozen_string_literal: true

require "digest"
require "json"
require "pathname"
require "set"

require_relative "evidence/statistics"

SELF = Pathname(__dir__)
ROOT = SELF.parent
INPUT = SELF.join("input")
OUT = Pathname(ENV.fetch("TWFILTER_BUILD_OUT", ROOT.join("lib/twfilter/data").to_s))
MANIFEST = "MANIFEST.json"
VERSION = ROOT.join("lib/twfilter/version.rb").read[/VERSION = "([^"]+)"/, 1]

def read_json(path) = JSON.parse(path.read)

def characters(path)
  rows = read_json(path)
  usable, dropped = rows.partition { |row| row.length == 1 && row.match?(/\p{Han}/) }
  warn("  #{path.basename}: dropped #{dropped.length} unassigned code points") if dropped.any?
  usable
end

def with_unified_forms(chart, held = Set.new)
  listed = held + chart
  chart + chart.map { |char| char.unicode_normalize(:nfc) }.uniq.reject { |char| listed.include?(char) }
end

EMITTED = Set.new

def emit(name, rows)
  OUT.join(name).write("#{rows.join("\n")}\n")
  EMITTED << name
  warn(format("  %-30s %6d rows", name, rows.length))
end

def lines(path) = path.each_line.map(&:chomp).reject(&:empty?)

def opencc_table(name)
  INPUT.join("opencc", name).each_line.with_object({}) do |line, table|
    next if line.start_with?("#")

    parts = line.split
    table[parts.first] = parts.drop(1) if parts.length >= 2
  end
end

VARIANTS_USED_IN_TAIWAN = "秘群床峰粽庄晒痴霉虱灶昵肴羡痒洒".chars.to_set.freeze

def simplified_only
  source = opencc_table("STCharacters.txt")
  target = opencc_table("TSCharacters.txt").keys.to_set
  target.merge(source.each_value.to_a.flatten)
  source.keys.reject { |char| target.include?(char) }.to_set - VARIANTS_USED_IN_TAIWAN
end

ADMITTED_UNCHARTED = %w[〇].freeze

HARD_TO_SOFT = %w[錄像 複印 裏頭 身份證 初中].freeze

MAINLAND_EXCEPTIONS = {
  "信息" => %w[可信息 通信息],
  "打車" => %w[打車票 卡打車],
  "水平" => %w[水平面 水平線 水平儀 水平位移 水平方向 水平能見度 水平原 治水平],
  "視頻" => %w[電視頻道 電視頻率 影視頻道 視頻率],
  "運行" => %w[營運行為 運行李],
  "集成" => %w[集成大典 召集成],
  "互聯網" => %w[互聯網大學],
  "博客" => %w[博客來],
  "內存" => %w[內存入 內存放 內存款],
  "文檔" => %w[公文檔],
  "脫機" => %w[解脫機],
  "字段" => %w[數字段],
  "帶寬" => %w[綠帶寬],
  "初中" => %w[初中央 初中高],
  "身份證" => %w[身份證明],
  "交互" => %w[社交互 交互計算],
  "內核" => %w[內核定],
  "實時" => %w[事實時],
  "鏈接" => %w[區塊鏈接],
  "視圖" => %w[透視圖]
}.freeze

ERHUA = %w[玩兒 事兒 點兒].freeze

ERHUA_HEADED = %w[兒子 兒女 兒孫 兒媳 兒童 兒歌 兒戲 兒時 兒科 兒麻 兒福 兒少 兒茶 兒臂 兒藝].freeze

def sorted(rows) = rows.uniq.sort

def tsv(path) = lines(path).map { |line| line.split("\t") }

def by_taiwan_attestation(rows) = rows.each_with_index.sort_by { |row, index| [-row[3].to_i, index] }.map(&:first)

OUT.mkpath
warn("character tables")
common = with_unified_forms(characters(INPUT.join("moe/moe4808.json")))
exception = with_unified_forms(characters(INPUT.join("moe/moe_exception.json")))
held = common.to_set + exception + ADMITTED_UNCHARTED
secondary = with_unified_forms(characters(INPUT.join("moe/moe_next6343.json")), held)
rare = with_unified_forms(characters(INPUT.join("moe/moe_rare.json")), held + secondary)
emit("moe_common.txt", common)
emit("moe_secondary.txt", secondary)
emit("moe_rare.txt", rare)
emit("moe_exception.txt", exception)
emit("admitted_uncharted.txt", sorted(ADMITTED_UNCHARTED))
emit("simplified_only.txt", simplified_only.to_a.sort)
emit("variants_used_in_taiwan.txt", VARIANTS_USED_IN_TAIWAN.to_a.sort)
emit("converted_orthography.txt", sorted("裏着衞爲説麽綫墻眞啓衆産囯麪".chars))
emit("cantonese.txt", sorted("乜佢冇咁咗哋啱啲喺嗰嘅嘢嚟掂攞睇諗".chars))
emit("wenyan.txt", sorted("矣哉汝吾".chars))

warn("lexical tables")
hard, demoted = tsv(INPUT.join("lexicon/mainland_hard.tsv")).partition { |row| !HARD_TO_SOFT.include?(row.first) }
abort("HARD_TO_SOFT names a term absent from mainland_hard") unless demoted.length == HARD_TO_SOFT.length
emit("mainland_hard.tsv", hard.map { |row| row.join("\t") })
emit("mainland_soft.tsv", by_taiwan_attestation(tsv(INPUT.join("lexicon/mainland_soft.tsv")) + demoted).map { |row| row.join("\t") })
emit("regional_hard.tsv", lines(INPUT.join("lexicon/regional_hard.tsv")))
emit("foreign_topics.txt", sorted(lines(INPUT.join("lexicon/foreign_topics.txt"))))
emit("mainland_exceptions.tsv", MAINLAND_EXCEPTIONS.sort.map { |term, allowed| [term, *allowed].join("\t") })

warn("evidence and erhua tables")
EVIDENCE_GROUPS = %w[lexicon particles markers grammar].freeze
curated = EVIDENCE_GROUPS.flat_map { |group| sorted(lines(INPUT.join("evidence/#{group}.txt"))).map { |term| [term, group] } }
counted = lines(INPUT.join("evidence/counts.tsv")).to_h { |line| [line.split("\t", 3).first(2), line] }
abort("counts.tsv does not match the curated evidence lists") unless counted.keys.sort == curated.sort
emit("taiwan_evidence.tsv", EvidenceStatistics.rows(curated.map { |key| counted.fetch(key) }).map { |row| row.join("\t") })
emit("erhua.txt", sorted(ERHUA))
emit("erhua_headed.txt", sorted(ERHUA_HEADED))

previous = OUT.join(MANIFEST).exist? ? read_json(OUT.join(MANIFEST)).fetch("tables", {}).keys : []
(previous - EMITTED.to_a).each { |name| OUT.join(name).delete if OUT.join(name).exist? }

tables = EMITTED
  .sort
  .to_h { |name|
    [name, {"rows" => OUT.join(name).each_line.count, "sha256" => Digest::SHA256.hexdigest(OUT.join(name).read)}]
  }

OUT.join(MANIFEST).write("#{JSON.pretty_generate({"version" => VERSION, "tables" => tables})}\n")
warn(format("  %-30s %6d tables", MANIFEST, tables.length))

inputs = INPUT
  .glob("{moe,opencc,lexicon,evidence}/*")
  .sort
  .to_h { |path| [path.relative_path_from(INPUT).to_s, Digest::SHA256.hexdigest(path.read)] }

report = {"version" => VERSION, "inputs" => inputs, "tables" => tables.transform_values { |entry| entry["rows"] }}
SELF.join("build_tables_report.json").write("#{JSON.pretty_generate(report)}\n") if OUT == ROOT.join("lib/twfilter/data")
