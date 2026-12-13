# frozen_string_literal: true

require "digest"
require "json"
require "pathname"
require "set"

module TWFilter
  # The bundled tables define behavior; .dir replaces them and .overlay supplements them.
  # Either changes what "Taiwanese Mandarin" means, so .provenance records both.
  module Tables
    BUNDLED = Pathname(__dir__).join("data").freeze
    MANIFEST = "MANIFEST.json"
    ADD = ".add"
    REMOVE = ".remove"
    EXTENSIONS = %w[.txt .tsv].freeze
    OPERATION = /(?:#{Regexp.escape(ADD)}|#{Regexp.escape(REMOVE)})(?=\.[^.]+\z)/

    # Unknown table names default to :terms so user tables are accepted.
    SCHEMA = {
      "moe_common.txt" => :chars,
      "moe_secondary.txt" => :chars,
      "moe_rare.txt" => :chars,
      "moe_exception.txt" => :chars,
      "admitted_uncharted.txt" => :chars,
      "simplified_only.txt" => :chars,
      "variants_used_in_taiwan.txt" => :chars,
      "converted_orthography.txt" => :chars,
      "cantonese.txt" => :chars,
      "wenyan.txt" => :chars,
      "mainland_hard.tsv" => :pairs,
      "mainland_soft.tsv" => :pairs,
      "mainland_exceptions.tsv" => :pairs,
      "regional_hard.tsv" => :pairs,
      "taiwan_evidence.tsv" => :evidence
    }.freeze

    class << self
      def dir = @dir ||= Pathname(ENV.fetch("TWFILTER_DATA_DIR", BUNDLED.to_s))

      def overlay = @overlay ||= ENV["TWFILTER_OVERLAY_DIR"]&.then { |path| Pathname(path) }

      def dir=(path)
        @dir = path.nil? ? nil : Pathname(path)
        TWFilter.reset!
      end

      def overlay=(path)
        @overlay = path.nil? ? nil : Pathname(path)
        TWFilter.reset!
      end

      def rows(name) = cache[name] ||= resolve(name)

      def set(name) = cache[:"#{name}/set"] ||= rows(name).to_set

      def pairs(name) = cache[:"#{name}/pairs"] ||= rows(name).to_h { |row| row.split("\t", 2) }.freeze

      def columns(name) = cache[:"#{name}/columns"] ||= rows(name).map { |row| row.split("\t") }.freeze

      def groups(name) = cache[:"#{name}/groups"] ||= columns(name)
        .to_h { |row| [row.first, row.drop(1).freeze] }
        .freeze

      def names
        base = files(dir)
        extra = overlay ? files(overlay).map { |name| name.sub(OPERATION, "") } : []
        (base + extra).uniq.sort
      end

      def manifest
        path = dir.join(MANIFEST)
        path.exist? ? JSON.parse(path.read).freeze : {}
      end

      def provenance
        digest = Digest::SHA256.new
        names.each { |name| digest << name << rows(name).join("\n") }

        {
          version: VERSION,
          dir: dir.to_s,
          overlay: overlay&.to_s,
          tables: names.length,
          # 64 bits is enough to detect an accidental table change.
          digest: digest.hexdigest[0, 16]
        }.freeze
      end

      def reset! = @cache = nil

      private

      def cache = @cache ||= {}

      def files(directory)
        directory.children.select { |path| path.file? && EXTENSIONS.include?(path.extname) }.map { |path|
          path.basename.to_s
        }
      end

      def resolve(name)
        base = overlay&.join(name)&.exist? ? read(overlay.join(name), name) : read(dir.join(name), name)
        return base.freeze if overlay.nil?

        added = optional(overlay.join(with_suffix(name, ADD)), name)
        removed = optional(overlay.join(with_suffix(name, REMOVE)), nil).to_set

        (base + added).reject { |row| removed.include?(row) || removed.include?(row.split("\t").first) }.uniq.freeze
      end

      def with_suffix(name, suffix)
        extension = File.extname(name)
        "#{File.basename(name, extension)}#{suffix}#{extension}"
      end

      def optional(path, name) = path.exist? ? read(path, name) : []

      def read(path, name)
        raise MissingTableError, "missing table: #{path}" unless path.exist?

        rows = path.each_line.map(&:chomp).reject(&:empty?)
        validate(rows, SCHEMA.fetch(name, :terms), path) unless name.nil?
        rows
      end

      def validate(rows, shape, path)
        offender = case shape
        in :chars
          rows.find { |row| row.length != 1 || !Han.char?(row) }
        in :pairs
          rows.find { |row| row.split("\t").length < 2 || row.start_with?("\t") }
        in :terms
          rows.find { |row| row.include?("\t") }
        in :evidence
          rows.find { |row| !evidence?(row.split("\t", -1)) }
        end

        return if offender.nil?

        raise InvalidTableError, "#{path}: expected #{shape}, got #{offender.inspect}"
      end

      def evidence?(fields)
        fields.length == Evidence::COLUMNS &&
          !fields[Evidence::TERM].empty? &&
          %w[yes no].include?(fields[Evidence::INTRODUCED]) &&
          fields[Evidence::RATIO].match?(/\A\d+(?:\.\d+)?\z/)
      end
    end
  end
end
