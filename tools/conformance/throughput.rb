# frozen_string_literal: true

require "json"

require_relative "../../lib/twfilter"

path, limit = ARGV
texts = File.foreach(path).first(Integer(limit || 100_000)).map { |line| JSON.parse(line).fetch("text") }
policy = TWFilter::Policy.corpus
texts.first(1000).each { |text| TWFilter.examine(text, policy: policy) }
started = Process.clock_gettime(Process::CLOCK_MONOTONIC)
kept = texts.count { |text| TWFilter.examine(text, policy: policy).ok? }
elapsed = Process.clock_gettime(Process::CLOCK_MONOTONIC) - started
puts(
  JSON.generate(
    ruby: RUBY_DESCRIPTION,
    sentences: texts.length,
    kept: kept,
    seconds: elapsed.round(3),
    per_second: (texts.length / elapsed).round
  )
)
