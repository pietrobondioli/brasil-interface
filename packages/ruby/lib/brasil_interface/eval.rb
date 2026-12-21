# frozen_string_literal: true

require "json"

module BrasilInterface
  # Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).
  # One JSON request per line in, one JSON response per line out. Only BrasilInterface::Error
  # becomes "error"; anything else is "crash" (C-ERR-6).
  module Eval
    # Defaults for a request with no args or options. Typed constants: Steep cannot type a bare empty literal in a call.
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
    rescue Error => e
      {error: {kind: e.kind.to_s, function: e.function}}
    rescue => e
      {crash: "#{e.class}: #{e.message}"}
    end

    # Unknown option keys are invalid_argument (C-OPT-1). Strings become symbols, so enum values
    # such as "strict" reach the library as :strict; the library rejects any other value.
    def options(fn, given, names)
      unknown = given.keys - names
      raise Error.new(:invalid_argument, fn, "#{fn}: bad option #{unknown.first.inspect}") unless unknown.empty?

      given.transform_keys(&:to_sym).transform_values { |v| v.is_a?(String) ? v.to_sym : v }
    end

    # Records become lowerCamel objects (C-NAME-5).
    def to_wire(value)
      case value
      when Data then value.to_h.transform_keys { |k| camel(k) }
      else value
      end
    end

    def camel(name)
      head, *rest = name.to_s.split("_")
      [head, *rest.map(&:capitalize)].join
    end
  end
end
