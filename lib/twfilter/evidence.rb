# frozen_string_literal: true

module TWFilter
  module Evidence
    TABLE = "taiwan_evidence.tsv"
    # A term counts when OpenCC s2twp does not introduce it and it is at least this many times
    # more frequent in Taiwanese text than its simplified form in mainland text.
    DOMINANCE = 3.0
    MIN_DOMINANCE = 1.0
    COLUMNS = 12
    TERM = 0
    GROUP = 1
    INTRODUCED = 10
    RATIO = 11
    # 沒有 V and 有沒有 V are pan-Mandarin negation and A-not-A, not the Southern Min substrate
    # perfective. One lookbehind covers both: in 有沒有看 the 有看 match is also preceded by 沒.
    NEGATED = "沒"
    # 蛤 is also the clam in 文蛤 and 蛤蜊; as a particle it stands apart from any Han neighbor.
    ISOLATED = %w[蛤].freeze

    class << self
      def count(text, dominance: DOMINANCE) = scanners(dominance: dominance).sum { |scanner|
        text.scan(scanner).length
      }

      def per_100(text, dominance: DOMINANCE)
        han = Han.count(text)
        han.zero? ? 0.0 : count(text, dominance: dominance) * 100.0 / han
      end

      def hits(text, dominance: DOMINANCE)
        terms(dominance: dominance).zip(scanners(dominance: dominance)).filter_map { |term, scanner|
          term if found?(text, scanner)
        }
      end

      def markers(text) = statistics.filter_map { |row|
        row[TERM] if row[GROUP] == "markers" && text.include?(row[TERM])
      }

      def terms(dominance: DOMINANCE) = selection(dominance).first

      # A plain string scans faster than an equivalent regexp; only 有-initial and isolated terms need one.
      def scanners(dominance: DOMINANCE) = selection(dominance).last

      def statistics = Tables.columns(TABLE)

      def threshold(value)
        return value.to_f if value.is_a?(Numeric) && value.real? && value >= MIN_DOMINANCE

        raise ArgumentError, "evidence dominance must be a number of at least #{MIN_DOMINANCE}, got #{value.inspect}"
      end

      def reset! = @selections = nil

      private

      def selection(dominance)
        key = threshold(dominance)
        (@selections ||= {})[key] ||= begin
          terms = statistics
            .filter_map { |row| row[TERM] if row[INTRODUCED] == "no" && Float(row[RATIO]) >= key }
            .uniq
            .freeze
          [terms, terms.map { |term| scanner(term) }.freeze].freeze
        end
      end

      def scanner(term)
        if term.start_with?("有")
          /(?<!#{NEGATED})#{Regexp.escape(term)}/
        elsif ISOLATED.include?(term)
          /(?<!\p{Han})#{Regexp.escape(term)}(?!\p{Han})/
        else
          term
        end
      end

      def found?(text, scanner) = scanner.is_a?(Regexp) ? scanner.match?(text) : text.include?(scanner)
    end
  end
end
