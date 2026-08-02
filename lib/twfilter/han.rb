# frozen_string_literal: true

module TWFilter
  module Han
    CHAR = /\p{Han}/
    RUN = /\p{Han}+/
    # CJK Unified Ideographs and Extension A — the planes a Taiwanese font is expected to
    # render. \p{Han} is wider; .basic? distinguishes the two.
    BMP = (0x4E00..0x9FFF).freeze
    EXTENSION_A = (0x3400..0x4DBF).freeze

    module_function

    def char?(char) = char.match?(CHAR)

    def count(text) = text.each_char.count { |char| char.match?(CHAR) }

    def runs(text) = text.scan(RUN)

    def ratio(text)
      length = text.length
      length.zero? ? 0.0 : count(text).fdiv(length)
    end

    def basic?(char)
      code = char.ord
      BMP.cover?(code) || EXTENSION_A.cover?(code)
    end
  end
end
