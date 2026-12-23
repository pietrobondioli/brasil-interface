# frozen_string_literal: true

require "json"
require_relative "registry"

module BrasilInterface
  module Apis
    # Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md). One JSON request per line in,
    # one JSON response per line out. Only BrasilInterface::ApiError becomes "error"; anything else is "crash" (C-ERR-6).
    module Eval
      NO_ARGS = [] #: Array[value]
      NO_OPTIONS = {} #: Hash[String, value]
      [NO_ARGS, NO_OPTIONS].each(&:freeze)

      module_function

      def run(input, output)
        input.set_encoding(Encoding::UTF_8)
        input.each_line do |line|
          next if line.strip.empty?

          output.puts(JSON.generate(respond(line)))
          output.flush
        end
      end

      def respond(line)
        req = JSON.parse(line)
        fn = req.fetch("fn")
        entry = REGISTRY[fn]
        return {crash: "unknown function: #{fn}"} if entry.nil?

        callable, params, names = entry
        given = req.fetch("args", NO_ARGS)
        return {refused: "#{fn} takes #{params} arguments, got #{given.size}"} if given.size > params

        opts = options(fn, req.fetch("options", NO_OPTIONS), names)
        {returns: to_wire(callable.call(args(given), opts))}
      rescue BrasilInterface::ApiError => e
        {error: error_body(e)}
      rescue => e
        {crash: "#{e.class}: #{e.message}"}
      end

      # The five fields of C-ERR-3, read from the error, and retryAfter when a rate limit reply gave one.
      def error_body(error)
        body = {kind: error.kind.to_s, function: error.function, message: error.message, rule: error.rule, field: error.field}
        error.retry_after.nil? ? body : body.merge(retryAfter: error.retry_after)
      end

      # Options must be an object, and unknown keys are invalid_argument naming the key (C-OPT-1). A null object or a
      # null value is not given (DEC-334). Option names become snake_case keywords.
      def options(fn, given, names)
        given = NO_OPTIONS if given.nil?
        raise BrasilInterface::ApiError.bad_argument(fn, "options", "C-OPT-1", "options must be an object") unless given.is_a?(Hash)

        unknown = given.keys - names
        raise BrasilInterface::ApiError.bad_argument(fn, unknown.first, "C-OPT-1", "unknown option #{unknown.first}") unless unknown.empty?

        given.to_h { |k, v| [snake(k), v] }
      end

      # The int64 range that a whole number is saturated to (DEC-336).
      INT64 = (-(2**63))..(2**63 - 1) #: Range[Integer]

      # The arguments, with each whole Float (2.0, 1e20) read as an Integer, so the library's own range rule answers.
      def args(list)
        list.map { |v| (v.is_a?(Float) && v.finite? && v.truncate == v) ? v.clamp(INT64.begin, INT64.end).to_i : v }
      end

      # Records become lowerCamel objects (C-NAME-5), also inside lists and other records.
      def to_wire(value)
        case value
        when Data then value.to_h.to_h { |k, v| [camel(k), to_wire(v)] }
        when Array then value.map { |v| to_wire(v) }
        else value
        end
      end

      def camel(name)
        head, *rest = name.to_s.split("_")
        [head, *rest.map(&:capitalize)].join
      end

      def snake(name)
        name.gsub(/[A-Z]/) { |c| "_#{c.downcase}" }.to_sym
      end
    end
  end
end
