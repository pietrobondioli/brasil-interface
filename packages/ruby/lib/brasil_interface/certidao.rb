# frozen_string_literal: true

module BrasilInterface
  # CNM, the Código Nacional de Matrícula of a property: 16 digits shown CCCCCC.L.NNNNNNN-DD
  # (certidao.R1 to certidao.R9).
  module Certidao
    # The four fields of a valid CNM (certidao.R8).
    CertidaoInfo = Data.define(:cns, :book, :number, :check_digits)

    SHAPE = Normalise::Shape.new(rule: "certidao.R1", separators: "", pattern: /\A[0-9]{16}\z/, upper: false)
    MASK = "dddddd.d.ddddddd-dd"

    module_function

    # Return the mask `CCCCCC.L.NNNNNNN-DD` (certidao.R6). Checks the shape and the book, not the check digits.
    def format(value)
      Digits.mask(MASK, cnm("certidao.format", value))
    end

    # Return the 16 digits without the mask (certidao.R7). Checks the shape and the book, not the check digits.
    def parse(value)
      cnm("certidao.parse", value)
    end

    # Return the four fields of a valid CNM (certidao.R8). A DD that R4 does not give is invalid_check_digit.
    def get_info(value)
      s = cnm("certidao.getInfo", value)
      unless check_digits(s[0, 14].to_s) == s[14, 2].to_s
        raise Error.new(:invalid_check_digit, "certidao.getInfo", "certidao.R4", "certidao.getInfo: wrong check digits")
      end

      CertidaoInfo.new(cns: s[0, 6].to_s, book: s[6].to_s, number: s[7, 7].to_s, check_digits: s[14, 2].to_s)
    end

    # The 16 digits, with the book checked (certidao.R3). The mask is taken off first (DEC-292).
    def cnm(fn, value)
      text = unmask(value)
      s = Normalise.canonical!(fn, text, SHAPE, broken_rule(text))
      raise Error.new(:invalid_input, fn, "certidao.R3", "#{fn}: the book is not 2 or 3") unless %w[2 3].include?(s[6])

      s
    end

    # The 16 digits when `value` is exactly the mask, separators in their places (DEC-292), else `value` itself.
    def unmask(value)
      text = Normalise.bounded(value)
      return value if text.nil? || text.length != MASK.length
      return value unless text.chars.zip(MASK.chars).all? { |c, m| m == "d" || c == m }

      text.chars.zip(MASK.chars).filter_map { |c, m| c if m == "d" }.join
    end

    # The rule a value that is not a CNM breaks first: certidao.R2 for a character that is neither a letter nor a
    # digit (a separator in the wrong place, a slash, a space), else certidao.R1.
    def broken_rule(value)
      Normalise.bounded(value)&.match?(/[^\p{Alnum}]/) ? "certidao.R2" : "certidao.R1"
    end

    # The check digits DD of the 14-digit number N (certidao.R4): 98 - ((N x 100) mod 97), as two digits.
    def check_digits(n14)
      r = n14.each_char.inject(0) { |acc, c| (acc * 10 + Digits.char_value(c)) % 97 }
      "%02d" % (98 - ((3 * r) % 97))
    end

    private_class_method :unmask, :cnm, :broken_rule, :check_digits
    private_constant :SHAPE, :MASK
  end
end
