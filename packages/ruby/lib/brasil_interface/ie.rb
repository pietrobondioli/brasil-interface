# frozen_string_literal: true

module BrasilInterface
  # IE: state registration of a taxpayer, SP only (ie.R1 to R8).
  module Ie
    # Separators are listed with the dash last: in the middle it would make a range of characters.
    SHAPE = Normalise::Shape.new(rule: "ie.R2", separators: " ./-", pattern: /\AP?[0-9]{12}\z/, upper: true)
    COMMERCIAL_LENGTH = 12
    COMMERCIAL_MASK = "ddd.ddd.ddd.ddd"
    RURAL_MASK = "d-dddddddd.d/ddd"
    W1 = [1, 3, 4, 5, 6, 7, 8, 10].freeze
    W2 = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2].freeze

    module_function

    # Return whether `value` is a valid IE of `uf`. `mode` is checked but changes nothing: both SP forms are current (R8).
    def valid?(value, uf, mode: :permissive)
      Options.check_mode("ie.isValid", mode)
      require_supported("ie.isValid", uf)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_digits_ok?(s)
    end

    def format(value, uf)
      require_supported("ie.format", uf)
      s = Normalise.canonical!("ie.format", value, SHAPE)
      Digits.mask((s.length == COMMERCIAL_LENGTH) ? COMMERCIAL_MASK : RURAL_MASK, s)
    end

    def parse(value, uf)
      require_supported("ie.parse", uf)
      Normalise.canonical!("ie.parse", value, SHAPE)
    end

    # Return a random valid SP registration, commercial form (R10). Test data only. Without `uf`, draws a supported UF
    # (today SP). Checks `formatted` first, then the UF: invalid_argument for a code that is not one of the 27,
    # unsupported for one other than SP.
    def generate(uf: nil, formatted: false)
      Options.check_bool("ie.generate", "formatted", formatted)
      require_supported("ie.generate", uf) unless uf.nil?
      head = Digits.random_chars(8, Digits::DIGITS)
      s = "#{head}#{digit(head, W1)}#{Digits.random_chars(2, Digits::DIGITS)}"
      full = "#{s}#{digit(s, W2)}"
      formatted ? Digits.mask(COMMERCIAL_MASK, full) : full
    end

    # The UF is one whose rules are written: SP (R1). Runs before the value is read (C-SIG-1).
    def require_supported(fn, uf)
      raise Error.new(:unsupported, fn, "ie.R1", "#{fn}: only SP has rules") unless Normalise.uf(fn, uf) == "SP"
    end

    def check_digits_ok?(s)
      if s.length == COMMERCIAL_LENGTH
        digit(s, W1) == Digits.char_value(s[8].to_s) && digit(s, W2) == Digits.char_value(s[11].to_s)
      else
        digit(s[1..].to_s, W1) == Digits.char_value(s[9].to_s)
      end
    end

    # The last digit of the sum mod 11, so remainder 10 gives 0 (R3, R4, R5). The weights cover the first characters.
    def digit(chars, weights)
      (Digits.weighted_sum(chars[0, weights.length].to_s, weights) % 11) % 10
    end

    private_class_method :require_supported, :check_digits_ok?, :digit
    private_constant :SHAPE, :COMMERCIAL_LENGTH, :COMMERCIAL_MASK, :RURAL_MASK
  end
end
