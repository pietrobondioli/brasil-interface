# frozen_string_literal: true

module BrasilInterface
  # Gtin: the GTIN, 8, 12, 13 or 14 digits with a check digit (gtin.R1 to gtin.R3).
  module Gtin
    # The parts of a valid GTIN, as `get_info` gives them (C-NULL-2).
    GtinInfo = Data.define(:type, :value, :check_digit)

    SHAPE = Normalise::Shape.new(rule: "gtin.R1", separators: " ", pattern: /\A(?:[0-9]{8}|[0-9]{12,14})\z/, upper: false)

    module_function

    # Return whether `value` is a GTIN with the right length and check digit (gtin.R1, R2, R3).
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_ok?(s)
    end

    # Return the type from the length, the canonical digits and the check digit. Raises on a wrong length (R1)
    # or a wrong check digit (R3).
    def get_info(value)
      s = Normalise.canonical!("gtin.getInfo", value, SHAPE)
      unless check_ok?(s)
        raise Error.new(:invalid_check_digit, "gtin.getInfo", "gtin.R3", "gtin.getInfo: wrong check digit")
      end

      GtinInfo.new(type: "GTIN-#{s.length}", value: s, check_digit: s[-1].to_s)
    end

    # The check digit of the data digits: weights 3 and 1 from the right, then (10 - S mod 10) mod 10 (R2).
    def check_digit(data)
      weights = Array.new(data.length) { |i| (data.length - i).odd? ? 3 : 1 }
      (10 - Digits.weighted_sum(data, weights) % 10) % 10
    end

    def check_ok?(s) = Digits.char_value(s[-1].to_s) == check_digit(s[0...-1].to_s)

    private_class_method :check_digit, :check_ok?
    private_constant :SHAPE
  end
end
