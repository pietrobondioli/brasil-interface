# frozen_string_literal: true

module BrasilInterface
  # Input normalisation shared by every domain (C-NORM-2 to C-NORM-9).
  module Normalise
    # One identifier's shape: the separators to drop, the pattern the result must match,
    # whether ASCII letters fold to upper case first, and the rule a value of the wrong shape breaks.
    Shape = Data.define(:separators, :pattern, :upper, :rule)

    MAX_CODE_POINTS = 256 # C-NORM-8

    # Unicode White_Space (C-NORM-2), spelled out. Ruby strip also removes NUL, and U+FEFF is not in this list.
    WHITE_SPACE = "\u0009-\u000D \u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000"
    # From the first character that is not a space to the last one, in linear time.
    INNER = /[^#{WHITE_SPACE}](?:.*[^#{WHITE_SPACE}])?/m
    SPACES = /[#{WHITE_SPACE}]+/

    UFS = %w[AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO].freeze # C-NORM-9
    TWO_LETTERS = /\A[A-Za-z]{2}\z/
    # The accented letters that fold, by base letter (C-NORM-10).
    ACCENTS = {"a" => "áàâãäÁÀÂÃÄ", "c" => "çÇ", "e" => "éêÉÊ", "i" => "íÍ", "o" => "óôõÓÔÕ", "u" => "úüÚÜ"}.freeze
    BASE = ACCENTS.flat_map { |base, letters| letters.each_char.map { |c| [c, base] } }.to_h.freeze

    module_function

    # `value` as valid UTF-8 text, or nil when it is not a string of valid UTF-8 (C-NORM-1).
    def text(value)
      return nil unless value.is_a?(String)

      utf8 = value.dup.force_encoding(Encoding::UTF_8)
      utf8 if utf8.valid_encoding?
    end

    # `value` without the C-NORM-2 spaces at its ends, or nil when it is not text.
    def trim(value)
      raw = text(value)
      raw && raw[INNER].to_s
    end

    # `trim`, or nil when `value` is over 256 code points, counted before the trim (C-NORM-8).
    def bounded(value)
      raw = text(value)
      raw[INNER].to_s unless raw.nil? || raw.length > MAX_CODE_POINTS
    end

    # `value` trimmed, with each run of spaces as one ASCII space (C-NORM-2).
    def collapse(value)
      trim(value)&.gsub(SPACES, " ")
    end

    # Two names in the form they are compared in: one space between words, no accents, ASCII lower case (C-NORM-10).
    # nil when `value` is not text.
    def fold(value)
      text = collapse(value)
      text && text.tr("A-Z", "a-z").each_char.map { |c| BASE.fetch(c, c) }.join
    end

    # Return the canonical form of `value`, or nil when it is not a string of that shape.
    def canonical(value, shape)
      trimmed = bounded(value)
      return nil if trimmed.nil?

      bare = trimmed.delete(shape.separators)
      folded = shape.upper ? bare.tr("a-z", "A-Z") : bare
      folded.match?(shape.pattern) ? folded : nil
    end

    # Like canonical, but raise invalid_input naming `fn` and the rule the value breaks (the shape's by default).
    def canonical!(fn, value, shape, rule = shape.rule)
      canonical(value, shape) || raise(Error.new(:invalid_input, fn, rule, "#{fn}: value has the wrong shape"))
    end

    # The canonical UF of a UF argument or option, or invalid_argument naming `rule` (C-NORM-9 by default).
    def uf(fn, value, rule = "C-NORM-9")
      code = trim(value) || ""
      return code.upcase if TWO_LETTERS.match?(code) && UFS.include?(code.upcase)

      raise Error.bad_argument(fn, "uf", rule, "uf is not one of the 27 codes")
    end

    private_constant :ACCENTS, :BASE
  end
end
