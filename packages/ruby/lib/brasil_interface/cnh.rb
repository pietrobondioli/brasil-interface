# frozen_string_literal: true

module BrasilInterface
  # CNH: national driving licence number (cnh.R1 to cnh.R11).
  module Cnh
    SHAPE = Normalise::Shape.new(rule: "cnh.R1", separators: " ", pattern: /\A[0-9]{11}\z/, upper: false,
      steps: Normalise::Steps.new(symbol: "cnh.R3", alphabet: "cnh.R2", length: "cnh.R1", chars: /[0-9]/))
    W_DV1 = [9, 8, 7, 6, 5, 4, 3, 2, 1].freeze
    W_DV2 = [1, 2, 3, 4, 5, 6, 7, 8, 9].freeze

    module_function

    # Return whether `value` is a valid CNH.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && valid_digits?(s)
    end

    # Return the 11-digit canonical form.
    def parse(value)
      Normalise.canonical!("cnh.parse", value, SHAPE)
    end

    # Return a random valid CNH. Test data only.
    def generate
      s = build
      s = build until valid_digits?(s)
      s
    end

    # Both check digits match (R4, R5) and the digits are not all the same (R6).
    def valid_digits?(s)
      dv1, dv2 = check_digits(s[0, 9].to_s)
      !Digits.all_same?(s) && dv1 == Digits.char_value(s[9].to_s) && dv2 == Digits.char_value(s[10].to_s)
    end

    # DV1, then DV2 from it with the dsc step (cnh.R4, cnh.R5).
    def check_digits(base)
      r1 = Digits.weighted_sum(base, W_DV1) % Digits::MODULUS
      dv1 = (r1 == Digits::MODULUS - 1) ? 0 : r1
      dsc = (r1 == Digits::MODULUS - 1) ? 2 : 0
      x2 = (Digits.weighted_sum(base, W_DV2) % Digits::MODULUS - dsc) % Digits::MODULUS
      [dv1, (x2 >= Digits::MODULUS - 1) ? 0 : x2]
    end

    def build
      base = Digits.random_chars(9, Digits::DIGITS)
      dv1, dv2 = check_digits(base)
      "#{base}#{dv1}#{dv2}"
    end

    private_class_method :valid_digits?, :check_digits, :build
    private_constant :SHAPE
  end
end
