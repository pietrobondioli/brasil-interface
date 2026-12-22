# frozen_string_literal: true

module BrasilInterface
  # CEST: the tax substitution code of a product, seven digits, shown as SS.III.SS (cest.R1 to R8).
  module Cest
    SHAPE = Normalise::Shape.new(rule: "cest.R1", separators: ". ", pattern: /\A[0-9]{7}\z/, upper: false)
    MASK = "dd.ddd.dd"

    module_function

    # Return the 7 digits as SS.III.SS (cest.R7). Does not check the segment list or the items in force (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cest.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 7-digit canonical form (cest.R8). Does not check the segment list or the items in force (C-SIG-2).
    def parse(value)
      Normalise.canonical!("cest.parse", value, SHAPE, broken_rule(value))
    end

    # The rule a value that is not a CEST breaks: cest.R1 for the length, a letter or a value that is not text (C-NORM-8),
    # cest.R3 for another symbol.
    def broken_rule(value)
      s = Normalise.bounded(value)
      return "cest.R1" if s.nil?

      s.delete(SHAPE.separators).match?(/[^\p{L}\p{N}]/) ? "cest.R3" : "cest.R1"
    end

    private_class_method :broken_rule
    private_constant :SHAPE, :MASK
  end
end
