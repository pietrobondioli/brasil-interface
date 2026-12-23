# frozen_string_literal: true

module BrasilInterface
  # Text: the first letter in upper case, and no accents on Portuguese letters (text.R1 to R5).
  module Text
    # C-NORM-10: the letters of the table and their upper case. Nothing else changes case.
    UPPER = "abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü".chars.zip("ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ".chars).to_h.freeze
    # C-NORM-10: accents fold to the base letter, the same case. No Unicode normalisation (DEC-77).
    BASE = "áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ".chars.zip("aaaaaceeiooouuAAAAACEEIOOOUU".chars).to_h.freeze

    module_function

    # The first letter in upper case, the rest unchanged. No trim (DEC-271).
    def capitalize(value)
      text_of("text.capitalize", value).sub(/\A./m) { |c| UPPER.fetch(c, c) }
    end

    # The value with the accents of Portuguese letters removed.
    def remove_accents(value)
      text_of("text.removeAccents", value).each_char.map { |c| BASE.fetch(c, c) }.join
    end

    # The value as text, or invalid_input under text.R5 when it is not text or is over 256 code points.
    def text_of(fn, value)
      text = Normalise.text(value)
      raise Error.new(:invalid_input, fn, "text.R5", "#{fn}: value is not text of 256 code points or fewer") if text.nil? || text.length > Normalise::MAX_CODE_POINTS

      text
    end

    private_class_method :text_of
    private_constant :UPPER, :BASE
  end
end
