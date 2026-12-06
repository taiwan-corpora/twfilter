# frozen_string_literal: true

module TWFilter
  module Checks
    module Erhua
      NAME = :erhua
      MARK = "兒"

      class << self
        def call(subject)
          offender = offender(subject.text)
          return [] if offender.nil?

          [Finding.new(check: NAME, code: :erhua, detail: subject.original(offender))]
        end

        # A listed form is erhua unless its 兒 opens a word in which 兒 is the root, as in 玩兒藝節.
        def offender(text)
          return nil unless text.include?(MARK)

          text.to_enum(:scan, pattern).each do
            match = Regexp.last_match
            root = text[match.end(0) - 1, 2]
            return match[0] unless headed.include?(root)
          end

          nil
        end

        def forms = Tables.rows("erhua.txt")

        def headed = Tables.set("erhua_headed.txt")

        def reset! = @pattern = nil

        private

        def pattern = @pattern ||= Regexp.union(forms.sort_by { |form| -form.length })
      end
    end
  end
end
