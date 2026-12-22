# frozen_string_literal: true

module BrasilInterface
  # CEI: 12 digits shown XX.XXX.XXXXX/XX, with one check digit (cei.R1 to cei.R5).
  module Cei
    SHAPE = Normalise::Shape.new(rule: "cei.R1", separators: " ./-", pattern: /\A[0-9]{12}\z/, upper: false)
    MASK = "dd.ddd.ddddd/dd"
    W = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4].freeze

    module_function

    # Return whether `value` is a valid CEI: 12 digits whose last digit is the check digit of cei.R3.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_digit_ok?(s)
    end

    # Return the mask `XX.XXX.XXXXX/XX` (cei.R4). Checks the shape, not the check digit (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cei.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 12-digit canonical form (cei.R5). Checks the shape, not the check digit (C-SIG-2).
    def parse(value)
      Normalise.canonical!("cei.parse", value, SHAPE, broken_rule(value))
    end

    # The rule a value that is not a CEI breaks first: cei.R2 for a character that is neither a digit nor a
    # separator, else cei.R1 (the length). Length 256 and over is cei.R1 too (C-NORM-8).
    def broken_rule(value)
      rest = Normalise.bounded(value).to_s.delete(SHAPE.separators).delete("0-9")
      rest.empty? ? "cei.R1" : "cei.R2"
    end

    # The check digit (cei.R3): t is the tens digit plus the units digit of s, dv = (10 - t mod 10) mod 10.
    def check_digit_ok?(s)
      total = Digits.weighted_sum(s[0, 11].to_s, W)
      t = (total / 10 % 10) + total % 10
      Digits.char_value(s[11].to_s) == (10 - t % 10) % 10
    end

    private_class_method :broken_rule, :check_digit_ok?
    private_constant :SHAPE, :MASK, :W
  end
end
