# frozen_string_literal: true

module BrasilInterface
  # Passport: the Brazilian passport number printed in the booklet, 2 letters then 6 digits, with no check digit
  # (passport.R1 to R7). The MRZ checksum is not checked (passport.R4).
  module Passport
    SHAPE = Normalise::Shape.new(rule: "passport.R1", separators: " ", pattern: /\A[A-Z]{2}[0-9]{6}\z/, upper: true)
    LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    module_function

    # Return whether `value` is a passport number: two letters, then six digits (passport.R1, R2, R6).
    def valid?(value) = !Normalise.canonical(value, SHAPE).nil?

    # Return the 8-character form, in upper case, with no spaces (passport.R1, R2, R5).
    def format(value) = canonical!("passport.format", value)

    # Return the 8-character form of a passport number (passport.R1, R2, R5).
    def parse(value) = canonical!("passport.parse", value)

    # Return two random letters and six random digits. Test data only (passport.R7).
    def generate = Digits.random_chars(2, LETTERS) + Digits.random_chars(6, Digits::DIGITS)

    # The canonical form, or invalid_input naming the rule the value breaks.
    def canonical!(fn, value)
      Normalise.canonical(value, SHAPE) || raise(Error.new(:invalid_input, fn, broken_rule(value), "#{fn}: value has the wrong shape"))
    end

    # passport.R1 (length 8 and six digits) is checked first, so passport.R2 (letter positions) is named only when R1
    # holds. Called only for a value that is not valid.
    def broken_rule(value)
      text = Normalise.bounded(value).to_s.delete(" ").tr("a-z", "A-Z")
      text.match?(/\A..[0-9]{6}\z/m) ? "passport.R2" : "passport.R1"
    end

    private_class_method :canonical!, :broken_rule
    private_constant :SHAPE, :LETTERS
  end
end
