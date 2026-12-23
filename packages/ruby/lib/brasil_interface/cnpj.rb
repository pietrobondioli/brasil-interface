# frozen_string_literal: true

module BrasilInterface
  # CNPJ: company number, numeric or alphanumeric (cnpj.R1 to cnpj.R14).
  module Cnpj
    SHAPE = Normalise::Shape.new(rule: "cnpj.R1", separators: " ./-", pattern: /\A[0-9A-Z]{12}[0-9]{2}\z/, upper: true,
      steps: Normalise::Steps.new(symbol: "cnpj.R2", alphabet: "cnpj.R1", length: "cnpj.R1", chars: /[A-Z0-9]/))
    MASK = "dd.ddd.ddd/dddd-dd"
    W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    # Root (positions 1-8), branch (9-12) and check digits (13-14) of a CNPJ (cnpj.R12).
    CnpjInfo = Data.define(:root, :branch, :check_digits)

    module_function

    # Return whether `value` is a valid CNPJ.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && wrong_digit_rule(s).nil?
    end

    # Return the root, branch and check digits of a valid CNPJ (cnpj.R12). Raises invalid_input for the wrong shape,
    # and invalid_check_digit naming R5 or R6 when a check digit is wrong.
    def get_info(value)
      s = Normalise.canonical!("cnpj.getInfo", value, SHAPE)
      rule = wrong_digit_rule(s)
      raise Error.new(:invalid_check_digit, "cnpj.getInfo", rule, "cnpj.getInfo: check digits do not match") unless rule.nil?

      CnpjInfo.new(root: s[0, 8].to_s, branch: s[8, 4].to_s, check_digits: s[12, 2].to_s)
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

    # The rule of the first wrong check digit (cnpj.R5, then R6), or nil when both match.
    def wrong_digit_rule(s)
      return "cnpj.R5" unless Digits.mod11(Digits.weighted_sum(s[0, 12].to_s, W1)) == Digits.char_value(s[12].to_s)
      return "cnpj.R6" unless Digits.mod11(Digits.weighted_sum(s[0, 13].to_s, W2)) == Digits.char_value(s[13].to_s)

      nil
    end

    private_class_method :wrong_digit_rule
    private_constant :SHAPE, :MASK
  end
end
