# frozen_string_literal: true

module BrasilInterface
  # CEP: Correios postal code of 8 digits, shown as 00000-000 (cep.R1 to cep.R8).
  module Cep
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

    # Return a random 8-digit CEP. Test data only (cep.R7, cep.R8).
    def generate(formatted: false)
      Options.check_bool("cep.generate", "formatted", formatted)
      s = Digits.random_chars(8, Digits::DIGITS)
      formatted ? Digits.mask(MASK, s) : s
    end

    # The rule a value that is not a CEP breaks first: cep.R3 for a letter or a digit that is not 0-9, cep.R2 for
    # another character, else cep.R1 (the length). Length 256 and over is cep.R1 too (C-NORM-8).
    def broken_rule(value)
      rest = Normalise.bounded(value).to_s.delete(SHAPE.separators).delete("0-9")
      return "cep.R3" if rest.match?(/\p{Alnum}/)

      rest.empty? ? "cep.R1" : "cep.R2"
    end

    private_class_method :broken_rule
    private_constant :SHAPE, :MASK
  end
end
