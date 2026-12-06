# frozen_string_literal: true

module TWFilter
  module Evidence
    # 沒有 V and 有沒有 V are pan-Mandarin negation and A-not-A, not the Southern Min substrate
    # perfective. One lookbehind covers both: in 有沒有看 the 有看 match is also preceded by 沒.
    NEGATED = "沒"
    # 蛤 is also the clam in 文蛤 and 蛤蜊; as a particle it stands apart from any Han neighbour.
    ISOLATED = %w[蛤].freeze

    class << self
      def count(text) = scanners.sum { |scanner| text.scan(scanner).length }

      def per_100(text)
        han = Han.count(text)
        han.zero? ? 0.0 : count(text) * 100.0 / han
      end

      def hits(text) = terms.zip(scanners).filter_map { |term, scanner| term if found?(text, scanner) }

      def markers(text) = Tables.rows("taiwan_markers.txt").select { |term| text.include?(term) }

      def reset! = @terms = @scanners = nil

      def terms
        @terms ||= (Tables.rows("taiwan_lexicon.txt") +
          Tables.rows("taiwan_particles.txt") +
          Tables.rows("taiwan_markers.txt") +
          Tables.rows("taiwan_grammar.txt"))
          .uniq
          .freeze
      end

      # A plain string scans faster than an equivalent regexp; only 有-initial and isolated terms need one.
      def scanners
        @scanners ||= terms
          .map { |term|
            if term.start_with?("有")
              /(?<!#{NEGATED})#{Regexp.escape(term)}/
            elsif ISOLATED.include?(term)
              /(?<!\p{Han})#{Regexp.escape(term)}(?!\p{Han})/
            else
              term
            end
          }
          .freeze
      end

      private

      def found?(text, scanner) = scanner.is_a?(Regexp) ? scanner.match?(text) : text.include?(scanner)
    end
  end
end
