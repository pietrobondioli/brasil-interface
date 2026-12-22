# frozen_string_literal: true

module BrasilInterface
  # NF-e access key: 44 characters, positions 7-18 may be letters, check digit of nfeKey.R5 (nfeKey.R1 to nfeKey.R9).
  module NfeKey
    # The fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7).
    NfeKeyInfo = Data.define(:uf, :year_month, :issuer, :model, :series, :number, :emission_type, :numeric_code, :check_digit)

    SHAPE = Normalise::Shape.new(rule: "nfeKey.R4", separators: " ", pattern: /\A[0-9]{6}[A-Z0-9]{12}[0-9]{26}\z/, upper: true)
    MASK = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd"

    module_function

    # Return whether `value` is a valid NF-e access key: the shape and the check digit of nfeKey.R5.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_digit_ok?(s)
    end

    # Return the 44 characters in groups of four, separated by spaces (nfeKey.R8). Checks the shape, not the check digit (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("nfeKey.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 44-character canonical form (nfeKey.R9). Checks the shape, not the check digit (C-SIG-2).
    def parse(value)
      Normalise.canonical!("nfeKey.parse", value, SHAPE, broken_rule(value))
    end

    # Return the fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7). Raises invalid_check_digit when the check digit is wrong.
    def get_info(value)
      s = Normalise.canonical!("nfeKey.getInfo", value, SHAPE, broken_rule(value))
      raise Error.new(:invalid_check_digit, "nfeKey.getInfo", "nfeKey.R5", "nfeKey.getInfo: check digit does not match") unless check_digit_ok?(s)

      NfeKeyInfo.new(uf: s[0, 2].to_s, year_month: "20#{s[2, 2]}-#{s[4, 2]}", issuer: s[6, 14].to_s, model: s[20, 2].to_s,
        series: s[22, 3].to_s, number: s[25, 9].to_s, emission_type: s[34].to_s, numeric_code: s[35, 8].to_s, check_digit: s[43].to_s)
    end

    # The rule a value that is not an NF-e key breaks first: nfeKey.R1 for the length (and for a value that is not text or
    # is over 256 code points, C-NORM-8), nfeKey.R2 for a symbol, nfeKey.R4 for a letter or digit in the wrong place.
    def broken_rule(value)
      s = Normalise.bounded(value)
      return "nfeKey.R1" if s.nil?

      bare = s.delete(SHAPE.separators).tr("a-z", "A-Z")
      return "nfeKey.R2" if bare.match?(/[^\p{L}\p{N}]/)
      return "nfeKey.R4" if bare.match?(/[^0-9A-Z]/)

      (bare.length == 44) ? "nfeKey.R4" : "nfeKey.R1"
    end

    # The check digit (nfeKey.R5): the first 43 characters weighted from the right, then the 44th must match.
    def check_digit_ok?(s)
      Digits.key_check_digit(s[0, 43].to_s) == s[43].to_s
    end

    private_class_method :broken_rule, :check_digit_ok?
    private_constant :SHAPE, :MASK
  end
end
