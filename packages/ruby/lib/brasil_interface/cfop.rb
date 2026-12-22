# frozen_string_literal: true

require_relative "cfop_cfop"

module BrasilInterface
  # CFOP: the operation code of a fiscal document, X.XXX, with the 619 codes of the table (cfop.R1 to R7).
  module Cfop
    # A CFOP code, as get gives it (C-NULL-1). The direction and destination follow the first digit (cfop.R4).
    CfopInfo = Data.define(:code, :description, :direction, :destination)

    SHAPE = Normalise::Shape.new(rule: "cfop.R1", separators: ". ", pattern: /\A[0-9]{4}\z/, upper: false)
    MASK = "d.ddd"

    module_function

    # Return whether `value` is one of the 619 codes of the table (cfop.R3).
    def valid?(value)
      !get(value).nil?
    end

    # Return the code in the X.XXX form (cfop.R6). Raises invalid_input for a value of the wrong shape.
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cfop.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 4-digit canonical form (cfop.R7). Does not check the table (C-SIG-2).
    def parse(value)
      Normalise.canonical!("cfop.parse", value, SHAPE, broken_rule(value))
    end

    # Return the record of a code, or nil when the value is not one of the 619 codes (C-NULL-1). Never raises.
    def get(value)
      key = Normalise.canonical(value, SHAPE)
      row = Tables::CFOP_CFOP.find { |code, _description, _direction, _destination| code.delete(SHAPE.separators) == key }
      row && CfopInfo.new(code: row[0], description: row[1], direction: row[2], destination: row[3])
    end

    # The rule a value that is not a CFOP breaks: cfop.R1 for the length, a letter or a value that is not text (C-NORM-8),
    # cfop.R2 for another symbol.
    def broken_rule(value)
      s = Normalise.bounded(value)
      return "cfop.R1" if s.nil?

      s.delete(SHAPE.separators).match?(/[^\p{L}\p{N}]/) ? "cfop.R2" : "cfop.R1"
    end

    private_class_method :broken_rule
    private_constant :SHAPE, :MASK
  end
end
