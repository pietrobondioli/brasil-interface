# frozen_string_literal: true

module BrasilInterface
  # Whole numbers in words: 1205 is "mil duzentos e cinco" (number.R1 to R11).
  module Number
    UNITS = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"].freeze
    TENS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"].freeze
    HUNDREDS = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"].freeze
    HUNDREDS_FEMININE = ["", "cento", "duzentas", "trezentas", "quatrocentas", "quinhentas", "seiscentas", "setecentas", "oitocentas", "novecentas"].freeze
    # The classes, largest first: a power of ten, the word for one and the scale word of any other count (R4, R7).
    CLASSES = [[1_000_000_000, "um bilhão", " bilhões"], [1_000_000, "um milhão", " milhões"], [1_000, "mil", " mil"], [1, "", ""]].freeze #: Array[[Integer, String, String]]
    MAX_DIGITS = 12 # R10: below 10^12
    DIGITS = /\A[0-9]+\z/
    LEADING_ZEROS = /\A0+(?=[0-9])/

    module_function

    # Return the whole number in words (R1 to R11). `fourteen` picks the word for 14, `gender` the feminine forms (R8, R9).
    def convert_to_words(value, gender: :masculine, fourteen: :quatorze)
      fn = "number.convertToWords"
      gender = Options.check_choice(fn, "gender", gender, %i[masculine feminine])
      fourteen = Options.check_choice(fn, "fourteen", fourteen, %i[quatorze catorze])
      digits = digits_of(value).sub(LEADING_ZEROS, "")
      raise Error.new(:out_of_range, fn, "number.R10", "#{fn}: value is ten to the twelfth or more") if digits.length > MAX_DIGITS
      return "zero" if digits == "0"

      words_of(digits.to_i, gender, fourteen)
    end

    # The trimmed digits of a value, or invalid_input: R2 for a value over the cap, R1 for any other wrong value.
    def digits_of(value)
      fn = "number.convertToWords"
      trimmed = Normalise.bounded(value)
      if trimmed.nil?
        rule = Normalise.text(value).nil? ? "number.R1" : "number.R2"
        raise Error.new(:invalid_input, fn, rule, "#{fn}: value is not digits")
      end
      raise Error.new(:invalid_input, fn, "number.R1", "#{fn}: value is not digits") unless DIGITS.match?(trimmed)

      trimmed
    end

    # The words of a whole number from 1 to 10^12 - 1, with the joins of R6.
    def words_of(n, gender, fourteen)
      groups = CLASSES.filter_map do |(power, one, plural)|
        value = n / power % 1_000
        next if value.zero?

        scale = (power <= 1_000) ? gender : :masculine
        text = "#{class_words(value, scale, fourteen)}#{plural}"
        [value, (value == 1 && !one.empty?) ? one : text]
      end #: Array[[Integer, String]]
      words = +""
      groups.each_with_index do |(value, text), k|
        words << ((k == groups.length - 1 && (value < 100 || value % 100 == 0)) ? " e " : " ") if k.positive?
        words << text
      end
      words
    end

    # A class of value 1 to 999 in words (R5).
    def class_words(value, gender, fourteen)
      return "cem" if value == 100

      hundreds, rest = value.divmod(100)
      words = [] #: Array[String]
      words << ((gender == :feminine) ? HUNDREDS_FEMININE : HUNDREDS).fetch(hundreds) if hundreds.positive?
      if rest >= 20
        words << TENS.fetch(rest / 10)
        words << unit_word(rest % 10, gender, fourteen) if (rest % 10).positive?
      elsif rest.positive?
        words << unit_word(rest, gender, fourteen)
      end
      words.join(" e ")
    end

    # One word for 1 to 19 (R5, R8, R9).
    def unit_word(n, gender, fourteen)
      return fourteen.to_s if n == 14
      return ((n == 1) ? "uma" : "duas") if gender == :feminine && [1, 2].include?(n)

      UNITS.fetch(n)
    end

    private_class_method :digits_of, :words_of, :class_words, :unit_word
    private_constant :UNITS, :TENS, :HUNDREDS, :HUNDREDS_FEMININE, :CLASSES, :MAX_DIGITS, :DIGITS, :LEADING_ZEROS
  end
end
