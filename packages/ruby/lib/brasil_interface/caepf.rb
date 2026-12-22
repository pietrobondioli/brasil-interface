# frozen_string_literal: true

module BrasilInterface
  # CAEPF: economic activity register of a person, 14 digits shown XXX.XXX.XXX/XXX-XX (caepf.R1 to caepf.R8).
  module Caepf
    SHAPE = Normalise::Shape.new(rule: "caepf.R1", separators: " ./-", pattern: /\A[0-9]{14}\z/, upper: false)
    MASK = "ddd.ddd.ddd/ddd-dd"
    W1 = [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9].freeze
    W2 = [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9].freeze

    module_function

    # Return whether `value` is a valid CAEPF: 14 digits with the check digits of caepf.R4 to R6.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_digits_ok?(s)
    end

    # Return the mask `XXX.XXX.XXX/XXX-XX` (caepf.R7). Checks the shape, not the check digits (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("caepf.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 14-digit canonical form (caepf.R8). Checks the shape, not the check digits (C-SIG-2).
    def parse(value)
      Normalise.canonical!("caepf.parse", value, SHAPE, broken_rule(value))
    end

    # The rule a value that is not a CAEPF breaks first: caepf.R2 for a character that is neither a digit nor a
    # separator, else caepf.R1 (the length). Length 256 and over is caepf.R1 too (C-NORM-8).
    def broken_rule(value)
      rest = Normalise.bounded(value).to_s.delete(SHAPE.separators).delete("0-9")
      rest.empty? ? "caepf.R1" : "caepf.R2"
    end

    # DV1 or DV2 for a weighted sum: the remainder mod 11, where 10 gives 0 (caepf.R4, R5).
    def check_digit(total)
      r = total % Digits::MODULUS
      (r == 10) ? 0 : r
    end

    # DV1, DV2 and the two-digit offset of caepf.R4 to R6.
    def check_digits_ok?(s)
      dv1 = check_digit(Digits.weighted_sum(s[0, 12].to_s, W1))
      dv2 = check_digit(Digits.weighted_sum("#{s[0, 12]}#{dv1}", W2))
      ((dv1 * 10 + dv2 + 12) % 100).to_s.rjust(2, "0") == s[12, 2]
    end

    private_class_method :broken_rule, :check_digit, :check_digits_ok?
    private_constant :SHAPE, :MASK, :W1, :W2
  end
end
