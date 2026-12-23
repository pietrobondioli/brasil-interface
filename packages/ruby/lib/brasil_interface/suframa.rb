# frozen_string_literal: true

module BrasilInterface
  # SUFRAMA registration: 9 digits, the last one a check digit (suframa.R1 to suframa.R8).
  module Suframa
    SHAPE = Normalise::Shape.new(rule: "suframa.R1", separators: "", pattern: /\A[0-9]{8,9}\z/, upper: false)
    W = [9, 8, 7, 6, 5, 4, 3, 2].freeze

    module_function

    # Return whether `value` is a SUFRAMA registration (suframa.R4, suframa.R5, suframa.R6).
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      return false if s.nil?

      v = nine(s)
      !v.start_with?("00") && v[8] == check_digit(v[0, 8].to_s)
    end

    # Return the 9-digit canonical form (suframa.R3, suframa.R7). Checks the shape, not the check digit.
    def format(value)
      nine(Normalise.canonical!("suframa.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 9-digit canonical form (suframa.R3, suframa.R7). Checks the shape, not the check digit.
    def parse(value)
      nine(Normalise.canonical!("suframa.parse", value, SHAPE, broken_rule(value)))
    end

    # Return a random value that passes valid? (suframa.R8). Test data only.
    def generate
      body = ("%02d" % (1 + SecureRandom.random_number(99))) + Digits.random_chars(6, Digits::DIGITS)
      body + check_digit(body)
    end

    # The 9-digit form: an 8-digit value gets one 0 on the left (suframa.R3).
    def nine(digits)
      digits.rjust(9, "0")
    end

    # The check digit of the first 8 digits (suframa.R5).
    def check_digit(body)
      Digits.mod11(Digits.weighted_sum(body, W)).to_s
    end

    # The rule a value that is not a registration breaks first: suframa.R2 for a character that is neither a letter
    # nor a digit, else suframa.R1 (length, a letter, or not text).
    def broken_rule(value)
      Normalise.bounded(value)&.match?(/[^\p{Alnum}]/) ? "suframa.R2" : "suframa.R1"
    end

    private_class_method :nine, :check_digit, :broken_rule
    private_constant :SHAPE, :W
  end
end
