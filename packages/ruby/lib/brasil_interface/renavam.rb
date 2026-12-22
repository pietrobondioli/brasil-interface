# frozen_string_literal: true

module BrasilInterface
  # RENAVAM: national vehicle registry number (renavam.R1 to renavam.R8).
  module Renavam
    SHAPE = Normalise::Shape.new(rule: "renavam.R1", separators: " ", pattern: /\A[0-9]{9}(?:[0-9]{2})?\z/, upper: false)
    W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    FULL_LENGTH = 11

    module_function

    # Return whether `value` is a valid RENAVAM.
    def valid?(value)
      s = padded(value)
      !s.nil? && check_digit(s[0, 10].to_s) == Digits.char_value(s[10].to_s)
    end

    # Return a random valid RENAVAM. Test data only.
    def generate
      base = Digits.random_chars(10, Digits::DIGITS)
      "#{base}#{check_digit(base)}"
    end

    # A 9-digit historical code gets `00` on the left (R3).
    def padded(value)
      s = Normalise.canonical(value, SHAPE)
      return s if s.nil? || s.length == FULL_LENGTH

      "00#{s}"
    end

    # (sum times 10) mod 11, remainder 10 giving 0 (R6).
    def check_digit(base)
      r = (Digits.weighted_sum(base, W) * 10) % Digits::MODULUS
      (r == Digits::MODULUS - 1) ? 0 : r
    end

    private_class_method :padded, :check_digit
    private_constant :SHAPE, :W, :FULL_LENGTH
  end
end
