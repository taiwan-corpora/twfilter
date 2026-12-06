# frozen_string_literal: true

require "json"

lib = ENV.fetch("TWFILTER_LIB", File.expand_path("../../lib", __dir__))
$LOAD_PATH.unshift(lib)
require "twfilter"

input, output = ARGV
abort("usage: ruby run_gem.rb INPUT.jsonl OUTPUT.jsonl") if output.nil?

policies = {"corpus" => TWFilter::Policy.corpus, "publishable" => TWFilter::Policy.publishable}

File.open(output, "w") do |out|
  File.foreach(input) do |line|
    row = JSON.parse(line)
    verdicts = policies.transform_values do |policy|
      report = TWFilter.examine(row.fetch("text"), policy: policy)
      {
        "ok" => report.ok?,
        "rejects" => report.rejects.map { |finding| [finding.check.to_s, finding.code.to_s, finding.detail] }
      }
    end

    out.puts(
      JSON.generate(row.slice("label", "source", "variant", "part", "cantonese_heuristic").merge("gem" => verdicts))
    )
  end
end

warn(JSON.generate(TWFilter.provenance))
