# frozen_string_literal: true

module BrasilInterface
  # Vehicle plate: Mercosul `LLLNLNN` or the older `LLLNNNN` (licensePlate.R1 to licensePlate.R13).
  module LicensePlate
    # The plate format of a plate: "mercosul" or "legacy" (licensePlate.R9).
    Format = Data.define(:format)

    SHAPE = Normalise::Shape.new(rule: "licensePlate.R1", separators: " -", upper: true,
      pattern: /\A(?:[A-Z]{3}[0-9][A-Z][0-9]{2}|[A-Z]{3}[0-9]{4})\z/)
    MERCOSUL = /\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/
    # Each plate format as its positions, L a letter and N a digit (licensePlate.R4, R5).
    PATTERNS = {mercosul: "LLLNLNN", legacy: "LLLNNNN"}.freeze
    LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    # The digit 0 to 9 in position 5 becomes this letter in a Mercosul plate (licensePlate.R10).
    DIGIT_TO_LETTER = "ABCDEFGHIJ"

    module_function

    # Return whether `value` is a plate of either format (licensePlate.R6).
    def valid?(value)
      !Normalise.canonical(value, SHAPE).nil?
    end

    # Return the display mask: `AAA-1111` for a legacy plate, `AAA1A11` for a Mercosul one (licensePlate.R8).
    def format(value)
      display_mask(Normalise.canonical!("licensePlate.format", value, SHAPE, broken_rule(value)))
    end

    # Return the canonical form (7 characters, uppercase, no separator) of a plate valid under R6, no mask (licensePlate.R14).
    def parse(value)
      Normalise.canonical!("licensePlate.parse", value, SHAPE, broken_rule(value))
    end

    # Return the plate format of a valid plate (licensePlate.R9).
    def get_format(value)
      Format.new(format: format_name(Normalise.canonical!("licensePlate.getFormat", value, SHAPE, broken_rule(value))))
    end

    # Return the Mercosul form of a plate. A Mercosul plate comes back unchanged (licensePlate.R10, R11).
    def convert_to_mercosul(value)
      s = Normalise.canonical!("licensePlate.convertToMercosul", value, SHAPE, broken_rule(value))
      s.match?(MERCOSUL) ? s : "#{s[0, 4]}#{DIGIT_TO_LETTER[Digits.char_value(s[4].to_s)]}#{s[5, 2]}"
    end

    # Return a random plate of `plateFormat`, Mercosul by default. Test data only (licensePlate.R13).
    def generate(formatted: false, plate_format: :mercosul)
      Options.check_bool("licensePlate.generate", "formatted", formatted)
      Options.check_choice("licensePlate.generate", "plateFormat", plate_format, PATTERNS.keys)
      s = PATTERNS.fetch(plate_format).each_char.map { |kind| Digits.random_chars(1, (kind == "L") ? LETTERS : Digits::DIGITS) }.join
      formatted ? display_mask(s) : s
    end

    # The rule a value that is not a plate breaks first, in ts order: R2 for a character that is neither a letter
    # nor a digit (anywhere in the value), R3 for a letter or digit that is not ASCII, R1 for the length, else R4.
    def broken_rule(value)
      bare = Normalise.bounded(value).to_s.delete(SHAPE.separators)
      return "licensePlate.R2" if bare.match?(/[^\p{L}\p{N}]/)
      return "licensePlate.R3" if bare.match?(/[^A-Za-z0-9]/)

      (bare.length == 7) ? "licensePlate.R4" : "licensePlate.R1"
    end

    # The legacy plate gets its hyphen after the letters (licensePlate.R8).
    def display_mask(s)
      s.match?(MERCOSUL) ? s : "#{s[0, 3]}-#{s[3, 4]}"
    end

    # "mercosul" for a canonical Mercosul plate, "legacy" for any other valid one (licensePlate.R9).
    def format_name(s)
      s.match?(MERCOSUL) ? "mercosul" : "legacy"
    end

    private_class_method :broken_rule, :display_mask, :format_name
    private_constant :SHAPE, :MERCOSUL, :PATTERNS, :LETTERS, :DIGIT_TO_LETTER
  end
end
