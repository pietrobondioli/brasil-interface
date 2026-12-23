# frozen_string_literal: true

module BrasilInterface
  # Isbn: the ISBN-13, 13 digits with the 978 or 979 prefix and a check digit (isbn.R1 to isbn.R4). ISBN-10 is out
  # (DEC-115).
  module Isbn
    # The parts of a valid ISBN-13, as `get_info` gives them (C-NULL-2).
    IsbnInfo = Data.define(:canonical, :prefix, :check_digit)

    SHAPE = Normalise::Shape.new(rule: "isbn.R1", separators: "- ", pattern: /\A[0-9]{13}\z/, upper: false)
    WEIGHTS = Array.new(12) { |i| i.even? ? 1 : 3 }.freeze # isbn.R4: weights 1 and 3 from the left

    module_function

    # Return whether `value` is an ISBN-13 with a 978 or 979 prefix and the right check digit (isbn.R1 to R4).
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && prefix_ok?(s) && check_ok?(s)
    end

    # Return the 13 digits with no separators. Checks the prefix (R3), not the check digit (C-SIG-2).
    def format(value) = checked("isbn.format", value)

    # Return the 13-digit canonical form. Checks the prefix (R3), not the check digit (C-SIG-2).
    def parse(value) = checked("isbn.parse", value)

    # Return the canonical form, the prefix and the check digit. Raises on a prefix other than 978 or 979 (R3)
    # or a wrong check digit (R4).
    def get_info(value)
      s = shaped("isbn.getInfo", value)
      unless prefix_ok?(s)
        raise Error.new(:invalid_input, "isbn.getInfo", "isbn.R3", "isbn.getInfo: prefix is not 978 or 979")
      end
      unless check_ok?(s)
        raise Error.new(:invalid_check_digit, "isbn.getInfo", "isbn.R4", "isbn.getInfo: wrong check digit")
      end

      IsbnInfo.new(canonical: s, prefix: s[0, 3].to_s, check_digit: s[12].to_s)
    end

    # The canonical 13 digits, or invalid_input naming isbn.R2 for a character that is neither a digit nor a separator,
    # and isbn.R1 for the length, a non-text or a value over the cap (C-NORM-8).
    def shaped(fn, value)
      bare = Normalise.bounded(value)&.delete(SHAPE.separators)
      rule = bare&.match?(/[^0-9]/) ? "isbn.R2" : SHAPE.rule
      Normalise.canonical!(fn, value, SHAPE, rule)
    end

    def checked(fn, value)
      s = shaped(fn, value)
      raise Error.new(:invalid_input, fn, "isbn.R3", "#{fn}: prefix is not 978 or 979") unless prefix_ok?(s)

      s
    end

    def prefix_ok?(s) = s.start_with?("978", "979")

    def check_ok?(s) = Digits.char_value(s[12].to_s) == check_digit(s)

    # The check digit of the first 12 digits: (10 - S mod 10) mod 10 (R4).
    def check_digit(s) = (10 - Digits.weighted_sum(s[0, 12].to_s, WEIGHTS) % 10) % 10

    private_class_method :shaped, :checked, :prefix_ok?, :check_ok?, :check_digit
    private_constant :SHAPE, :WEIGHTS
  end
end
