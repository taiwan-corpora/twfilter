#!/usr/bin/env ruby
# frozen_string_literal: true

require "digest"
require "json"
require "pathname"
require "set"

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

TAIWAN_MARKERS = %w[
  中華民國 交通部 便利商店 健保 僑委會 內政部 勞保 南投 台中 台北 台南 台東 台灣 台鐵 司法院 嘉義
  國中 國小 國防部 基隆 學測 宜蘭 屏東 彰化 悠遊卡 戶政 技專校院 指考 教育部 文化部 新北 新台幣
  新竹 新臺幣 會考 桃園 民國 澎湖 環保署 監察院 立法院 統一發票 統測 經濟部 縣市政府 總統府 考試院 臺中
  臺北 臺南 臺東 臺灣 花蓮 苗栗 行政院 衛福部 農委會 鄉鎮市 里長 金管會 金門 陸委會 雲林 馬祖 高職 高雄
].freeze

TAIWAN_LEXICON = %w[
  伺服器 便當 光碟 公車 冷氣 列印 叫車 品質 宵夜 寬頻 寮國 專案 幼稚園 影印 影片 捷運 早安 智慧型手機
  桌上型電腦 機車 水準 泡麵 滑鼠 硬碟 硬體 程式 筆記型電腦 管道 簡訊 紐西蘭 網路 網際網路 義大利 腳踏車
  螢幕 行動電話 視訊 計程車 記憶體 資料庫 資訊 超商 身分證 軟體 部落格 錄影 隨身碟 雪梨 雷射 鳳梨 貓熊
].freeze

TAIWAN_PARTICLES = %w[咧 唷 喔 囉 欸 蛤 齁].freeze

TAIWAN_GRAMMAR = %w[
  好好吃 好好玩 就醬 很會 有來 有做 有到 有去 有吃 有在 有寫 有帶 有想 有拿 有玩 有看 有給 有聽 有說 有買
].freeze

ERHUA = %w[玩兒 事兒 點兒].freeze

ERHUA_HEADED = %w[兒子 兒女 兒孫 兒媳 兒童 兒歌 兒戲 兒時 兒科 兒麻 兒福 兒少 兒茶 兒臂 兒藝].freeze

def sorted(rows) = rows.uniq.sort

def tsv(path) = lines(path).map { |line| line.split("\t") }

def by_taiwan_attestation(rows) = rows.each_with_index.sort_by { |row, index| [-row[3].to_i, index] }.map(&:first)

OUT.mkpath
warn("character tables")
emit("moe_common.txt", characters(INPUT.join("moe/moe4808.json")))
emit("moe_secondary.txt", characters(INPUT.join("moe/moe_next6343.json")))
emit("moe_rare.txt", characters(INPUT.join("moe/moe_rare.json")))
emit("moe_exception.txt", characters(INPUT.join("moe/moe_exception.json")))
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
emit("taiwan_markers.txt", sorted(TAIWAN_MARKERS))
emit("taiwan_lexicon.txt", sorted(TAIWAN_LEXICON))
emit("taiwan_particles.txt", sorted(TAIWAN_PARTICLES))
emit("taiwan_grammar.txt", sorted(TAIWAN_GRAMMAR))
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
  .glob("{moe,opencc,lexicon}/*")
  .sort
  .to_h { |path| [path.relative_path_from(INPUT).to_s, Digest::SHA256.hexdigest(path.read)] }

report = {"version" => VERSION, "inputs" => inputs, "tables" => tables.transform_values { |entry| entry["rows"] }}
SELF.join("build_tables_report.json").write("#{JSON.pretty_generate(report)}\n") if OUT == ROOT.join("lib/twfilter/data")
