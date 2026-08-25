# frozen_string_literal: true

require_relative "lib/twfilter/version"

Gem::Specification.new do |spec|
  spec.name = "twfilter"
  spec.version = TWFilter::VERSION
  spec.authors = ["Den Patin"]
  spec.email = "hi@dpat.in"

  spec.summary = "Taiwanese Mandarin text filter: script inventory, orthography, lexical origin, punctuation"
  spec.description = <<~DESCRIPTION.tr("\n", " ").strip
    Provenance analysis of Chinese text in pure Ruby: MOE character-chart tiering, OpenCC-derived
    simplified round-trip detection, mainland traditional orthography, corpus-verified lexical
    origin markers graded by attestation ratio, Cantonese particles, erhua windowing, literary
    Chinese density, and positive Taiwan evidence over lexicon, particles, institutions and the
    有 + V perfective. Punctuation normalization to 教育部《重訂標點符號手冊》 and sentence
    segmentation over terminator-closer classes. Every rejection is reported as a typed finding.
    No dependencies, no native extensions, deterministic output.
  DESCRIPTION

  spec.homepage = "https://github.com/taiwan-corpora/twfilter"
  spec.license = "MIT"
  spec.required_ruby_version = ">= 3.2"

  spec.files = Dir["lib/**/*.rb"] + Dir["lib/twfilter/data/*"] + Dir["sig/**/*.rbs"] +
    %w[README.md CHANGELOG.md LICENSE NOTICES.md licenses/APACHE-2.0.txt]
  spec.require_paths = ["lib"]

  spec.add_development_dependency "rake", "~> 13.4"
  spec.add_development_dependency "rbs", "~> 4.1"
  spec.add_development_dependency "rspec", "~> 3.13"

  spec.metadata = {
    "source_code_uri" => spec.homepage,
    "changelog_uri" => "#{spec.homepage}/blob/main/CHANGELOG.md",
    "bug_tracker_uri" => "#{spec.homepage}/issues",
    "documentation_uri" => "https://huggingface.co/datasets/taiwan-corpora/twfilter-tables",
    "rubygems_mfa_required" => "true"
  }
end
