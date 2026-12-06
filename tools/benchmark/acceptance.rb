# frozen_string_literal: true

require "json"

PROVENANCE = %w[
  simplified
  converted_orthography
  unlisted
  mainland
  mainland_soft
  cantonese
  regional
  erhua
  literary_density
]
  .freeze
POLICIES = %w[corpus publishable].freeze
Z = 1.959964

def wilson(accepted, total)
  p = accepted.fdiv(total)
  denominator = 1 + Z * Z / total
  centre = (p + Z * Z / (2 * total)) / denominator
  half = Z * Math.sqrt(p * (1 - p) / total + Z * Z / (4 * total * total)) / denominator
  {
    "rate" => p.round(4),
    "low" => (centre - half).round(4),
    "high" => (centre + half).round(4),
    "accepted" => accepted,
    "n" => total
  }
end

def provenance_ok?(verdict) = verdict["rejects"].none? { |_, code, _| PROVENANCE.include?(code) }

def groups(row)
  names = ["#{row["label"]}/#{row["variant"]}", "#{row["label"]}/ALL"]
  return names unless row.key?("cantonese_heuristic")

  names << "#{row["label"]}/#{row["cantonese_heuristic"] ? "cantonese" : "no_cantonese"}"
end

def summarize(path)
  rows = File.foreach(path).map { |line| JSON.parse(line) }
  acceptance = Hash.new { |hash, key| hash[key] = [] }
  rows.each { |row| groups(row).each { |group| acceptance[[row["part"], group]] << row } }

  table = acceptance.sort.map do |(part, group), members|
    cells = POLICIES.flat_map do |policy|
      full = members.count { |row| row["gem"][policy]["ok"] }
      provenance = members.count { |row| provenance_ok?(row["gem"][policy]) }
      [["#{policy}_full", wilson(full, members.length)], ["#{policy}_provenance", wilson(provenance, members.length)]]
    end

    {"part" => part, "group" => group}.merge(cells.to_h)
  end

  native = rows.select { |row| row["label"] == "tw_native" }
  codes = POLICIES.to_h do |policy|
    counts = Hash.new(0)
    native.each do |row|
      row["gem"][policy]["rejects"].map { |_, code, _| code }.uniq.each { |code|
        counts[code] += 1 if PROVENANCE.include?(code)
      }
    end

    [policy, counts.sort_by { |code, count| [-count, code] }.to_h]
  end

  {
    "file" => File.basename(path),
    "native_sentences" => native.length,
    "acceptance" => table,
    "native_provenance_rejections" => codes
  }
end

abort("usage: ruby acceptance.rb ROWS.jsonl [ROWS.jsonl ...]") if ARGV.empty?
puts(JSON.pretty_generate(ARGV.map { |path| summarize(path) }))
