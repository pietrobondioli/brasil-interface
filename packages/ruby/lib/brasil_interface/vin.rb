# frozen_string_literal: true

module BrasilInterface
  # VIN (chassi): 17 characters with a model year code in position 10 (vin.R1 to R5). `strict` also checks the
  # position 9 check digit, the North American rule (vin.R6 to R8). Permissive is the default (vin.R5).
  module Vin
    SHAPE = Normalise::Shape.new(rule: "vin.R1", separators: " ", pattern: /\A[A-HJ-NPR-Z0-9]{17}\z/, upper: true)
    # Model year codes for position 10: A-H, J-N, P, R-T, V-Y, 1-9 (vin.R4).
    YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY123456789"
    WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    # The value of each letter in the check digit sum (vin.R8). Digits count as their own value.
    LETTER_VALUES = {
      "A" => 1, "B" => 2, "C" => 3, "D" => 4, "E" => 5, "F" => 6, "G" => 7, "H" => 8,
      "J" => 1, "K" => 2, "L" => 3, "M" => 4, "N" => 5, "P" => 7, "R" => 9, "S" => 2, "T" => 3, "U" => 4,
      "V" => 5, "W" => 6, "X" => 7, "Y" => 8, "Z" => 9
    }.freeze

    module_function

    # Return whether `value` is a VIN (vin.R1 to R4). In `strict` mode the position 9 check digit must match too
    # (vin.R6). An unknown mode raises invalid_argument.
    def valid?(value, mode: :permissive)
      checked = Options.check_mode("vin.isValid", mode)
      s = Normalise.canonical(value, SHAPE)
      return false if s.nil?
      return false unless YEAR_CODES.include?(s[9].to_s)

      checked == :permissive || s[8].to_s == check_digit(s)
    end

    # The check digit of a VIN: the weighted sum mod 11, `X` for 10 (vin.R7, R8).
    def check_digit(s)
      total = s.each_char.with_index.sum { |c, i| LETTER_VALUES.fetch(c) { Digits.char_value(c) } * WEIGHTS.fetch(i) }
      r = total % Digits::MODULUS
      (r == Digits::MODULUS - 1) ? "X" : r.to_s
    end

    private_class_method :check_digit
    private_constant :SHAPE, :YEAR_CODES, :WEIGHTS, :LETTER_VALUES
  end
end
