# frozen_string_literal: true

module TWFilter
  module Sentences
    # A boundary is a run of terminators followed by any closing brackets; 、 is not a boundary.
    TERMINATORS = "。！？…‼⁉"
    CLAUSE = "；"
    CLOSERS = "」』）〕】》〉\u{201D}\u{2019}"

    module_function

    PIECES = {
      true => /[^#{TERMINATORS}#{CLAUSE}]*[#{TERMINATORS}#{CLAUSE}]+[#{CLOSERS}]*|[^#{TERMINATORS}#{CLAUSE}]+/,
      false => /[^#{TERMINATORS}]*[#{TERMINATORS}]+[#{CLOSERS}]*|[^#{TERMINATORS}]+/
    }.freeze

    def split(text, clause: true)
      text
        .to_s
        .scan(PIECES.fetch(clause))
        .map { |piece| piece.gsub(/\s+/, " ").strip }
        .reject(&:empty?)
    end

    def terminal?(text) = TERMINATORS.chars.any? { |mark| text.end_with?(mark) }

    def shaped?(text, policy: Policy.corpus)
      han = Han.count(text)
      policy.han_range.cover?(han) && Han.ratio(text) >= policy.min_han_ratio
    end
  end
end
