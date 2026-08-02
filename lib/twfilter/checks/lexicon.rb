# frozen_string_literal: true

module TWFilter
  module Checks
    module Lexicon
      NAME = :lexicon

      class << self
        def call(subject)
          findings = []

          hard = hits(subject, :hard, hard_terms)
          findings << finding(:mainland, hard.first(DETAIL_SAMPLE).join(" "), :reject) if hard.any?

          severity = subject.policy.soft_lexicon_rejects ? :reject : :mark
          soft = hits(subject, :soft, soft_terms)
          findings << finding(:mainland_soft, soft.first(DETAIL_SAMPLE).join(" "), severity) if soft.any?

          cantonese = subject.text.scan(union(:cantonese, cantonese_chars)).uniq
          findings << finding(:cantonese, cantonese.first(DETAIL_SAMPLE).join, :reject) if cantonese.any?

          regional = hits(subject, :regional, regional_terms)
          findings << finding(:regional, regional.first(DETAIL_SAMPLE).join(" "), :reject) if regional.any?

          topics = subject.text.scan(union(:topics, foreign_topics)).uniq.select { |term| topic?(subject.text, term) }
          if topics.any?
            severity = subject.policy.foreign_topics_reject ? :reject : :mark
            findings << finding(:foreign_topic, topics.first(DETAIL_SAMPLE).join(" "), severity)
          end

          findings
        end

        def taiwan_form(term) = hard_terms[term] || soft_terms[term]

        def hard_terms = @hard_terms ||= forms("mainland_hard.tsv")

        def soft_terms = @soft_terms ||= forms("mainland_soft.tsv")

        def forms(table) = Tables.columns(table).to_h { |mainland, taiwan, *| [mainland, taiwan] }.freeze

        def exceptions = Tables.groups("mainland_exceptions.tsv")

        def regional_terms = @regional_terms ||= forms("regional_hard.tsv")

        def cantonese_chars = Tables.rows("cantonese.txt")

        def foreign_topics = Tables.rows("foreign_topics.txt")

        def reset! = (@hard_terms = @soft_terms = @regional_terms = @unions = nil)

        # Taipei streets carry mainland city names by KMT-era decree, so an address suffix suppresses a topic hit.
        ADDRESS = /[東西南北中]?(?:[一二三四五六七八九十]段)?(?:路|街|巷|弄|大道|夜市)/

        def topic?(text, term)
          return false unless text.include?(term)

          text.scan(term).length > text.scan(/#{Regexp.escape(term)}#{ADDRESS}/).length
        end

        # One union scan per table beats 200-odd substring searches; the exception mask then
        # runs only for terms that actually matched.
        def union(name, terms) = unions[name] ||= Regexp.union(terms.sort_by { |term| -term.length })

        private

        def unions = @unions ||= {}

        def hits(subject, band, terms)
          found = subject.text.scan(union(band, terms.keys)).uniq
          return found if found.empty?

          found.select { |term|
            allowed = exceptions[term]
            allowed.nil? || subject.masked(allowed).include?(term)
          }
        end

        def finding(code, detail, severity) = Finding.new(check: NAME, code: code, severity: severity, detail: detail)
      end
    end
  end
end
