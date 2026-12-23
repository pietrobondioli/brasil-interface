# frozen_string_literal: true

module BrasilInterface
  # Iban: the Brazilian IBAN, BR, 25 digits, the account type and the holder, 29 characters (iban.R1 to iban.R7).
  module Iban
    # The parts of a valid IBAN, as `get_info` gives them (C-NULL-2).
    IbanInfo = Data.define(:ispb, :branch, :account, :account_type, :holder)

    SHAPE = Normalise::Shape.new(rule: "iban.R1", separators: " ", pattern: /\ABR[0-9]{25}[0-9A-Z]{2}\z/, upper: true)
    MASK = "dddd dddd dddd dddd dddd dddd dddd d"
    PAIR_RANGE = (2..98) # iban.R3: the check pair
    # The parts of the 29 characters, in order, and the rule a wrong one breaks (DEC-338).
    PARTS = [["BR", "iban.R2"], ["[0-9]{2}", "iban.R3"], ["[0-9]{8}", "iban.R5"], ["[0-9]{5}", "iban.R6"],
      ["[0-9]{10}", "iban.R7"], ["[0-9A-Z]", "iban.R8"], ["[0-9A-Z]", "iban.R9"]].freeze #: Array[[String, String]]

    module_function

    # Return whether `value` is a Brazilian IBAN with the right check pair and mod-97 check (iban.R1, R3, R4).
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_ok?(s)
    end

    # Return the canonical form in groups of four, separated by a space.
    def format(value) = Digits.mask(MASK, canonical!("iban.format", value))

    # Return the 29-character canonical form. No check digits.
    def parse(value) = canonical!("iban.parse", value)

    # Return the ISPB, branch, account, account type and holder of a valid IBAN.
    def get_info(value)
      s = canonical!("iban.getInfo", value)
      unless check_ok?(s)
        raise Error.new(:invalid_check_digit, "iban.getInfo", pair_in_range?(s) ? "iban.R4" : "iban.R3",
          "iban.getInfo: wrong check digits")
      end

      IbanInfo.new(ispb: s[4, 8].to_s, branch: s[12, 5].to_s, account: s[17, 10].to_s, account_type: s[27].to_s,
        holder: s[28..].to_s)
    end

    # The canonical IBAN, or invalid_input naming the length (iban.R1) or the first part that breaks.
    def canonical!(fn, value)
      Normalise.canonical(value, SHAPE) || raise(Error.new(:invalid_input, fn, broken_rule(value), "#{fn}: value has the wrong shape"))
    end

    # The rule of a value of the wrong shape: the length (iban.R1), else the first part that breaks (iban.R2 to R9).
    def broken_rule(value)
      s = Normalise.folded(value, SHAPE).to_s
      return "iban.R1" if s.length != 29

      shape = ""
      PARTS.find { |part, _rule| !s.match?(/\A#{shape += part}/) }.to_a.last || "iban.R1"
    end

    def pair_in_range?(s) = PAIR_RANGE.cover?(s[2, 2].to_i)

    def check_ok?(s) = pair_in_range?(s) && mod97(s) == 1

    # The number mod 97 of the IBAN moved to the end, each letter as A=10 to Z=35 (R4).
    def mod97(s)
      rotated = s[4..].to_s + "BR" + s[2, 2].to_s
      digits = rotated.each_char.map { |c| c.match?(/[A-Z]/) ? (c.ord - 55).to_s : c }.join
      digits.to_i % 97
    end

    private_class_method :canonical!, :broken_rule, :pair_in_range?, :check_ok?, :mod97
    private_constant :SHAPE, :MASK, :PAIR_RANGE, :PARTS
  end
end
