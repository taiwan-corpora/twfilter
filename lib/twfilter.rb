# frozen_string_literal: true

require "set"

require_relative "twfilter/version"
require_relative "twfilter/errors"
require_relative "twfilter/han"
require_relative "twfilter/tables"
require_relative "twfilter/punctuation"
require_relative "twfilter/policy"
require_relative "twfilter/finding"
require_relative "twfilter/subject"
require_relative "twfilter/sentences"
require_relative "twfilter/evidence"
require_relative "twfilter/checks/shape"
require_relative "twfilter/checks/script"
require_relative "twfilter/checks/lexicon"
require_relative "twfilter/checks/erhua"
require_relative "twfilter/checks/wenyan"
require_relative "twfilter/block"

module TWFilter
  CHECKS = [Checks::Shape, Checks::Script, Checks::Lexicon, Checks::Erhua, Checks::Wenyan].freeze

  class << self
    def examine(text, policy: Policy.corpus, checks: CHECKS)
      subject = Subject.new(text, policy: policy)
      findings = checks.flat_map { |check| check.call(subject) }

      Report.new(
        text: subject.source,
        findings: findings.freeze,
        tier: Checks::Script.tier_of(subject.text),
        han: subject.han,
        evidence: Evidence.count(subject.text, dominance: policy.evidence_dominance)
      )
    end

    def keep?(text, policy: Policy.corpus) = examine(text, policy: policy).ok?

    def normalize(text, **options) = Punctuation.normalize(text, **options)

    def sentences(text, **options) = Sentences.split(text, **options)

    def tier(text) = Checks::Script.tier_of(Subject.normalize(text.to_s).first)

    def provenance = Tables.provenance

    def reset!
      Tables.reset!
      Evidence.reset!
      Checks::Script.reset!
      Checks::Lexicon.reset!
      Checks::Erhua.reset!
      self
    end
  end
end
