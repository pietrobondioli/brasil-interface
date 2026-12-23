# frozen_string_literal: true

module BrasilInterface
  # Boleto: the barcode and the payment line of a bank slip or a utility bill (boleto.R1 to R22).
  module Boleto
    # What getInfo reads from a slip. A field the slip's type does not have is nil.
    BoletoInfo = Data.define(:type, :bank_code, :currency, :due_date, :amount, :free_field, :segment, :value_type, :reference, :company_id)
    # A value of the right shape: its 44-digit barcode, and whether its check digits match.
    Reading = Data.define(:barcode, :digits_ok)

    # R1, R3, R8: a barcode or a bancario line, or an arrecadacao barcode or line (first digit 8, third 6 to 9).
    SHAPE = Normalise::Shape.new(rule: "boleto.R1", separators: " .-", upper: false,
      pattern: /\A(?:8[0-9][6-9][0-9]{41}(?:[0-9]{4})?|[0-79][0-9]{43}(?:[0-9]{3})?)\z/)
    BARCODE = Normalise::Shape.new(rule: "boleto.R15", separators: " .-", upper: false, pattern: /\A[0-9]{44}\z/)
    BANK_LINE = 47
    SLIP_LINE = 48
    # The three fields of a bancario line that end in a check digit (R6).
    BANK_FIELDS = [0...10, 10...21, 21...32].freeze
    LEADING_ZEROS = /\A0+(?=[0-9])/
    SLIP_BLOCKS = [0, 12, 24, 36].freeze
    # The four blocks of 11 digits of an arrecadacao barcode (R24).
    SLIP_BARCODE_BLOCKS = [0, 11, 22, 33].freeze
    # The first digit of a bancario barcode, never 8 or 9 (R26, DEC-301).
    BANK_FIRST = "01234567"
    BASE = Date.new(1997, 10, 7, Date::GREGORIAN).jd # factor 0 (R13)
    RESTART = Date.new(2025, 2, 22, Date::GREGORIAN).jd # factor 1000 again (R19)
    CYCLE = 9000

    module_function

    # Return whether `value` is a barcode or payment line whose check digits match.
    def valid?(value)
      reading = read(value)
      !reading.nil? && reading.digits_ok
    end

    # Return the barcode of a value: 44 digits, no check digit is checked (R15).
    def parse(value)
      Normalise.canonical!("boleto.parse", value, BARCODE)
    end

    # Return the masked digitable line of a 44-digit barcode (R24, R25). Checks the shape only, not the check digits.
    def format(value)
      s = Normalise.canonical!("boleto.format", value, BARCODE)
      if s.start_with?("8") && !"6789".include?(s[2].to_s)
        raise Error.new(:invalid_input, "boleto.format", "boleto.R8", "boleto.format: the identifier of an arrecadacao barcode is not 6 to 9")
      end

      ld_of(s)
    end

    # A random bancario barcode of 44 digits, or its masked line with `formatted`. Test data only: it passes valid? (R4, R26).
    def generate(formatted: false)
      Options.check_bool("boleto.generate", "formatted", formatted)
      body = Digits.random_chars(1, BANK_FIRST) + Digits.random_chars(2, Digits::DIGITS) + "9" + Digits.random_chars(1, "123456789") + Digits.random_chars(38, Digits::DIGITS)
      barcode = body[0, 4].to_s + bank_dac(body).to_s + body[4..].to_s
      formatted ? ld_of(barcode) : barcode
    end

    # Return what the slip says (R13 to R22). `as_of` is the day the due date is read around.
    def get_info(value, as_of: nil)
      from = window_start(as_of)
      reading = read(value)
      raise failure(:invalid_input, "boleto.R14", "value is not a barcode or a payment line") if reading.nil?
      raise failure(:invalid_check_digit, "boleto.R14", "check digits do not match") unless reading.digits_ok

      barcode = reading.barcode
      return slip_info(barcode) if barcode.start_with?("8")

      bank_code = barcode[0, 3].to_s
      raise failure(:unsupported, "boleto.R17", "the fields of bank 988 are on hold") if bank_code == "988"

      BoletoInfo.new(type: "bancario", bank_code:, currency: barcode[3], due_date: due_date(barcode[5, 4].to_i, from),
        amount: amount_of(barcode[9, 10].to_s), free_field: barcode[19..].to_s, segment: nil, value_type: nil, reference: nil, company_id: nil)
    end

    # The barcode of a value and whether its check digits match, or nil when the shape fails (R1, R3 to R10).
    def read(value)
      s = Normalise.canonical(value, SHAPE)
      return nil if s.nil?

      barcode = barcode_of(s)
      bank = !s.start_with?("8")
      dv_at = bank ? 4 : 3
      rest = barcode[0, dv_at].to_s + barcode[(dv_at + 1)..].to_s
      dv = Digits.char_value(barcode[dv_at].to_s)
      if bank
        fields = (s.length == BANK_LINE) ? BANK_FIELDS.map { |range| s[range].to_s } : [] #: Array[String]
        # R4: where mod 11 gives 0 for the other digits, a bancario DAC is 1.
        Reading.new(barcode:, digits_ok: bank_dac(rest) == dv && parts_ok?(fields, ->(part) { mod10(part) }))
      else
        blocks = (s.length == SLIP_LINE) ? SLIP_BLOCKS.map { |at| s[at, 12].to_s } : [] #: Array[String]
        check = block_check(s)
        Reading.new(barcode:, digits_ok: check.call(rest) == dv && parts_ok?(blocks, check))
      end
    end

    # The 44 digits of the barcode behind a line, or the barcode itself (R6, R10).
    def barcode_of(s)
      if s.length == SLIP_LINE
        SLIP_BLOCKS.map { |at| s[at, 11].to_s }.join
      elsif s.length == BANK_LINE
        s[0, 4].to_s + s[32..].to_s + s[4, 5].to_s + s[10, 10].to_s + s[21, 10].to_s
      else
        s
      end
    end

    # Mod-10 digit, weights 2 and 1 from the right, products above 9 summed by their digits (R5, R9).
    def mod10(s)
      sum = s.reverse.each_char.with_index.sum do |c, i|
        product = Digits.char_value(c) * (i.even? ? 2 : 1)
        (product > 9) ? product - 9 : product
      end
      (10 - sum % 10) % 10
    end

    # Weighted sum with weights 2 to 9 from the right, repeated (R4, R9).
    def cyclic_sum(s)
      Digits.weighted_sum(s, Array.new(s.length) { |i| 2 + ((s.length - 1 - i) % 8) })
    end

    # The DAC of a bancario barcode, from the 43 digits around it: 1 where mod 11 gives 0 (R4).
    def bank_dac(s)
      dac = Digits.mod11(cyclic_sum(s))
      dac.zero? ? 1 : dac
    end

    # The check of the arrecadacao blocks: mod 10 for identifiers 6 and 7, mod 11 for 8 and 9 (R8, R10).
    def block_check(s)
      "67".include?(s[2].to_s) ? ->(part) { mod10(part) } : ->(part) { Digits.mod11(cyclic_sum(part)) }
    end

    # The masked digitable line of a barcode: the bancario layout (R25), or four blocks of an arrecadacao (R24, R25).
    def ld_of(s)
      if s.start_with?("8")
        check = block_check(s)
        SLIP_BARCODE_BLOCKS.map { |at|
          block = s[at, 11].to_s
          "#{block}-#{check.call(block)}"
        }.join(" ")
      else
        a, b, c = [s[0, 4].to_s + s[19, 5].to_s, s[24, 10].to_s, s[34, 10].to_s].map { |field| field + mod10(field).to_s }
        "#{Digits.mask("ddddd.ddddd", a.to_s)} #{Digits.mask("ddddd.dddddd", b.to_s)} #{Digits.mask("ddddd.dddddd", c.to_s)} #{s[4]} #{s[5, 14]}"
      end
    end

    # Every part ends in the digit `check` gives for the rest of it.
    def parts_ok?(parts, check)
      parts.all? { |p| check.call(p[0...-1].to_s) == Digits.char_value(p[-1].to_s) }
    end

    # Digits of centavos as an amount with two decimal places (R16, R22).
    def amount_of(cents)
      "#{cents[0...-2].to_s.sub(LEADING_ZEROS, "")}.#{cents[-2..]}"
    end

    def failure(kind, rule, message)
      Error.new(kind, "boleto.getInfo", rule, "boleto.getInfo: #{message}")
    end

    # The due date of a factor (R13, R18 to R20): the one in the 9000 days that start at `from`, or nil for factor 0.
    def due_date(factor, from)
      return nil if factor.zero?
      raise failure(:invalid_input, "boleto.R20", "the due-date factor is not 0000 or 1000 to 9999") if factor < 1000

      day = from + (factor - (from - BASE)) % CYCLE
      raise Error.bad_argument("boleto.getInfo", "asOf", "boleto.R19", "asOf puts the due date outside years 0001 to 9999") unless IsoDate.in_range?(day)

      IsoDate.iso_date(day)
    end

    # The first day of the window a due date is in: around `as_of`, or the last known cycle (R19).
    def window_start(as_of)
      return RESTART if as_of.nil?

      day = IsoDate.parse_day(as_of)
      raise Error.bad_argument("boleto.getInfo", "asOf", "boleto.R23", "asOf is not an ISO date") if day.nil?

      day - CYCLE / 2 + 1
    end

    # Fields of an arrecadacao barcode (R21, R22).
    def slip_info(barcode)
      segment = barcode[1]
      value_type = barcode[2].to_s
      value = barcode[4, 11].to_s
      is_amount = "68".include?(value_type)
      company_end = (segment == "6") ? 23 : 19
      BoletoInfo.new(type: "arrecadacao", bank_code: nil, currency: nil, due_date: nil,
        amount: is_amount ? amount_of(value) : nil, free_field: barcode[company_end..].to_s, segment:, value_type:,
        reference: is_amount ? nil : value, company_id: barcode[15, company_end - 15].to_s)
    end

    private_class_method :read, :barcode_of, :mod10, :cyclic_sum, :bank_dac, :block_check, :ld_of, :parts_ok?, :amount_of, :failure, :due_date, :window_start, :slip_info
    private_constant :SHAPE, :BARCODE, :BANK_LINE, :SLIP_LINE, :BANK_FIELDS, :LEADING_ZEROS, :SLIP_BLOCKS, :SLIP_BARCODE_BLOCKS, :BANK_FIRST, :BASE, :RESTART, :CYCLE
  end
end
