# frozen_string_literal: true

require "json"

module BrasilInterface
  module Apis
    # Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md). One JSON request per line in,
    # one JSON response per line out. Only BrasilInterface::ApiError becomes "error"; anything else is "crash" (C-ERR-6).
    module Eval
      NO_ARGS = [] #: Array[value]
      NO_OPTIONS = {} #: Hash[String, value]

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

        callable, names = entry
        opts = options(fn, req.fetch("options", NO_OPTIONS), names)
        {returns: to_wire(callable.call(req.fetch("args", NO_ARGS), opts))}
      rescue BrasilInterface::ApiError => e
        {error: error_body(e)}
      rescue => e
        {crash: "#{e.class}: #{e.message}"}
      end

      def error_body(error)
        body = {kind: error.kind.to_s, function: error.function}
        error.retry_after.nil? ? body : body.merge(retryAfter: error.retry_after)
      end

      # Unknown option keys are invalid_argument (C-OPT-1). Option names become snake_case keywords.
      def options(fn, given, names)
        unknown = given.keys - names
        raise BrasilInterface::ApiError.new(:invalid_argument, fn, "#{fn}: bad option #{unknown.first.inspect}") unless unknown.empty?

        given.to_h { |k, v| [snake(k), v] }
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
