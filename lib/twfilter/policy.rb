# frozen_string_literal: true

module TWFilter
  # 教育部 chart indices, ordered by decreasing frequency of use.
  TIERS = {common: 0, secondary: 1, rare: 2}.freeze

  Policy = Data.define(
    :han_range,
    :min_han_ratio,
    :max_tier,
    :allow_latin,
    :orthography_rejects,
    :foreign_topics_reject,
    :punctuation,
    :soft_lexicon_rejects,
    :wenyan_min_han,
    :wenyan_min_hits,
    :wenyan_max_density,
    :block_tolerance,
    :evidence_per_100
  ) do
    # Defaults impose no shape constraint. Literary-Chinese density fires only above 8 Han
    # characters and 2 particle hits, since the ratio is unstable on shorter spans; 0.05 is
    # the observed ceiling for modern prose quoting classical text. Block tolerance 0.0
    # rejects a window on one failing member; 1.0 evidence per 100 sentences is the floor
    # below which a window carries no Taiwan-specific signal.
    def initialize(
      han_range: (1..Float::INFINITY),
      min_han_ratio: 0.0,
      max_tier: :rare,
      allow_latin: true,
      orthography_rejects: true,
      foreign_topics_reject: false,
      punctuation: :wide,
      soft_lexicon_rejects: false,
      wenyan_min_han: 8,
      wenyan_min_hits: 2,
      wenyan_max_density: 0.05,
      block_tolerance: 0.0,
      evidence_per_100: 1.0
    )
      super
    end

    def tier_limit = TIERS.fetch(max_tier)

    class << self
      # 6..60 Han characters spans a usable sentence; 0.65 Han excludes list and table
      # fragments while admitting embedded Latin and numerals.
      def corpus = new(han_range: (6..60), min_han_ratio: 0.65)

      # Tighter bounds for material shown to learners: 40 Han is a readable card, 0.70
      # suppresses code-mixed text, and the 常用 chart is the pedagogical inventory.
      def publishable
        new(
          han_range: (6..40),
          min_han_ratio: 0.70,
          max_tier: :common,
          soft_lexicon_rejects: true,
          punctuation: :strict,
          foreign_topics_reject: true
        )
      end

      def permissive = new
    end
  end
end
