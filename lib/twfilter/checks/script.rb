# frozen_string_literal: true

module TWFilter
  module Checks
    module Script
      NAME = :script
      TIER_FILES = {
        TIERS.fetch(:common) => "moe_common.txt",
        TIERS.fetch(:secondary) => "moe_secondary.txt",
        TIERS.fetch(:rare) => "moe_rare.txt"
      }.freeze

      class << self
        def call(subject)
          findings = []

          simplified = subject.han_chars.select { |char| simplified_only.include?(char) }.uniq
          findings << finding(:simplified, subject.quote(simplified)) if simplified.any?

          converted = subject.han_chars.select { |char| converted_orthography.include?(char) }.uniq
          if converted.any?
            severity = subject.policy.orthography_rejects ? :reject : :mark
            findings << finding(:converted_orthography, subject.quote(converted), severity)
          end

          unlisted = subject.han_chars.reject { |char| tiers.key?(char) }.uniq
          findings << finding(:unlisted, subject.quote(unlisted)) if unlisted.any?

          limit = subject.policy.tier_limit
          above = subject.han_chars.select { |char| (tiers[char] || 0) > limit }.uniq
          findings << finding(:above_tier, subject.quote(above)) if above.any?

          findings
        end

        def tier(char) = tiers[char]

        def tier_of(text)
          levels = text.each_char.filter_map { |char| tiers[char] if Han.char?(char) }
          return nil if levels.length < text.each_char.count { |char| Han.char?(char) }

          levels.max || TIERS.fetch(:common)
        end

        def tiers
          @tiers ||= TIER_FILES
            .flat_map { |level, file| Tables.rows(file).map { |char| [char, level] } }
            .reverse
            .to_h
            .merge(Tables.rows("moe_exception.txt").to_h { |char| [char, TIERS.fetch(:common)] })
            .merge(Tables.rows("admitted_uncharted.txt").to_h { |char| [char, TIERS.fetch(:common)] })
            .freeze
        end

        def reset! = @tiers = nil

        def simplified_only = Tables.set("simplified_only.txt")

        def converted_orthography = Tables.set("converted_orthography.txt")

        private

        def finding(code, detail, severity = :reject) = Finding.new(
          check: NAME,
          code: code,
          severity: severity,
          detail: detail
        )
      end
    end
  end
end
