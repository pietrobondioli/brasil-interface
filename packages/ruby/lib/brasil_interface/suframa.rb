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

    # Return the 9-digit canonical form (suframa.R3, R4, R7). Checks the shape and the 00 prefix, not the check digit.
    def format(value)
      shaped("suframa.format", value)
    end

    # Return the 9-digit canonical form (suframa.R3, R4, R7). Checks the shape and the 00 prefix, not the check digit.
    def parse(value)
      shaped("suframa.parse", value)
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

    # The 9-digit form. A `00` prefix is invalid_input naming suframa.R4 (C-SIG-2).
    def shaped(fn, value)
      n = nine(Normalise.canonical!(fn, value, SHAPE, broken_rule(value)))
      raise Error.new(:invalid_input, fn, "suframa.R4", "#{fn}: value starts with 00") if n.start_with?("00")
      n
    end

    # The rule a value that is not a registration breaks first: suframa.R2 for a character that is neither a letter
    # nor a digit, else suframa.R1 (length, a letter, or not text).
    def broken_rule(value)
      Normalise.bounded(value)&.match?(/[^\p{Alnum}]/) ? "suframa.R2" : "suframa.R1"
    end

    private_class_method :shaped, :nine, :check_digit, :broken_rule
    private_constant :SHAPE, :W
  end
end
