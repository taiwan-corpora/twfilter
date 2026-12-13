# frozen_string_literal: true

require_relative "lib/twfilter/version"

Gem::Specification.new do |spec|
  spec.name = "twfilter"
  spec.version = TWFilter::VERSION
  spec.authors = ["Den Patin 丁丹旭"]
  spec.email = "hi@dpat.in"

  spec.summary = "Taiwanese Mandarin text filter: script inventory, orthography, regional lexicon, punctuation"
  spec.description = <<~DESCRIPTION.tr("\n", " ").strip
    Script, orthography and lexicon checks of Chinese text in pure Ruby: MOE character-chart
    tiering, OpenCC-derived simplified round-trip detection, mainland traditional orthography,
    lexical markers with collision masks, written-Cantonese characters, an erhua form list,
    literary Chinese density, and positive Taiwan evidence over lexicon, particles, institutions and the
    有 + V perfective, restricted to terms that OpenCC s2twp does not introduce and that are measurably
    more frequent in Taiwanese than in mainland text. Punctuation normalization to 教育部《重訂標點符號手冊》 and sentence
    segmentation over terminator-closer classes. Every rejection is reported as a typed finding.
    No runtime dependencies, no native extensions, deterministic output.
  DESCRIPTION

  spec.homepage = "https://github.com/taiwan-corpora/twfilter"
  spec.licenses = %w[MIT Apache-2.0 OGDL-Taiwan-1.0]
  spec.required_ruby_version = ">= 3.4"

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
