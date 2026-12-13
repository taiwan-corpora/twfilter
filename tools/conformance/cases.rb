# frozen_string_literal: true

require "json"
require "prism"
require "zlib"

require_relative "../../lib/twfilter"

ROOT = File.expand_path("../..", __dir__)
TARGET = File.join(ROOT, "python/tests/conformance/cases.jsonl.gz")
UNICODE = JSON.parse(File.read(File.join(ROOT, "python/src/twfilter/_unicode.json")))
RANDOM = Random.new(20_261_213)

POLICIES = {
  "corpus" => TWFilter::Policy.corpus,
  "publishable" => TWFilter::Policy.publishable,
  "permissive" => TWFilter::Policy.permissive,
  "custom" => TWFilter::Policy.corpus.with(
    han_range: (2..30),
    min_han_ratio: 0.5,
    max_tier: :secondary,
    allow_latin: false,
    orthography_rejects: false,
    wenyan_min_han: 4,
    wenyan_min_hits: 1,
    wenyan_max_density: 0.1,
    block_tolerance: 0.2,
    evidence_per_100: 20.0,
    evidence_dominance: 2.0
  )
}.freeze

CARRIERS = [
  "%s",
  "我們今天討論%s的問題。",
  "%s是大家都知道的事",
  "這份資料提到%s",
  "%s，%s。"
].freeze

def rows(name) = TWFilter::Tables.rows(name)

def spec_strings
  Dir[File.join(ROOT, "spec/**/*.rb")].sort.flat_map { |file|
    queue = [Prism.parse_file(file).value]
    found = []
    while (node = queue.shift)
      found << node.unescaped if node.is_a?(Prism::StringNode) && node.unescaped.valid_encoding?
      queue.concat(node.compact_child_nodes)
    end

    found
  }
end

def carried(term, carriers = CARRIERS) = carriers.map { |carrier| carrier.gsub("%s", term) }

def table_texts
  texts = []
  exceptions = TWFilter::Checks::Lexicon.exceptions
  %w[mainland_hard.tsv mainland_soft.tsv regional_hard.tsv].each do |table|
    TWFilter::Tables.columns(table).each do |mainland, taiwan, *|
      texts.concat(carried(mainland))
      texts << "#{mainland}#{taiwan}"
      texts << "這裡寫成#{taiwan}而不是#{mainland}"
      Array(exceptions[mainland]).each do |mask|
        texts.concat(carried(mask, CARRIERS.first(3)))
        texts << "#{mask}跟#{mainland}"
        texts << "#{mask}#{mask}"
      end
    end
  end

  exceptions.each { |term, masks| masks.each { |mask| texts << "我們在#{mask}看到#{term}" } }
  rows("foreign_topics.txt").each do |topic|
    texts.concat(carried(topic, CARRIERS.first(4)))
    texts << "臺北市#{topic}東路五段的捷運站出口"
    texts << "#{topic}路跟#{topic}的新聞"
    texts << "#{topic}夜市"
    texts << "#{topic}二段巷口"
  end

  TWFilter::Evidence.statistics.map(&:first).each do |term|
    texts.concat(carried(term, CARRIERS.first(3)))
    texts << "我昨天沒#{term}" if term.start_with?("有")
    texts << "你昨天有沒#{term}" if term.start_with?("有")
    texts << "#{term}#{term}#{term}"
  end

  %w[文蛤 蛤蜊 蛤？ 蛤 哦蛤 蛤A A蛤].each { |text| texts << text << "#{text}你剛剛說什麼" }
  headed = rows("erhua_headed.txt")
  rows("erhua.txt").each do |form|
    texts.concat(carried(form))
    texts << "我們#{form}"
    headed.each { |window| texts << "#{form.chop}#{window}的活動" << "#{form}#{window[1]}" }
  end

  headed.each { |window| texts.concat(carried(window, CARRIERS.first(2))) }
  markers = rows("wenyan.txt")
  markers.each do |marker|
    (1..4).each do |hits|
      [4, 8, 20, 40].each do |han|
        filler = "我們今天要去公園散步吃飯然後回家休息看書寫字聽音樂再睡覺明天早上起床上班工作" *
          2
        texts << (marker * hits) + filler[0, [han - hits, 0].max]
      end
    end
  end

  texts << markers.join * 3
  %w[cantonese.txt converted_orthography.txt variants_used_in_taiwan.txt admitted_uncharted.txt wenyan.txt]
    .each do |table|
      rows(table).each { |char| texts.concat(carried(char, CARRIERS.first(3))) << (char * 5) }
    end

  rows("simplified_only.txt").each { |char| texts << "這是#{char}字" }
  rows("moe_exception.txt").each { |char| texts.concat(carried(char, CARRIERS.first(2))) }
  texts
end

def edge_texts
  [
    "",
    " ",
    "\t\n",
    "\u{3000}",
    "\u{00A0}",
    "\0",
    "\0這是一個測試\0",
    " 這是一個測試 ",
    "這是一個測試\r\n",
    "LINE Pay 2024",
    "Taipei 101",
    "\u{20BB7}字",
    "\u{20BB7}",
    "１２３",
    "ㄅㄆㄇ",
    "〇",
    "\u{F934}師說這個政策很重要",
    "我們去意大\u{F9DD}旅行了三個星期",
    "這是cafe\u{0301}的信息系統說明",
    "葛\u{E0100}城的信息",
    "這是\u{2F800}字的信息",
    "信息\u{0301}系統",
    "e\u{0301}\u{200D}信息",
    "क\u{094D}ष信息",
    "👨\u{200D}👩信息",
    "🇹🇼🇯🇵信息系統",
    "\r\n信息",
    "각信息",
    "각信息",
    "a\u{0323}\u{0301}信息",
    "\u{0301}信息",
    "信\u{0301}息",
    "信息\u{20DD}",
    "ب\u{064E}\u{0651}信息",
    "好",
    "好" * 61,
    "好" * 41,
    "這" * 6,
    "abcdefghijklmnop 你好嗎？",
    "我們今天要去LINE公司開會討論合作",
    "这个信息很重要",
    "這個政策有沒有經過完整評估？",
    "这" * 70,
    "這個字\u{30000}不在任何字表裡面",
    "這個字\u{323B0}在擴充J區",
    "\u{2EBF0}\u{2EBF1}字",
    "⺀部首",
    "\u{16FE2}標記",
    "々的用法",
    "★你好世界",
    "你好，world 3.14「引號」",
    "email@example.com #tag under_score",
    "ㄅㄆㄇㄈˊˇˋ˙",
    "三～五天",
    "#tag @user snake_case ${var}"
  ]
end

ALPHABET = ("，。、；：？！「」『』（）〔〕【】《》〈〉──……‧—…⋯．·─～~℃°※○●–→§±×÷№‼⁉" \
  "“”‘’〝〞〟﹐﹕︰︓・･•∙〜" \
  ".,;:?!()[]{}\"'-/%&+=*\#@_<>|$^`\\" \
  " \t\n\r\v\f\u{3000}\u{00A0}\u{200B}\u{200D}\u{FEFF}\u{FE0F}\u{00AD}\u{2028}" \
  "ＡＢｚ０９＂＃＄％＆＇＊＋－．／＜＝＞＠［＼］＾＿｀｛｜｝" \
  "aZ09" \
  "我們信息的這兒事玩點臺北中國北京有沒去看蛤佢哋矣也之乎这个裏着〇饕餮" \
  "\u{20BB7}\u{F934}\u{0301}\u{0323}")
  .chars
  .freeze

def fuzz(count, length)
  Array.new(count) { Array.new(RANDOM.rand(1..length)) { ALPHABET.sample(random: RANDOM) }.join }
end

def evidence(text)
  [
    TWFilter::Evidence.count(text),
    TWFilter::Evidence.per_100(text),
    TWFilter::Evidence.hits(text),
    TWFilter::Evidence.markers(text),
    TWFilter::Evidence.count(text, dominance: 2.0),
    TWFilter::Evidence.hits(text, dominance: 1.0)
  ]
end

def report(report)
  [
    report.ok?,
    report.tier,
    report.han,
    report.evidence,
    report.findings.map { |finding| [finding.check.to_s, finding.code.to_s, finding.severity.to_s, finding.detail] }
  ]
end

def text_case(text)
  normalized, origins = TWFilter::Subject.normalize(text)
  {
    "examine" => POLICIES.transform_values { |policy| report(TWFilter.examine(text, policy: policy)) },
    "normalize" => TWFilter.normalize(text),
    "normalize_repeats" => TWFilter.normalize(text, collapse_repeats: false),
    "sentences" => TWFilter.sentences(text),
    "sentences_clauseless" => TWFilter.sentences(text, clause: false),
    "tier" => TWFilter.tier(text),
    "evidence" => evidence(text),
    "han" => [TWFilter::Han.count(text), TWFilter::Han.ratio(text), TWFilter::Han.runs(text)],
    "offenders" => [
      TWFilter::Punctuation.offenders(text, punctuation: :wide),
      TWFilter::Punctuation.offenders(text, punctuation: :strict)
    ],
    "subject" => [normalized, origins&.map { |range| [range.begin, range.end] }],
    "erhua" => TWFilter::Checks::Erhua.offender(normalized),
    "terminal" => TWFilter::Sentences.terminal?(text),
    "shaped" => [TWFilter::Sentences.shaped?(text), TWFilter::Sentences.shaped?(text, policy: POLICIES["publishable"])]
  }
end

def policy_data(policy)
  policy.to_h.transform_keys(&:to_s).transform_values { |value|
    case value
    when Range
      [value.begin, value.end.is_a?(Float) && value.end.infinite? ? nil : value.end]
    when Symbol
      value.to_s
    else
      value
    end
  }
end

def constants
  punctuation = TWFilter::Punctuation
  {
    "TAIWAN" => punctuation::TAIWAN.to_a.sort,
    "LATIN" => punctuation::LATIN.to_a.sort,
    "SPACE" => punctuation::SPACE.to_a.sort,
    "STRICT" => punctuation::STRICT.to_a.sort,
    "WIDE" => punctuation::WIDE.to_a.sort,
    "TONE_MARKS" => punctuation::TONE_MARKS.to_a.sort,
    "WIDTH" => punctuation::WIDTH.to_a,
    "BOPOMOFO" => punctuation::BOPOMOFO.map { |range| [range.begin, range.end] },
    "TERMINATORS" => TWFilter::Sentences::TERMINATORS,
    "CLAUSE" => TWFilter::Sentences::CLAUSE,
    "CLOSERS" => TWFilter::Sentences::CLOSERS,
    "NEGATED" => TWFilter::Evidence::NEGATED,
    "ISOLATED" => TWFilter::Evidence::ISOLATED,
    "DOMINANCE" => TWFilter::Evidence::DOMINANCE,
    "MIN_DOMINANCE" => TWFilter::Evidence::MIN_DOMINANCE,
    "EVIDENCE_TABLE" => TWFilter::Evidence::TABLE,
    "EVIDENCE_COLUMNS" => [
      TWFilter::Evidence::COLUMNS,
      TWFilter::Evidence::TERM,
      TWFilter::Evidence::GROUP,
      TWFilter::Evidence::INTRODUCED,
      TWFilter::Evidence::RATIO
    ],
    "TIERS" => TWFilter::TIERS.transform_keys(&:to_s),
    "DETAIL_SAMPLE" => TWFilter::DETAIL_SAMPLE,
    "SIZE" => TWFilter::Block::SIZE,
    "VERSION" => TWFilter::VERSION,
    "SCHEMA" => TWFilter::Tables::SCHEMA.transform_values(&:to_s),
    "evidence_terms" => [3.0, 2.106, 2.0, 1.0].to_h { |dominance|
      [dominance.to_s, TWFilter::Evidence.terms(dominance: dominance)]
    },
    "evidence_scanners" => TWFilter::Evidence.scanners.map { |scanner| scanner.is_a?(Regexp) ? "regexp" : scanner },
    "hard_terms" => TWFilter::Checks::Lexicon.hard_terms,
    "soft_terms" => TWFilter::Checks::Lexicon.soft_terms,
    "regional_terms" => TWFilter::Checks::Lexicon.regional_terms,
    "exceptions" => TWFilter::Checks::Lexicon.exceptions,
    "names" => TWFilter::Tables.names,
    "provenance" => TWFilter.provenance.except(:dir).transform_keys(&:to_s),
    "policies" => POLICIES.transform_values { |policy| policy_data(policy) }
  }
end

def representatives
  pick = -> (ranges, count) { ranges.flat_map { |first, last| [first, last] }.uniq.sample(count, random: RANDOM) }
  groups = UNICODE["grapheme_cluster_break"].values.map { |ranges| pick.call(ranges, 6) }
  groups << pick.call(UNICODE["extended_pictographic"], 8)
  UNICODE["indic_conjunct_break"].each_value { |ranges| groups << pick.call(ranges, 6) }
  groups << [0x4E2D, 0x20BB7, 0x61, 0x20, 0x301, 0xFE0F, 0xE0100]
  groups.flatten.uniq.map { |code| code.chr(Encoding::UTF_8) }
end

def grapheme_texts
  pool = representatives
  Array.new(4000) { Array.new(RANDOM.rand(1..8)) { pool.sample(random: RANDOM) }.join }
end

def nfc_texts
  table = UNICODE["nfc_decomposition"]
  classes = UNICODE["nfc_class"].map(&:first)
  texts = table.flat_map { |code, decomposition|
    char = code.chr(Encoding::UTF_8)
    decomposed = decomposition.pack("U*")
    [char, decomposed, "#{decomposed}#{classes.sample(random: RANDOM).chr(Encoding::UTF_8)}"]
  }
  texts += UNICODE["nfc_composition"].map { |pair, _| pair.reverse.pack("U*") }
  texts += classes.map { |code| "a#{code.chr(Encoding::UTF_8)}#{classes.sample(random: RANDOM).chr(Encoding::UTF_8)}" }
  texts += Array.new(3000) {
    Array
      .new(RANDOM.rand(1..6)) {
        [
          table.sample(random: RANDOM).first,
          classes.sample(random: RANDOM),
          0x1100 + RANDOM.rand(19),
          0x1161 + RANDOM.rand(21),
          0x11A8 + RANDOM.rand(27),
          0xAC00 + RANDOM.rand(11_172),
          0x61
        ].sample(random: RANDOM)
      }
      .pack("U*")
  }
  texts
end

def block_cases
  passing = "這是高雄的政策說明。"
  recall = "這是臺灣的政策說明。"
  plain = "今天天氣很好我們出去走走。"
  failing = "这是大陆的政策说明。"
  windows = [
    [],
    Array.new(10, passing),
    Array.new(10, failing),
    Array.new(10, plain),
    Array.new(9, passing) + [failing],
    Array.new(4, passing) + [failing] + Array.new(4, passing),
    Array.new(5, plain) + Array.new(5, passing),
    Array.new(30) { |index| [passing, plain, failing, "我昨天有去士林夜市吃鹹酥雞。"][index % 4] },
    Array.new(10, recall),
    ["我們明天要去臺", "南找朋友吃飯。"],
    ["我們明天要去臺南", "南投也很漂亮。"],
    ["我們搭捷運去行政院開會。"] + Array.new(199, plain),
    ["我們搭捷運去行政院開會。"] + Array.new(200, plain)
  ]
  windows += Array.new(40) {
    Array.new(RANDOM.rand(1..25)) {
      [passing, plain, failing, recall, "我們今天有去行政院"].sample(random: RANDOM)
    }
  }
  windows.flat_map { |window|
    POLICIES.map { |name, policy|
      {
        "case" => "block",
        "input" => [name, window],
        "output" => [
          TWFilter::Block.judge(window, policy: policy),
          TWFilter::Block.each_kept(window, size: 5, policy: policy).to_a
        ]
      }
    }
  }
end

def format_cases
  values = (1..200).flat_map { |denominator| (0..denominator).map { |numerator| numerator.fdiv(denominator) } }.uniq
  values += values.map { |value| value * 100 }
  values += Array.new(5_000) { RANDOM.rand * (10 ** RANDOM.rand(-6..12)) }
  values += (-323..308)
    .flat_map { |exponent|
      [1.0, 1.5, 2.5, 4.999999999999999, 9.999999999999998].map { |mantissa| "#{mantissa}e#{exponent}".to_f }
    }
    .select { |value| value.finite? && value.positive? }
  values += [5e-324, 2.225073858507201e-308, Float::MAX, 2.0 ** 53, 2.0 ** 53 + 2, 2.0 ** 63, 2.0 ** 64]
  [0, 1, 2, 3].map { |precision|
    {
      "case" => "format",
      "input" => [precision, values],
      "output" => values.map { |value| format("%.#{precision}f", value) }
    }
  }
end

def records
  texts = (spec_strings + edge_texts + table_texts + fuzz(3000, 24) + fuzz(300, 200)).uniq
  charted = %w[moe_common.txt moe_secondary.txt moe_rare.txt moe_exception.txt admitted_uncharted.txt]
    .flat_map { |name| rows(name) }
  charted += charted.map { |char| char.unicode_normalize(:nfc) }
  charted = charted.uniq
  lexicon = TWFilter::Checks::Lexicon
  [{"case" => "constants", "input" => nil, "output" => constants}] +
    texts.map { |text| {"case" => "text", "input" => text, "output" => text_case(text)} } +
    [
      {
        "case" => "tiers",
        "input" => charted,
        "output" => charted.map { |char| [TWFilter.tier(char), TWFilter::Checks::Script.tier(char)] }
      }
    ] +
    [
      {
        "case" => "taiwan_form",
        "input" => lexicon.hard_terms.keys + lexicon.soft_terms.keys + lexicon.regional_terms.keys + ["不存在"],
        "output" => (lexicon.hard_terms.keys + lexicon.soft_terms.keys + lexicon.regional_terms.keys + ["不存在"])
          .map { |term| lexicon.taiwan_form(term) }
      }
    ] +
    nfc_texts.uniq.map { |text|
      {"case" => "nfc", "input" => text, "output" => [text.unicode_normalize(:nfc), text.unicode_normalized?(:nfc)]}
    } +
    grapheme_texts.uniq.map { |text| {"case" => "graphemes", "input" => text, "output" => text.grapheme_clusters} } +
    block_cases +
    format_cases
end

content = records.map { |record| "#{JSON.generate(record)}\n" }.join

if ARGV.include?("--check")
  current = File.exist?(TARGET) ? Zlib::GzipReader.open(TARGET) { |gzip| gzip.read.force_encoding(Encoding::UTF_8) } : ""
  abort("#{TARGET} is stale; run ruby tools/conformance/cases.rb") unless current == content
  puts("#{TARGET} is current (#{content.lines.count} cases)")
else
  File.open(TARGET, "wb") do |file|
    gzip = Zlib::GzipWriter.new(file, Zlib::BEST_COMPRESSION)
    gzip.mtime = 1
    gzip.write(content)
    gzip.close
  end

  puts("wrote #{TARGET}: #{content.lines.count} cases, #{content.bytesize} bytes before compression")
end
