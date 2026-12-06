# frozen_string_literal: true

module TWFilter
  # The examined span. Checks run on the NFC form of the caller's text, so a CJK
  # compatibility ideograph is judged as the unified character it stands for. Findings quote
  # the caller's own spelling: each NFC character remembers the grapheme cluster it came from.
  class Subject
    attr_reader :source, :text, :policy

    def initialize(text, policy: Policy.corpus)
      @source = text.to_s
      @policy = policy
      @text, @origins = Subject.normalize(@source)
    end

    def self.normalize(source)
      return [source, nil] unless source.encoding == Encoding::UTF_8 && source.valid_encoding?
      return [source, nil] if source.unicode_normalized?(:nfc)

      text = +""
      origins = []
      offset = 0
      source.each_grapheme_cluster do |cluster|
        normalized = cluster.unicode_normalize(:nfc)
        normalized.each_char { origins << (offset...(offset + cluster.length)) }
        text << normalized
        offset += cluster.length
      end

      return [source.unicode_normalize(:nfc), nil] unless text == source.unicode_normalize(:nfc)

      [text.freeze, origins.freeze]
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

    def original(fragment)
      return fragment if @origins.nil?

      start = text.index(fragment)
      return fragment if start.nil? || fragment.empty?

      first = @origins[start]
      last = @origins[start + fragment.length - 1]
      source[first.begin...last.end]
    end

    def quote(fragments, separator = "")
      fragments.first(DETAIL_SAMPLE).map { |fragment| original(fragment) }.join(separator)
    end
  end
end
