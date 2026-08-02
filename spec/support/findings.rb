# frozen_string_literal: true

module Findings
  def codes(text, **options) = TWFilter.examine(text, **options).findings.map(&:code)

  def rejections(text, **options) = TWFilter.examine(text, **options).rejects.map(&:code)

  def marks(text, **options) = TWFilter.examine(text, **options).marks.map(&:code)
end
