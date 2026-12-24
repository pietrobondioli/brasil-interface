# frozen_string_literal: true

module BrasilInterface
  module Apis
    # The text of an argument: the trim (C-NORM-2), the keys of the domains (C-NORM-3, C-NORM-4) and a UF (C-NORM-9).
    module Text
      # Unicode White_Space (C-NORM-2), as the core gem spells it.
      INNER = /[^\u0009-\u000D \u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000](?:.*[^\u0009-\u000D \u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000])?/m
      UFS = %w[AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO].freeze
      TWO_LETTERS = /\A[A-Za-z]{2}\z/

      module_function

      # `value` without the C-NORM-2 spaces at its ends; "" when it is not valid UTF-8 text, so it fails the check after.
      def trimmed(value)
        Http.text(value).to_s[INNER].to_s
      end

      # C-NORM-8: at most 256 code points, counted before trim. Valid text counts a character once and each byte of
      # invalid text once (DEC-345). Not text is left to the caller.
      def within_cap?(value)
        !value.is_a?(String) || value.dup.force_encoding(Encoding::UTF_8).length <= 256
      end

      # The key of a domain: trimmed, without its `separators`, and of the form `form`. Otherwise the error of `kind`
      # names the field and `rule`, which a value over the cap breaks too (C-NORM-3, C-NORM-4, C-NORM-8, DEC-335).
      def key_of(fn, field, rule, value, form, separators = nil, kind: :invalid_argument)
        raise ApiError.new(kind, fn, rule, "#{fn}: #{field} is over 256 code points", field:) unless within_cap?(value)
        raise ApiError.new(:invalid_input, fn, "C-NORM-1", "#{fn}: #{field} is not valid text", field:) if Http.text(value).nil?

        plain = trimmed(value)
        key = separators ? plain.gsub(separators, "") : plain
        return key if form.match?(key)

        raise ApiError.new(kind, fn, rule, "#{fn}: #{field} has the wrong form", field:)
      end

      # The UF in upper case, or invalid_argument (C-NORM-9).
      def uf_of(fn, value)
        code = trimmed(value)
        return code.upcase if TWO_LETTERS.match?(code) && UFS.include?(code.upcase)

        raise ApiError.bad_argument(fn, "uf", "C-NORM-9", "uf is not one of the 27 codes")
      end
    end
  end
end
