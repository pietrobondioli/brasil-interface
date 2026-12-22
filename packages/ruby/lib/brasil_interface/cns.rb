# frozen_string_literal: true

module BrasilInterface
  # Cns: the Brazilian health card number, 15 digits, definitive (first digit 1 or 2) or provisional (7, 8 or 9)
  # (cns.R1 to cns.R7).
  module Cns
    SHAPE = Normalise::Shape.new(rule: "cns.R1", separators: " ", pattern: /\A[0-9]{15}\z/, upper: false)
    WEIGHTS = [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1].freeze

    module_function

    # Return whether `value` is a CNS with the right shape and check digits (cns.R1 to R7).
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && checks_ok?(s)
    end

    # Return the 15 canonical digits, with no mask (DEC-105). Checks the shape only.
    def format(value) = Normalise.canonical!("cns.format", value, SHAPE, broken_rule(value))

    # Return the 15-digit canonical form. Checks the shape only.
    def parse(value) = Normalise.canonical!("cns.parse", value, SHAPE, broken_rule(value))

    # cns.R2 for a character that is not a digit, else cns.R1 (the length).
    def broken_rule(value)
      rest = Normalise.bounded(value).to_s.delete(" ")
      rest.match?(/[^0-9]/) ? "cns.R2" : "cns.R1"
    end

    # The first digit names the type (DEC-104): 1 or 2 is definitive, 7, 8 or 9 provisional.
    def checks_ok?(s)
      case s[0]
      when "1", "2" then definitive_ok?(s)
      when "7", "8", "9" then Digits.weighted_sum(s, WEIGHTS) % Digits::MODULUS == 0
      else false
      end
    end

    # A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6).
    def definitive_ok?(s)
      total = Digits.weighted_sum(s[0, 11].to_s, WEIGHTS.take(11))
      if total % Digits::MODULUS == 1
        s[11, 3] == "001" && Digits.char_value(s[14].to_s) == Digits::MODULUS - (total + 2) % Digits::MODULUS
      else
        s[11, 3] == "000" && Digits.char_value(s[14].to_s) == Digits.mod11(total)
      end
    end

    private_class_method :broken_rule, :checks_ok?, :definitive_ok?
    private_constant :SHAPE, :WEIGHTS
  end
end
