# frozen_string_literal: true

module BrasilInterface
  # CNPJ: company number, numeric or alphanumeric (cnpj.R1 to cnpj.R14).
  module Cnpj
    SHAPE = Normalise::Shape.new(rule: "cnpj.R1", separators: " ./-", pattern: /\A[0-9A-Z]{12}[0-9]{2}\z/, upper: true)
    MASK = "dd.ddd.ddd/dddd-dd"
    W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    module_function

    # Return whether `value` is a valid CNPJ.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_digits_ok?(s)
    end

    # Return the mask `dd.ddd.ddd/dddd-dd`.
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cnpj.format", value, SHAPE))
    end

    # Return the 14-character canonical form.
    def parse(value)
      Normalise.canonical!("cnpj.parse", value, SHAPE)
    end

    # Return a random valid CNPJ. Test data only.
    def generate(formatted: false)
      Options.check_bool("cnpj.generate", "formatted", formatted)
      base = Digits.random_chars(12, Digits::ALNUM_UPPER)
      dv1 = Digits.mod11(Digits.weighted_sum(base, W1))
      s = "#{base}#{dv1}#{Digits.mod11(Digits.weighted_sum("#{base}#{dv1}", W2))}"
      formatted ? Digits.mask(MASK, s) : s
    end

    def check_digits_ok?(s)
      dv1 = Digits.mod11(Digits.weighted_sum(s[0, 12].to_s, W1))
      dv2 = Digits.mod11(Digits.weighted_sum(s[0, 13].to_s, W2))
      dv1 == Digits.char_value(s[12].to_s) && dv2 == Digits.char_value(s[13].to_s)
    end

    private_class_method :check_digits_ok?
    private_constant :SHAPE, :MASK
  end
end
