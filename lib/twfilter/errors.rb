# frozen_string_literal: true

module TWFilter
  class Error < ::StandardError
  end

  class MissingTableError < Error
  end

  class InvalidTableError < Error
  end
end
