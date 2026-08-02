# frozen_string_literal: true

require "bundler/gem_tasks"
require "rspec/core/rake_task"

RSpec::Core::RakeTask.new(:spec)

desc "Validate the RBS signatures"
task :types do
  sh "rbs -I sig validate"
end

desc "Regenerate the reference tables and their manifest"
task :tables do
  sh "ruby tools/build_tables.rb"
end

task default: %i[spec types]
