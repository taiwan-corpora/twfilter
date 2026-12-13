# frozen_string_literal: true

# Turns the counts written by tools/evidence/count.py into the rows of taiwan_evidence.tsv.
# A term is introduced when its rate in converted mainland text is at least INTRODUCED_AT
# times the rate of its simplified form in the original mainland text; its dominance is its
# rate in Taiwanese text over that same mainland rate. Rates are per 1000 sentences, and
# SMOOTHING keeps a ratio finite when a form is absent. The flag is decided on the ratio as
# written, so the table can be checked by reading it.
module EvidenceStatistics
  INTRODUCED_AT = 2.0
  SMOOTHING = 0.001
  PER = 1000
  DECIMALS = 3
  COUNTS = 9

  module_function

  def rate(count, sentences) = Integer(count).fdiv(Integer(sentences)) * PER

  def ratio(numerator, denominator) = (numerator + SMOOTHING) / (denominator + SMOOTHING)

  def row(fields)
    raise ArgumentError, "expected #{COUNTS} fields, got #{fields.inspect}" unless fields.length == COUNTS

    _, _, _, taiwan, taiwan_n, mainland, mainland_n, converted, converted_n = fields
    native = rate(mainland, mainland_n)
    converter = decimal(ratio(rate(converted, converted_n), native))
    [
      *fields,
      converter,
      Float(converter) >= INTRODUCED_AT ? "yes" : "no",
      decimal(ratio(rate(taiwan, taiwan_n), native))
    ]
  end

  def rows(lines) = lines.map { |line| row(line.chomp.split("\t", -1)) }

  def decimal(value) = format("%.#{DECIMALS}f", value)
end
