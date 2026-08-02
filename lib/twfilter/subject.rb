# frozen_string_literal: true

module TWFilter
  class Subject
    attr_reader :text, :policy

    def initialize(text, policy: Policy.corpus)
      @text = text.to_s
      @policy = policy
    end

    def chars = @chars ||= text.chars

    def han_chars = @han_chars ||= chars.select { |char| Han.char?(char) }

    def han = @han ||= han_chars.length

    def ratio = @ratio ||= text.empty? ? 0.0 : han.fdiv(text.length)

    def empty? = text.strip.empty?

    def include?(term) = text.include?(term)

    def masked(exceptions)
      exceptions.reduce(text) { |memo, allowed| memo.gsub(allowed, "") }
    end
  end
end
