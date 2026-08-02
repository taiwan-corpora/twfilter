# frozen_string_literal: true

module TWFilter
  module Checks
    module Shape
      NAME = :shape

      module_function

      def call(subject)
        return [finding(:empty)] if subject.empty?

        findings = []
        findings << finding(:no_han) if subject.han.zero?

        range = subject.policy.han_range
        unless range.cover?(subject.han)
          code = subject.han < range.first ? :too_short : :too_long
          findings << finding(code, subject.han.to_s)
        end

        if subject.ratio < subject.policy.min_han_ratio
          findings << finding(:low_han_ratio, format("%.2f", subject.ratio))
        end

        offenders = Punctuation.offenders(subject.text, punctuation: subject.policy.punctuation)
        findings << finding(:junk_characters, offenders.first(DETAIL_SAMPLE).join) if offenders.any?

        unless subject.policy.allow_latin
          latin = subject.text.scan(/[A-Za-z]+/).uniq
          findings << finding(:latin, latin.first(DETAIL_SAMPLE).join(" ")) if latin.any?
        end

        findings
      end

      def finding(code, detail = nil) = Finding.new(check: NAME, code: code, detail: detail)
    end
  end
end
