# frozen_string_literal: true

require "json"
require "unicode_normalize/normalize"

ROOT = File.expand_path("../..", __dir__)
TARGET = File.join(ROOT, "python/src/twfilter/_unicode.json")

GRAPHEME_CLUSTER_BREAK = %w[CR LF Control Extend ZWJ Regional_Indicator Prepend SpacingMark L V T LV LVT].freeze
INDIC_CONJUNCT_BREAK = %w[Linker Consonant Extend].freeze

def code_points = (0..0x10FFFF).lazy.reject { |code| (0xD800..0xDFFF).cover?(code) }

def ranges(codes)
  codes.each_with_object([]) do |code, result|
    if result.any? && result.last[1] == code - 1
      result.last[1] = code
    else
      result << [code, code]
    end
  end
end

def matching(pattern) = ranges(code_points.select { |code| code.chr(Encoding::UTF_8).match?(pattern) })

def python_pattern(source)
  raise "unexpected ASCII whitespace in the NFC pattern" if source.match?(/[ \t\n\v\f\r]/)

  source
    .each_char
    .map { |char|
      code = char.ord
      if code < 0x80
        char
      elsif code <= 0xFFFF
        format("\\u%04X", code)
      else
        format("\\U%08X", code)
      end
    }
    .join
end

normalization = UnicodeNormalize
data = {
  "ruby" => RUBY_VERSION[/\A\d+\.\d+/],
  "unicode" => RbConfig::CONFIG.fetch("UNICODE_VERSION"),
  "han" => matching(/\p{Han}/),
  "unassigned" => matching(/\p{Cn}/),
  "space" => code_points.select { |code| code.chr(Encoding::UTF_8).match?(/\s/) }.to_a,
  "lstrip" => code_points.select { |code| "#{code.chr(Encoding::UTF_8)}x".lstrip == "x" }.to_a,
  "rstrip" => code_points.select { |code| "x#{code.chr(Encoding::UTF_8)}".rstrip == "x" }.to_a,
  "grapheme_cluster_break" => GRAPHEME_CLUSTER_BREAK.to_h { |value|
    [value, matching(Regexp.new("\\p{Grapheme_Cluster_Break=#{value}}"))]
  },
  "extended_pictographic" => matching(/\p{Extended_Pictographic}/),
  "indic_conjunct_break" => INDIC_CONJUNCT_BREAK.to_h { |value| [value, matching(Regexp.new("\\p{InCB=#{value}}"))] },
  "nfc_class" => normalization::CLASS_TABLE.map { |char, value| [char.ord, value] }.sort,
  "nfc_decomposition" => normalization::DECOMPOSITION_TABLE.map { |char, value| [char.ord, value.codepoints] }.sort,
  "nfc_composition" => normalization::COMPOSITION_TABLE.map { |pair, value| [pair.codepoints, value.ord] }.sort,
  "nfc_pattern" => python_pattern(normalization::REGEXP_C_STRING)
}

content = "{\n#{data.map { |key, value| "#{JSON.generate(key)}: #{JSON.generate(value)}" }.join(",\n")}\n}\n"

if ARGV.include?("--check")
  current = File.exist?(TARGET) ? File.read(TARGET) : ""
  abort("#{TARGET} is stale; run ruby tools/conformance/unicode_data.rb") unless current == content
  puts("#{TARGET} is current")
else
  File.write(TARGET, content)
  puts("wrote #{TARGET}")
end
