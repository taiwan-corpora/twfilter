# frozen_string_literal: true

require "json"

require_relative "../../lib/twfilter"

POLICIES = {
  "corpus" => TWFilter::Policy.corpus,
  "publishable" => TWFilter::Policy.publishable,
  "permissive" => TWFilter::Policy.permissive
}.freeze

BLOCK_POLICIES = {
  "corpus" => TWFilter::Policy.corpus,
  "tolerant" => TWFilter::Policy.corpus.with(block_tolerance: 0.1),
  "recall" => TWFilter::Policy.corpus.with(evidence_dominance: 2.0)
}.freeze

def report(report)
  {
    "text" => report.text,
    "ok" => report.ok?,
    "tier" => report.tier,
    "han" => report.han,
    "evidence" => report.evidence,
    "findings" => report.findings.map { |finding|
      [finding.check.to_s, finding.code.to_s, finding.severity.to_s, finding.detail]
    }
  }
end

def row(text)
  record = {
    "normalize" => TWFilter.normalize(text),
    "sentences" => TWFilter.sentences(text),
    "tier" => TWFilter.tier(text)
  }
  POLICIES.each { |name, policy| record[name] = report(TWFilter.examine(text, policy: policy)) }
  record["normalized"] = report(TWFilter.examine(record["normalize"]))
  record
end

def blocks(input, output)
  windows = Hash.new { |hash, key| hash[key] = [] }
  counts = Hash.new(0)
  emit = lambda do |source|
    record = {"source" => source, "window" => counts[source]}
    BLOCK_POLICIES.each { |name, policy| record[name] = TWFilter::Block.judge(windows[source], policy: policy) }
    output.puts(JSON.generate(record))
    counts[source] += 1
    windows[source] = []
  end

  input.each_line do |line|
    data = JSON.parse(line)
    source = data.fetch("source")
    windows[source] << data.fetch("text")
    emit.call(source) if windows[source].length == TWFilter::Block::SIZE
  end

  windows.each_key.to_a.each { |source| emit.call(source) if windows[source].any? }
end

mode, input_path, output_path = ARGV
abort("usage: ruby tools/conformance/dump.rb rows|blocks|provenance INPUT OUTPUT") if mode.nil?

File.open(output_path || "/dev/stdout", "w") do |output|
  case mode
  when "rows"
    File.foreach(input_path) { |line| output.puts(JSON.generate(row(JSON.parse(line).fetch("text")))) }
  when "blocks"
    File.open(input_path) { |input| blocks(input, output) }
  when "provenance"
    output.puts(JSON.generate(TWFilter.provenance.transform_keys(&:to_s)))
  else
    abort("unknown mode #{mode}")
  end
end
