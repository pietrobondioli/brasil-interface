# frozen_string_literal: true

module BrasilInterface
  # CPF: Receita Federal number of a natural person (cpf.R1 to cpf.R11).
  module Cpf
    # Fiscal region of a valid CPF (cpf.R6).
    CpfInfo = Data.define(:fiscal_region, :states)

    SHAPE = Normalise::Shape.new(separators: " .-", pattern: /\A[0-9]{11}\z/, upper: false)
    MASK = "ddd.ddd.ddd-dd"
    W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    # Fiscal region (position 9) to UFs, cpf.R6. Regions 5-8 are unconfirmed in the source (DEC-20).
    REGIONS = {
      "0" => %w[RS],
      "1" => %w[DF GO MS MT TO],
      "2" => %w[AC AM AP PA RO RR],
      "3" => %w[CE MA PI],
      "4" => %w[AL PB PE RN],
      "5" => %w[BA SE],
      "6" => %w[MG],
      "7" => %w[ES RJ],
      "8" => %w[SP],
      "9" => %w[PR SC]
    }.transform_values(&:freeze).freeze

    module_function

    # Return whether `value` is a valid CPF.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && valid_digits?(s)
    end

    # Return the mask `ddd.ddd.ddd-dd`, or `***.ddd.ddd-**` when obfuscate is true (cpf.R8).
    def format(value, obfuscate: false)
      Options.check_bool("cpf.format", :obfuscate, obfuscate)
      s = Normalise.canonical!("cpf.format", value, SHAPE)
      Digits.mask(MASK, obfuscate ? "***#{s[3, 6]}**" : s)
    end

    # Return the 11-digit canonical form.
    def parse(value)
      Normalise.canonical!("cpf.parse", value, SHAPE)
    end

    # Return a random valid CPF. Test data only.
    def generate(formatted: false)
      Options.check_bool("cpf.generate", :formatted, formatted)
      s = build
      s = build until valid_digits?(s)
      formatted ? Digits.mask(MASK, s) : s
    end

    # Return the fiscal region of a valid CPF.
    def get_info(value)
      s = Normalise.canonical!("cpf.getInfo", value, SHAPE)
      unless valid_digits?(s)
        raise Error.new(:invalid_check_digit, "cpf.getInfo", "cpf.getInfo: check digits do not match")
      end

      region = s[8]
      CpfInfo.new(fiscal_region: region, states: REGIONS.fetch(region))
    end

    # Both check digits match (R3, R4) and the digits are not all the same (R5).
    def valid_digits?(s)
      !Digits.all_same?(s) && check_digits_ok?(s)
    end

    def check_digits_ok?(s)
      dv1 = Digits.mod11(Digits.weighted_sum(s[0, 9], W1))
      dv2 = Digits.mod11(Digits.weighted_sum(s[0, 10], W2))
      dv1 == Digits.char_value(s[9]) && dv2 == Digits.char_value(s[10])
    end

    def build
      base = Digits.random_chars(9, Digits::DIGITS)
      dv1 = Digits.mod11(Digits.weighted_sum(base, W1))
      "#{base}#{dv1}#{Digits.mod11(Digits.weighted_sum("#{base}#{dv1}", W2))}"
    end
  end
end
