# frozen_string_literal: true

require_relative "cnae_cnae"

module BrasilInterface
  # CNAE: the subclass code of an economic activity, NNNN-N/NN, with the 1,332 codes of the table (cnae.R1 to R6).
  module Cnae
    # A CNAE subclass, as get gives it (cnae.R4).
    CnaeInfo = Data.define(:code, :description)

    # Seven digits, or the printed NNNN-N/NN form (cnae.R1, cnae.R3). Spaces are dropped by canonical (C-NORM-3).
    SHAPE = Normalise::Shape.new(rule: "cnae.R1", separators: " ",
      pattern: %r{\A(?:[0-9]{7}|[0-9]{4}-[0-9]/[0-9]{2})\z}, upper: false)
    MASK = "dddd-d/dd"
    # ASCII symbols other than the hyphen and the slash (cnae.R6, step 1).
    SYMBOLS = /[\x21-\x2C\x2E\x3A-\x40\x5B-\x60\x7B-\x7E]/

    module_function

    # Return whether `value` is one of the 1,332 codes of the table (cnae.R2). Never raises.
    def valid?(value)
      !get(value).nil?
    end

    # Return the code in the NNNN-N/NN form (cnae.R5). Does not check the table. Raises invalid_input for a value of the wrong shape.
    def format(value)
      Digits.mask(MASK, digits("cnae.format", value))
    end

    # Return the 7-digit canonical form (cnae.R3). Does not check the table (C-SIG-2).
    def parse(value)
      digits("cnae.parse", value)
    end

    # Return the record of a code, or nil when the value is not one of the 1,332 codes (C-NULL-1). Never raises.
    def get(value)
      key = Normalise.canonical(value, SHAPE)&.delete("-/")
      row = key && Tables::CNAE_CNAE.find { |code, _description| code == key }
      row && CnaeInfo.new(code: row[0], description: row[1])
    end

    # The seven digits of `value`, or invalid_input naming `fn` and the rule it breaks.
    def digits(fn, value)
      canonical = Normalise.canonical(value, SHAPE)
      return canonical.delete("-/") if canonical

      Normalise.canonical!(fn, value, SHAPE, broken_rule(value))
    end

    # The rule a value of the wrong shape breaks, in the order of cnae.R6 (DEC-211): an ASCII symbol (cnae.R3),
    # then any other character but a digit, hyphen or slash (cnae.R1), then a hyphen or slash outside the printed form
    # (cnae.R3), then the count (cnae.R1). Over 256 code points or not text is cnae.R1 (C-NORM-8).
    def broken_rule(value)
      s = Normalise.bounded(value)
      return "cnae.R1" if s.nil?

      s = s.delete(" ")
      return "cnae.R3" if s.match?(SYMBOLS)
      return "cnae.R1" unless s.match?(%r{\A[0-9/-]*\z})

      s.match?(%r{[/-]}) ? "cnae.R3" : "cnae.R1"
    end

    private_class_method :digits, :broken_rule
    private_constant :SHAPE, :MASK, :SYMBOLS
  end
end
