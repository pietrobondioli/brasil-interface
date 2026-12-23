# frozen_string_literal: true

module BrasilInterface
  # Currency: amounts as text, in reais with two centavos (currency.R1 to R23).
  module Currency
    # Index 0 is empty, so a word is found by its number.
    UNITS = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"].freeze
    TENS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"].freeze
    HUNDREDS = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"].freeze
    # One each class of three digits, from the billions down: the word for one, and what follows the words of any other count.
    CLASSES = [["um bilhão", " bilhões"], ["um milhão", " milhões"], ["mil", " mil"], ["um", ""]].freeze
    MAX_DIGITS = 12 # R16: below one trillion
    AMOUNT = /\A0*(?<whole>[0-9]+)(?:\.(?<cents>[0-9]{1,2}))?\z/
    # The display form (R20): optional "R$ ", whole reais with optional dots, a comma, two digits.
    DISPLAY = /\A(?:R\$ )?(?<whole>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),(?<cents>[0-9]{2})\z/
    GROUPED = /\A(?:R\$ )?[0-9.]+,[0-9]{2}\z/
    LEADING_ZEROS = /\A0+(?=[0-9])/
    THOUSANDS = /\B(?=(?:[0-9]{3})+\z)/

    module_function

    # Return the amount as R$ with a dot between thousands and a comma before the centavos (R1, R2).
    def format(value)
      whole, cents = amount_of("currency.format", value)
      "R$ #{whole.gsub(THOUSANDS, ".")},#{cents}"
    end

    # Return the amount in words (R9 to R19). `fourteen` picks the word for 14.
    def convert_to_words(value, fourteen: :quatorze)
      fn = "currency.convertToWords"
      fourteen = Options.check_choice(fn, "fourteen", fourteen, %i[quatorze catorze])
      whole, cents = amount_of(fn, value)
      raise Error.new(:out_of_range, fn, "currency.R16", "#{fn}: value is one trillion or more") if whole.length > MAX_DIGITS

      parts = [] #: Array[String]
      parts << "#{whole_words(whole, fourteen)} #{(whole == "1") ? "real" : "reais"}" unless whole == "0"
      parts << "#{small_words(cents.to_i, fourteen)} #{(cents == "01") ? "centavo" : "centavos"}" unless cents == "00"
      parts.empty? ? "zero reais" : parts.join(" e ")
    end

    # The canonical amount of a display amount: "R$ 1.234,56" is "1234.56" (R20 to R23).
    def parse(value)
      fn = "currency.parse"
      raise Error.new(:invalid_input, fn, "currency.R20", "#{fn}: value is not text") if Normalise.text(value).nil?

      s = Normalise.bounded(value)
      raise Error.new(:invalid_input, fn, "currency.R23", "#{fn}: value is over 256 code points") if s.nil?

      match = DISPLAY.match(s)
      if match.nil?
        rule = "currency.R20"
        rule = "currency.R21" if GROUPED.match?(s)
        rule = "currency.R23" if s.include?("-")
        raise Error.new(:invalid_input, fn, rule, "#{fn}: value is not an amount like R$ 1.234,56")
      end
      "#{match[:whole].delete(".").sub(LEADING_ZEROS, "")}.#{match[:cents]}"
    end

    # The whole and the centavos of an amount, the centavos always two digits.
    def amount_of(fn, value)
      match = AMOUNT.match(Normalise.bounded(value) || "")
      raise Error.new(:invalid_input, fn, "currency.R1", "#{fn}: value is not an amount like 1234.5") if match.nil?

      [match[:whole], match[:cents].to_s.ljust(2, "0")]
    end

    # 1 to 999 in words.
    def small_words(n, fourteen)
      return "cem" if n == 100

      words = (n >= 100) ? [HUNDREDS.fetch(n / 100)] : [] #: Array[String]
      rest = n % 100
      if rest == 14
        words << fourteen.to_s
      elsif rest >= 20
        words.push(TENS.fetch(rest / 10), UNITS.fetch(rest % 10))
      else
        words << UNITS.fetch(rest)
      end
      words.reject(&:empty?).join(" e ")
    end

    # A whole number of reais in words, from 1 (R9 to R13).
    def whole_words(whole, fourteen)
      padded = whole.rjust(MAX_DIGITS, "0")
      words = +""
      CLASSES.each_with_index do |names, i|
        finish = 3 * i + 3
        n = padded[finish - 3, 3].to_i
        next unless n.positive?

        is_last = padded[finish..].to_i.zero?
        joiner = (is_last && (n < 100 || n % 100 == 0)) ? " e " : " "
        words << joiner unless words.empty?
        words << ((n == 1) ? names.fetch(0) : "#{small_words(n, fourteen)}#{names.fetch(1)}")
      end
      padded.end_with?("000000") ? "#{words} de" : words
    end

    private_class_method :amount_of, :small_words, :whole_words
    private_constant :UNITS, :TENS, :HUNDREDS, :CLASSES, :MAX_DIGITS, :AMOUNT, :THOUSANDS
  end
end
