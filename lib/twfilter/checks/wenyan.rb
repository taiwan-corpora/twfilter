# frozen_string_literal: true

module TWFilter
  module Checks
    module Wenyan
      NAME = :wenyan

      class << self
        def call(subject)
          policy = subject.policy
          return [] if subject.han < policy.wenyan_min_han

          hits = markers.sum { |char| subject.text.count(char) }
          return [] if hits < policy.wenyan_min_hits

          density = density(subject)
          return [] if density <= policy.wenyan_max_density

          [Finding.new(check: NAME, code: :literary_density, detail: format("%.0f%%", density * 100))]
        end

        def density(subject)
          return 0.0 if subject.han.zero?

          markers.sum { |char| subject.text.count(char) }.fdiv(subject.han)
        end

        def markers = Tables.rows("wenyan.txt")
      end
    end
  end
end
