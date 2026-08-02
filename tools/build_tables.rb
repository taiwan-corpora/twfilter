#!/usr/bin/env ruby
# frozen_string_literal: true

require "digest"
require "etc"
require "json"
require "pathname"
require "set"

SELF = Pathname(__dir__)
OUT = SELF.parent.join("lib/twfilter/data")
APP = Pathname(ENV.fetch("TAIWANCARDS_DIR", "/Users/denpatin/Repos/taiwancards/taiwancards"))
INPUT = Pathname(ENV.fetch("TWFILTER_INPUT_DIR", SELF.join("input").to_s))

REFERENCE = %w[moj_law ntpc_press moe_concised ly_gov naer_tbcl common_voice ptt_gossip vocus_prose tte_news].freeze
MIN_DOMINANCE = 20
MIN_ATTESTATION = 3

def read_json(path) = JSON.parse(Pathname(path).read)

def characters(path)
  rows = read_json(path)
  usable, dropped = rows.partition { |row| row.length == 1 && row.match?(/\p{Han}/) }
  warn("  #{Pathname(path).basename}: dropped #{dropped.length} unassigned code points") if dropped.any?
  usable
end

def emit(name, rows)
  OUT.join(name).write("#{rows.join("\n")}\n")
  warn(format("  %-30s %6d rows", name, rows.length))
end

def reference_text
  @reference_text ||= REFERENCE
    .filter_map { |slug|
      path = APP.join("data/corpora/sentences/#{slug}.json")
      path.exist? ? read_json(path).grep(String).join("\n") : nil
    }
    .join("\n")
end

def counts(terms)
  workers = [Etc.nprocessors, terms.length].min
  return terms.to_h { |term| [term, reference_text.scan(term).length] } if workers < 2

  terms
    .each_slice((terms.length / workers.to_f).ceil)
    .map { |slice|
      reader, writer = IO.pipe
      pid = fork do
        reader.close
        writer.write(Marshal.dump(slice.to_h { |term| [term, reference_text.scan(term).length] }))
        writer.close
        exit!(0)
      end

      writer.close
      [pid, reader]
    }
    .map { |pid, reader|
      payload = reader.read.tap { reader.close }
      Process.wait(pid)
      Marshal.load(payload)
    }
    .reduce(:merge)
end

def alternatives(taiwan) = taiwan.split(%r{[/／、]}).map(&:strip).reject(&:empty?)

def overrides
  @overrides ||= INPUT
    .join("mainland_seed.tsv")
    .each_line
    .filter_map { |line| line.chomp.split("\t") }
    .to_h { |mainland, _, band| [mainland, band&.strip] }
    .compact
    .reject { |_, band| band.empty? }
    .transform_values(&:to_sym)
    .freeze
end

def seeds
  INPUT.join("mainland_seed.tsv").each_line.to_h { |line| line.chomp.split("\t").first(2) }
end

def band(pair, tally)
  mainland, taiwan = pair
  return overrides.fetch(mainland) if overrides.key?(mainland)
  return :rejected if mainland.empty? || alternatives(taiwan).include?(mainland)

  here = tally.fetch(mainland)
  there = alternatives(taiwan).sum { |form| tally.fetch(form, 0) }

  return :rejected if there.zero?
  return :hard if here.zero? && there >= MIN_ATTESTATION
  return :soft if there >= [here * MIN_DOMINANCE, MIN_ATTESTATION].max

  :rejected
end

VARIANTS_USED_IN_TAIWAN = "秘群床峰粽庄晒痴霉虱灶恒昵肴羡痒洒疱".chars.to_set

def opencc_table(name)
  APP.join("dict_and_corpora/corpora/opencc/#{name}").each_line.with_object({}) do |line, table|
    parts = line.split
    table[parts.first] = parts.drop(1) if parts.length >= 2
  end
end

def simplified_only
  source = opencc_table("STCharacters.txt")
  target = opencc_table("TSCharacters.txt").keys.to_set
  target.merge(source.each_value.to_a.flatten)
  source.keys.reject { |char| target.include?(char) }.to_set - VARIANTS_USED_IN_TAIWAN
end

warn("character tables")
emit("moe_common.txt", characters(APP.join("data/huayu/moe4808.json")))
emit("moe_secondary.txt", characters(APP.join("data/huayu/moe_next6343.json")))
emit("moe_rare.txt", characters(APP.join("data/huayu/moe_rare.json")))
emit("moe_exception.txt", characters(APP.join("data/huayu/moe_exception.json")))
emit("simplified_only.txt", simplified_only.to_a.sort)
emit("variants_used_in_taiwan.txt", VARIANTS_USED_IN_TAIWAN.to_a.sort)
emit("converted_orthography.txt", "裏着衞爲説麽綫峯牀墻眞啓衆産囯覈麪".chars.uniq.sort)
emit("cantonese.txt", "嘅佢咗喺冇睇嗰乜哋嘢啲攞諗掂唔咁俾嚟啱".chars.sort)
emit("wenyan.txt", "矣哉汝吾".chars.sort)

FOREIGN_NAME_CANDIDATES = {
  "意大利" => "義大利",
  "悉尼" => "雪梨",
  "新西蘭" => "紐西蘭",
  "老撾" => "寮國",
  "沙特" => "沙烏地",
  "奧巴馬" => "歐巴馬",
  "布什" => "布希",
  "戛納" => "坎城",
  "馬爾代夫" => "馬爾地夫",
  "尼日利亞" => "奈及利亞",
  "特朗普" => "川普",
  "希拉里" => "希拉蕊",
  "克林頓" => "柯林頓",
  "里根" => "雷根",
  "普京" => "普丁",
  "貝克漢姆" => "貝克漢",
  "澳大利亞" => "澳洲",
  "朝鮮" => "北韓",
  "首爾" => "首爾"
}.freeze

PRC_REALIA_CANDIDATES = %w[
  北京
  上海
  廣州
  深圳
  重慶
  天津
  成都
  武漢
  杭州
  南京
  西安
  瀋陽
  哈爾濱
  蘇州
  青島
  大連
  廈門
  長沙
  鄭州
  昆明
  貴陽
  蘭州
  烏魯木齊
  呼和浩特
  石家莊
  濟南
  合肥
  南昌
  南寧
  太原
  福州
  銀川
  西寧
  拉薩
  中華人民共和國
  中國大陸
  中共
  共產黨
  人民幣
  國務院
  全國人大
  政協
  新華社
  人民日報
  中央電視台
  央視
  微信
  支付寶
  淘寶
  京東
  抖音
  微博
  春運
  城管
  居委會
  省委
  市委書記
  解放軍
  武警
  一帶一路
  兩會
  十四五
  小康社會
  供給側
  雙減
  內卷
  躺平
  街道辦
  派出所
  公安局
  國家主席
]
  .freeze

warn("lexical tables — verified against #{REFERENCE.length} native sources, #{reference_text.length} characters")

verdicts = read_json(INPUT.join("twphrases_verdict.json")).to_h { |row| [row["mainland"], row["taiwan"]] }
seed = read_json(INPUT.join("verified_mainland_markers.json")).to_h { |row| [row["mainland"], row["taiwan"]] }
pairs = verdicts.merge(seed).merge(FOREIGN_NAME_CANDIDATES).merge(seeds)

tally = counts((pairs.keys + pairs.values.flat_map { |taiwan| alternatives(taiwan) } + PRC_REALIA_CANDIDATES).uniq)
graded = pairs.group_by { |pair| band(pair, tally) }

%i[hard soft].each do |grade|
  emit(
    "mainland_#{grade}.tsv",
    graded
      .fetch(grade, [])
      .map { |mainland, taiwan|
        [mainland, taiwan, tally.fetch(mainland), alternatives(taiwan).sum { |f| tally.fetch(f, 0) }]
      }
      .sort_by { |_, _, _, there| -there }
      .map { |row| row.join("\t") }
  )
end

realia, realia_rejected = PRC_REALIA_CANDIDATES.partition { |term| tally.fetch(term).zero? }
emit("prc_topics.txt", realia.sort)

emit(
  "mainland_exceptions.tsv",
  {
    "視頻" => %w[電視頻道 電視頻率 影視頻道],
    "音頻" => %w[影音頻道 錄音頻率],
    "手機號" => %w[手機號碼],
    "網絡" => %w[犯罪網絡 神經網絡 組織網絡 通訊網絡 走私網絡 情報網絡],
    "信息" => %w[可信息 通信息],
    "水平" => %w[水平面 水平線 水平儀 水平位移 水平方向 水平能見度],
    "程序" => %w[議事程序 訴訟程序 行政程序 程序正義 法定程序 程序法 程序委員會],
    "地鐵" => %w[地鐵路],
    "運行" => %w[營運行為 運行李],
    "在線" => %w[在線上],
    "集成" => %w[集成大典],
    "打車" => %w[打車票]
  }.map { |term, allowed| [term, *allowed].join("\t") }
)

emit(
  "taiwan_markers.txt",
  %w[
    臺灣
    台灣
    中華民國
    民國
    新臺幣
    新台幣
    行政院
    立法院
    監察院
    考試院
    司法院
    總統府
    國防部
    捷運
    悠遊卡
    便利商店
    統一發票
    健保
    勞保
    戶政
    里長
    鄉鎮市
    縣市政府
    直轄市
    教育部
    內政部
    衛福部
    陸委會
    僑委會
    文化部
    經濟部
    交通部
    農委會
    環保署
    金管會
    國小
    國中
    高職
    指考
    學測
    統測
    會考
    技專校院
    臺北
    台北
    新北
    桃園
    臺中
    台中
    臺南
    台南
    高雄
    基隆
    新竹
    嘉義
    宜蘭
    花蓮
    臺東
    台東
    屏東
    南投
    雲林
    彰化
    苗栗
    澎湖
    金門
    馬祖
  ]
    .uniq
    .sort
)

emit(
  "taiwan_lexicon.txt",
  %w[
    資訊
    品質
    影片
    視訊
    螢幕
    網路
    計程車
    公車
    捷運
    便當
    機車
    腳踏車
    鳳梨
    番茄
    馬鈴薯
    義大利
    紐西蘭
    雪梨
    寮國
    影印
    錄影
    宵夜
    軟體
    硬體
    硬碟
    光碟
    列印
    滑鼠
    行動電話
    貓熊
    網際網路
    隨身碟
    冷氣
    泡麵
    簡訊
    部落格
    雷射
    伺服器
    記憶體
    資料庫
    身分證
    幼稚園
    水準
    專案
    管道
    程式
    早安
    晚安
    叫車
    寬頻
    桌上型電腦
    筆記型電腦
    智慧型手機
    摩托車
    夜市
    珍珠奶茶
    滷肉飯
    鹹酥雞
    蚵仔煎
    小籠包
    牛肉麵
    高鐵
    台鐵
    郵局
    超商
  ]
    .uniq
    .sort
)

emit("taiwan_particles.txt", %w[喔 啦 耶 齁 蛤 欸 咧 嘛 唷 喲 囉 嘿].sort)

emit(
  "taiwan_grammar.txt",
  %w[
    有沒有
    沒有沒
    有去
    有來
    有看
    有吃
    有說
    有做
    有買
    有給
    有想
    有聽
    有拿
    有寫
    有帶
    有用
    有玩
    有到
    有過
    有在
    會不會
    要不要
    好不好
    對不對
    是不是
    可不可以
    行不行
    能不能
    知不知道
    很會
    超級
    好好吃
    好好玩
    就醬
    這樣子
  ]
    .uniq
    .sort
)

emit(
  "erhua_headed.txt",
  %w[兒子 兒女 兒孫 兒媳 兒童 兒歌 兒戲 兒時 兒科 兒麻 兒福 兒少 兒茶 兒臂].sort
)

emit(
  "erhua_tailed.txt",
  %w[
    女兒
    嬰兒
    幼兒
    胎兒
    孤兒
    棄兒
    育兒
    托兒
    健兒
    男兒
    孩兒
    寵兒
    少兒
    生兒
    小兒
    產兒
    侄兒
    姪兒
    乾兒
    義兒
    遺兒
    病兒
    患兒
    那兒
    這兒
    哪兒
    味兒
    頭兒
    當兒
    特兒
    嬌兒
    愛兒
    稚兒
    雛兒
    鳥兒
    花兒
  ]
    .uniq
    .sort
)

VERSION = SELF.parent.join("lib/twfilter/version.rb").read[/VERSION = "([^"]+)"/, 1]
MANIFEST = "MANIFEST.json"

tables = OUT
  .children
  .map { |path| path.basename.to_s }
  .reject { |name| name == MANIFEST }
  .sort
  .to_h { |name|
    [name, {"rows" => OUT.join(name).each_line.count, "sha256" => Digest::SHA256.hexdigest(OUT.join(name).read)}]
  }

OUT.join(MANIFEST).write("#{JSON.pretty_generate({"version" => VERSION, "tables" => tables})}\n")
warn(format("  %-30s %6d tables", MANIFEST, tables.length))

report = {
  "reference_sources" => REFERENCE,
  "reference_characters" => reference_text.length,
  "min_dominance" => MIN_DOMINANCE,
  "pairs_examined" => pairs.length,
  "mainland_hard" => graded.fetch(:hard, []).length,
  "mainland_soft" => graded.fetch(:soft, []).length,
  "mainland_rejected" => graded.fetch(:rejected, []).length,
  "prc_topics_kept" => realia.length,
  "prc_topics_rejected" => realia_rejected.sort
}
SELF.join("build_tables_report.json").write("#{JSON.pretty_generate(report)}\n")
warn(JSON.pretty_generate(report))
