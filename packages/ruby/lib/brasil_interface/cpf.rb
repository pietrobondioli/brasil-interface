# frozen_string_literal: true

module BrasilInterface
  # CPF: Receita Federal number of a natural person (cpf.R1 to cpf.R11).
  module Cpf
    # Fiscal region of a valid CPF (cpf.R6).
    CpfInfo = Data.define(:fiscal_region, :states)

    SHAPE = Normalise::Shape.new(rule: "cpf.R1", separators: " .-", pattern: /\A[0-9]{11}\z/, upper: false,
      steps: Normalise::Steps.new(symbol: "cpf.R2", alphabet: "cpf.R1", length: "cpf.R1", chars: /[0-9]/))
    MASK = "ddd.ddd.ddd-dd"
    W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    module_function

    # Return whether `value` is a valid CPF.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && valid_digits?(s)
    end

    # Return the mask `ddd.ddd.ddd-dd`, or `***.ddd.ddd-**` when obfuscate is true (cpf.R8).
    def format(value, obfuscate: false)
      Options.check_bool("cpf.format", "obfuscate", obfuscate)
      s = Normalise.canonical!("cpf.format", value, SHAPE)
      Digits.mask(MASK, obfuscate ? "***#{s[3, 6]}**" : s)
    end

    # Return the 11-digit canonical form.
    def parse(value)
      Normalise.canonical!("cpf.parse", value, SHAPE)
    end

    # Return a random valid CPF. Test data only.
    def generate(formatted: false)
      Options.check_bool("cpf.generate", "formatted", formatted)
      s = build
      s = build until valid_digits?(s)
      formatted ? Digits.mask(MASK, s) : s
    end

    # Return the fiscal region of a valid CPF (cpf.R6).
    def get_info(value)
      s = Normalise.canonical!("cpf.getInfo", value, SHAPE)
      raise Error.new(:invalid_input, "cpf.getInfo", "cpf.R5", "cpf.getInfo: all digits the same") if Digits.all_same?(s)
      raise Error.new(:invalid_check_digit, "cpf.getInfo", wrong_digit_rule(s), "cpf.getInfo: check digits do not match") unless check_digits_ok?(s)

      region = s[8].to_s
      CpfInfo.new(fiscal_region: region, states: Tables::CPF_REGIONS.fetch(region))
    end

    # Both check digits match (R3, R4) and the digits are not all the same (R5).
    def valid_digits?(s)
      !Digits.all_same?(s) && check_digits_ok?(s)
    end

    # The rule a wrong check digit breaks: cpf.R4 when DV1 is right, else cpf.R3.
    def wrong_digit_rule(s)
      (Digits.mod11(Digits.weighted_sum(s[0, 9].to_s, W1)) == Digits.char_value(s[9].to_s)) ? "cpf.R4" : "cpf.R3"
    end

    def check_digits_ok?(s)
      dv1 = Digits.mod11(Digits.weighted_sum(s[0, 9].to_s, W1))
      dv2 = Digits.mod11(Digits.weighted_sum(s[0, 10].to_s, W2))
      dv1 == Digits.char_value(s[9].to_s) && dv2 == Digits.char_value(s[10].to_s)
    end

    def build
      base = Digits.random_chars(9, Digits::DIGITS)
      dv1 = Digits.mod11(Digits.weighted_sum(base, W1))
      "#{base}#{dv1}#{Digits.mod11(Digits.weighted_sum("#{base}#{dv1}", W2))}"
    end

    private_class_method :valid_digits?, :check_digits_ok?, :wrong_digit_rule, :build
    private_constant :SHAPE, :MASK, :W1, :W2
  end
end
