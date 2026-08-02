# frozen_string_literal: true

module TWFilter
  module Checks
    module Erhua
      NAME = :erhua
      # 兒 is a root morpheme inside a headed or tailed window, and an erhua suffix elsewhere.
      MARK = "兒"

      class << self
        def call(subject)
          offender = offender(subject.text)
          return [] if offender.nil?

          [Finding.new(check: NAME, code: :erhua, detail: offender)]
        end

        def offender(text)
          return nil if text == MARK

          position = 0
          while (position = text.index(MARK, position))
            after = text[position, 2]
            before = position.positive? ? text[position - 1, 2] : nil

            return before || MARK unless headed.include?(after) || tailed.include?(before)

            position += 1
          end

          nil
        end

        def headed = Tables.set("erhua_headed.txt")

        def tailed = Tables.set("erhua_tailed.txt")
      end
    end
  end
end
