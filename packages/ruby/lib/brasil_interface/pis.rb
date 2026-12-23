# frozen_string_literal: true

module BrasilInterface
  # PIS: social integration number of a worker (pis.R1 to pis.R9).
  module Pis
    SHAPE = Normalise::Shape.new(rule: "pis.R1", separators: " .-", pattern: /\A[0-9]{11}\z/, upper: false,
      steps: Normalise::Steps.new(symbol: "pis.R2", alphabet: "pis.R1", length: "pis.R1", chars: /[0-9]/))
    MASK = "ddd.ddddd.dd-d"
    W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    module_function

    # Return whether `value` is a valid PIS.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && valid_digits?(s)
    end

    # Return the mask `ddd.ddddd.dd-d`.
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("pis.format", value, SHAPE))
    end

    # Return the 11-digit canonical form.
    def parse(value)
      Normalise.canonical!("pis.parse", value, SHAPE)
    end

    # Return a random valid PIS. Test data only.
    def generate(formatted: false)
      Options.check_bool("pis.generate", "formatted", formatted)
      s = build
      s = build until valid_digits?(s)
      formatted ? Digits.mask(MASK, s) : s
    end

    # The check digit matches (R3 to R5), and the value is not 00000000000 (R6).
    def valid_digits?(s)
      s != "00000000000" && Digits.mod11(Digits.weighted_sum(s[0, 10].to_s, W)) == Digits.char_value(s[10].to_s)
    end

    def build
      base = Digits.random_chars(10, Digits::DIGITS)
      "#{base}#{Digits.mod11(Digits.weighted_sum(base, W))}"
    end

    private_class_method :valid_digits?, :build
    private_constant :SHAPE, :MASK, :W
  end
end
