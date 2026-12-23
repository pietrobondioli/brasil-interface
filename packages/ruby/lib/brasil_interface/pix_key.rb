# frozen_string_literal: true

require_relative "pix_key_area_codes"

module BrasilInterface
  # Pix key by format only: phone, e-mail, CPF, CNPJ or random key (pixKey.R1 to R9). DEC-302 to DEC-304.
  module PixKey
    # What getInfo returns for a valid key: `phone`, `email`, `cpf`, `cnpj` or `random`.
    PixKeyInfo = Data.define(:type)
    # A key that passes its format has a type; a key that does not has the rule it fails.
    Reading = Data.define(:type, :rule)

    DDDS = Tables::PIX_KEY_AREA_CODES.map(&:first).freeze # R2: strict mode, DEC-65
    PHONE = /\A\+55[1-9]{2}9[0-9]{8}\z/
    # DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own.
    EMAIL = /\A[\x21-\x7E]+\z/
    EMAIL_MAX = 77
    CPF = /\A[0-9]{11}\z/
    CNPJ = /\A[0-9A-Z]{14}\z/
    RANDOM = /\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\z/
    CPF_DV1 = [10, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    CPF_DV2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    CNPJ_DV1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze
    CNPJ_DV2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    module_function

    # Return whether `value` is a Pix key of one of the five types, by format (pixKey.R1 to R9). Never raises for a value.
    def valid?(value)
      !reading(value).type.nil?
    end

    # Return the type of a key that is valid by format. Raise invalid_input with the rule the value fails otherwise.
    def get_info(value)
      r = reading(value)
      raise Error.new(:invalid_input, "pixKey.getInfo", r.rule.to_s, "pixKey.getInfo: the value is not a Pix key") if r.type.nil?

      PixKeyInfo.new(type: r.type)
    end

    # The type of the value when it passes its format, or the rule it fails (R1 to R6, R9).
    def reading(value)
      s = Normalise.bounded(value)
      return Reading.new(type: nil, rule: "pixKey.R1") if s.nil?

      if s.start_with?("+")
        return Reading.new(type: "phone", rule: nil) if PHONE.match?(s) && DDDS.include?(s[3, 2])

        return Reading.new(type: nil, rule: "pixKey.R2")
      end
      return email_reading(s) if s.include?("@")

      case s.length
      when 11 then cpf_ok?(s) ? Reading.new(type: "cpf", rule: nil) : Reading.new(type: nil, rule: "pixKey.R4")
      when 14 then cnpj_ok?(s) ? Reading.new(type: "cnpj", rule: nil) : Reading.new(type: nil, rule: "pixKey.R5")
      when 36 then RANDOM.match?(s) ? Reading.new(type: "random", rule: nil) : Reading.new(type: nil, rule: "pixKey.R6")
      else Reading.new(type: nil, rule: "pixKey.R1")
      end
    end

    # R3, R9: exactly one "@" with a part on each side, then printable ASCII of at most 77 characters.
    def email_reading(s)
      parts = s.split("@", -1)
      return Reading.new(type: nil, rule: "pixKey.R9") if parts.length != 2 || parts.any?(&:empty?)
      return Reading.new(type: "email", rule: nil) if EMAIL.match?(s) && s.length <= EMAIL_MAX

      Reading.new(type: nil, rule: "pixKey.R3")
    end

    # R4: 11 digits, not all the same, with the two check digits of a CPF (R3 to R5). DEC-303.
    def cpf_ok?(s)
      CPF.match?(s) && !Digits.all_same?(s) &&
        Digits.mod11(Digits.weighted_sum(s[0, 9].to_s, CPF_DV1)) == Digits.char_value(s[9].to_s) &&
        Digits.mod11(Digits.weighted_sum(s[0, 10].to_s, CPF_DV2)) == Digits.char_value(s[10].to_s)
    end

    # R5: 14 characters `0-9` and `A-Z`, with the two check digits of a CNPJ (R5, R6). DEC-303.
    def cnpj_ok?(s)
      CNPJ.match?(s) &&
        Digits.mod11(Digits.weighted_sum(s[0, 12].to_s, CNPJ_DV1)) == Digits.char_value(s[12].to_s) &&
        Digits.mod11(Digits.weighted_sum(s[0, 13].to_s, CNPJ_DV2)) == Digits.char_value(s[13].to_s)
    end

    private_class_method :reading, :email_reading, :cpf_ok?, :cnpj_ok?
    private_constant :Reading, :DDDS, :PHONE, :EMAIL, :EMAIL_MAX, :CPF, :CNPJ, :RANDOM, :CPF_DV1, :CPF_DV2, :CNPJ_DV1, :CNPJ_DV2
  end
end
