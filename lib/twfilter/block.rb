# frozen_string_literal: true

module TWFilter
  module Block
    # Sentences per judged window, accepted or rejected as a unit. 300 is large enough for
    # the evidence rate to be stable and small enough to stay within one document.
    SIZE = 300

    module_function

    def judge(window, policy: Policy.corpus)
      return [] if window.empty?

      reports = window.map { |line| TWFilter.examine(line, policy: policy) }
      return [] if reports.count { |report| !report.ok? } > policy.block_tolerance * window.length
      evidence = window.sum { |line| Evidence.count(line.to_s, dominance: policy.evidence_dominance) }
      return [] if evidence < (policy.evidence_per_100 * window.length).fdiv(100)

      reports.filter_map { |report| report.text if report.ok? }
    end

    def each_kept(lines, size: SIZE, policy: Policy.corpus)
      return to_enum(:each_kept, lines, size: size, policy: policy) unless block_given?

      window = []
      lines.each do |line|
        window << line
        next if window.length < size

        judge(window, policy: policy).each { |kept| yield kept }
        window = []
      end

      judge(window, policy: policy).each { |kept| yield kept } if window.any?
    end
  end
end
