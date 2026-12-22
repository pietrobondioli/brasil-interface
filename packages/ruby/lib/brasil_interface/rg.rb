# frozen_string_literal: true

module BrasilInterface
  # RG: state identity number. SP, RJ and MG have a check digit (rg.R1 to rg.R10); other UFs are checked by shape only.
  module Rg
    # The UFs with a check digit rule (DEC-56).
    CHECKED = %w[SP RJ MG].freeze
    # The shape of each UF's RG (rg.R2, R4, R6). The separators are `.`, `-` and space only, not `/` (rg.R1).
    SHAPES = {
      "SP" => Normalise::Shape.new(rule: "rg.R2", separators: " .-", pattern: /\A[0-9]{8}[0-9X]\z/, upper: true),
      "RJ" => Normalise::Shape.new(rule: "rg.R4", separators: " .-", pattern: /\A[0-9]{8}\z/, upper: true),
      "MG" => Normalise::Shape.new(rule: "rg.R6", separators: " .-", pattern: /\AM?[0-9]{8}\z/, upper: true)
    }.freeze
    OTHER = Normalise::Shape.new(rule: "rg.R8", separators: " .-", pattern: /\A[0-9A-Z]+\z/, upper: true)
    MASKS = {"SP" => "dd.ddd.ddd-d", "RJ" => "d.ddd.ddd-d"}.freeze
    SP_WEIGHTS = [2, 3, 4, 5, 6, 7, 8, 9].freeze
    RJ_WEIGHTS = [2, 1, 2, 1, 2, 1, 2].freeze
    # The SP check character, indexed by (11 - r) mod 11: 11 gives 0 and 10 gives X (rg.R3).
    SP_CHECKS = "0123456789X"

    module_function

    # Return whether `value` is a valid RG of `uf`: the shape, and for SP, RJ and MG the check digit when
    # `check_digit` is true. Another UF with `check_digit` true raises unsupported (rg.R9). A bad value is false.
    def valid?(value, uf, check_digit: true)
      check = flag("rg.isValid", "checkDigit", "rg.R9", check_digit)
      code = uf_code("rg.isValid", uf)
      raise Error.new(:unsupported, "rg.isValid", "rg.R9", "rg.isValid: #{code} has no check digit rule") if check && !CHECKED.include?(code)

      s = canonical(value, code)
      !s.nil? && (!check || check_ok?(code, s))
    end

    # Return the RG of `uf` with its mask: SP `dd.ddd.ddd-d`, RJ `d.ddd.ddd-d`, MG and other UFs unmasked.
    # Checks the shape, not the check digit (C-SIG-2).
    def format(value, uf)
      code = uf_code("rg.format", uf)
      s = canonical!("rg.format", value, code)
      MASKS.key?(code) ? Digits.mask(MASKS.fetch(code), s) : s
    end

    # Return the canonical RG of `uf` (MG with its `M`). Checks the shape, not the check digit (C-SIG-2).
    def parse(value, uf)
      canonical!("rg.parse", value, uf_code("rg.parse", uf))
    end

    # Return a random RG of SP, RJ or MG with its check digit, of `uf` when given. Masked when `formatted`
    # (rg.R10). Test data only.
    def generate(uf: nil, formatted: false)
      formatted = flag("rg.generate", "formatted", "rg.R10", formatted)
      code = uf.nil? ? CHECKED.sample : generated_uf(uf)
      s = random_value(code)
      (formatted && MASKS.key?(code)) ? Digits.mask(MASKS.fetch(code), s) : s
    end

    # The canonical form of `value` for `code`, or nil when its shape is wrong. MG always gets its `M` (rg.R6).
    def canonical(value, code)
      s = Normalise.canonical(value, SHAPES.fetch(code, OTHER))
      return s unless s && code == "MG"

      "M#{s.delete_prefix("M")}"
    end

    # Like canonical, but raise invalid_input naming the rule of the UF's shape.
    def canonical!(fn, value, code)
      canonical(value, code) || raise(Error.new(:invalid_input, fn, SHAPES.fetch(code, OTHER).rule, "#{fn}: value has the wrong shape"))
    end

    # The check character of the base digits of `code`: SP by rg.R3, RJ and MG by rg.R5 and R7.
    def check_char(code, base)
      (code == "SP") ? SP_CHECKS[(11 - Digits.weighted_sum(base, SP_WEIGHTS) % 11) % 11].to_s : rj_check(base)
    end

    # Whether the last character of the canonical `s` is the check character of its base digits (rg.R3, R5, R7).
    def check_ok?(code, s)
      digits = s.delete_prefix("M")
      digits[-1] == check_char(code, digits[0...-1].to_s)
    end

    # The RJ and MG check digit (rg.R5): each product of digit and weight counts as its two digits, summed.
    def rj_check(base)
      sum = base.each_char.with_index.sum do |c, i|
        product = Digits.char_value(c) * RJ_WEIGHTS.fetch(i)
        product / 10 + product % 10
      end
      ((10 - sum % 10) % 10).to_s
    end

    # Return the flag, or raise invalid_argument naming `rule` unless it is true or false.
    def flag(fn, field, rule, value)
      return value if [true, false].include?(value)

      raise Error.bad_argument(fn, field, rule, "#{field} must be true or false")
    end

    # The canonical UF of a UF argument: trimmed and folded, one of the 27 codes (rg.R1).
    def uf_code(fn, value)
      code = Normalise.trim(value).to_s.tr("a-z", "A-Z")
      return code if Normalise::UFS.include?(code)

      raise Error.bad_argument(fn, "uf", "rg.R1", "uf is not one of the 27 codes")
    end

    # The UF of a generated value: SP, RJ or MG (rg.R10).
    def generated_uf(uf)
      code = uf_code("rg.generate", uf)
      return code if CHECKED.include?(code)

      raise Error.new(:unsupported, "rg.generate", "rg.R10", "rg.generate: only SP, RJ and MG are generated")
    end

    # A random value of `code` with its check character (rg.R2 to R7).
    def random_value(code)
      base = Digits.random_chars((code == "SP") ? 8 : 7, Digits::DIGITS)
      s = "#{base}#{check_char(code, base)}"
      (code == "MG") ? "M#{s}" : s
    end

    private_class_method :canonical, :canonical!, :check_char, :check_ok?, :rj_check, :flag, :uf_code,
      :generated_uf, :random_value
    private_constant :CHECKED, :SHAPES, :OTHER, :MASKS, :SP_WEIGHTS, :RJ_WEIGHTS, :SP_CHECKS
  end
end
