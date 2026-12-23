# frozen_string_literal: true

require_relative "cep_cep_ranges"

module BrasilInterface
  # CEP: Correios postal code of 8 digits, shown as 00000-000 (cep.R1 to cep.R22).
  module Cep
    # The UF that owns a CEP's range: its 2-letter abbreviation (sigla), as get_state gives it (cep.R19).
    CepState = Data.define(:uf)

    SHAPE = Normalise::Shape.new(rule: "cep.R1", separators: " .-", pattern: /\A[0-9]{8}\z/, upper: false)
    MASK = "ddddd-ddd"

    module_function

    # Return whether `value` has the shape of a CEP (cep.R5).
    def valid?(value)
      !Normalise.canonical(value, SHAPE).nil?
    end

    # Return the mask `00000-000` (cep.R6).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cep.format", value, SHAPE, broken_rule(value)))
    end

    # Return the canonical CEP: 8 digits, no mask (cep.R16).
    def parse(value)
      Normalise.canonical!("cep.parse", value, SHAPE, broken_rule(value))
    end

    # Return the UF that owns the CEP's range (cep.R19). A wrong shape raises invalid_input (cep.R18), 00000000 to
    # 00999999 raises out_of_range (cep.R21) and a range with no UF raises unsupported (cep.R20).
    def get_state(value)
      key = Normalise.canonical!("cep.getState", value, SHAPE, broken_rule(value))
      if key < "01000000"
        raise Error.new(:out_of_range, "cep.getState", "cep.R21", "cep.getState: 00000000 to 00999999 is out of range")
      end

      # The table covers 01000000 to 99999999 with no gap (cep.R22), so one row always matches.
      uf = Tables::CEP_CEP_RANGES.filter_map { |start, finish, row_uf| row_uf if key.between?(start, finish) }.first.to_s
      if uf.empty?
        raise Error.new(:unsupported, "cep.getState", "cep.R20", "cep.getState: no UF for this CEP range")
      end

      CepState.new(uf:)
    end

    # Return a random 8-digit CEP. Test data only (cep.R7, cep.R8).
    def generate(formatted: false)
      Options.check_bool("cep.generate", "formatted", formatted)
      s = Digits.random_chars(8, Digits::DIGITS)
      formatted ? Digits.mask(MASK, s) : s
    end

    # The rule a value that is not a CEP breaks first, in the order of the steps: cep.R2 for a character that is
    # neither a letter nor a digit, cep.R3 for a letter or digit that is not 0-9, else cep.R1 (the length). Length 256
    # and over is cep.R1 too (C-NORM-8).
    def broken_rule(value)
      rest = Normalise.bounded(value).to_s.delete(SHAPE.separators)
      return "cep.R2" if rest.match?(/[^\p{Alnum}]/)
      return "cep.R3" unless rest.delete("0-9").empty?

      "cep.R1"
    end

    private_class_method :broken_rule
    private_constant :SHAPE, :MASK
  end
end
