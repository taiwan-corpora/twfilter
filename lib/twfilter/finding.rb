# frozen_string_literal: true

module TWFilter
  # Offending items quoted in a finding detail. The check fires on all of them; this only
  # bounds log width.
  DETAIL_SAMPLE = 4

  Finding = Data.define(:check, :code, :severity, :detail) do
    def initialize(check:, code:, severity: :reject, detail: nil)
      super
    end

    def reject? = severity == :reject

    def mark? = severity == :mark

    def to_h = {check: check.to_s, code: code.to_s, severity: severity.to_s, detail: detail}.compact
  end

  Report = Data.define(:text, :findings, :tier, :han, :evidence) do
    def ok? = findings.none?(&:reject?)

    def rejects = findings.select(&:reject?)

    def marks = findings.select(&:mark?)

    def codes = findings.map(&:code)

    def reasons = rejects.map { |finding| [finding.code, finding.detail].compact.join(": ") }

    def to_h
      {
        text: text,
        ok: ok?,
        tier: tier,
        han: han,
        evidence: evidence,
        findings: findings.map(&:to_h)
      }
    end
  end
end
