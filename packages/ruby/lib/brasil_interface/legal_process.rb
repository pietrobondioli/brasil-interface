# frozen_string_literal: true

require "securerandom"

module BrasilInterface
  # LegalProcess: CNJ unified number of a court case, 20 digits with two check digits (legalProcess.R1 to R9).
  module LegalProcess
    # Separators (C-NORM-3): hyphen, dot and space. `/` is not a separator.
    SHAPE = Normalise::Shape.new(rule: "legalProcess.R1", separators: "-. ", pattern: /\A[0-9]{20}\z/, upper: false,
      steps: Normalise::Steps.new(symbol: "legalProcess.R2", alphabet: "legalProcess.R1", length: "legalProcess.R1", chars: /[0-9]/))
    MASK = "ddddddd-dd.dddd.d.dd.dddd"

    # The parts of a valid number, every field text with its leading zeros (legalProcess.R11).
    LegalProcessInfo = Data.define(:sequence, :check_digits, :year, :branch, :court, :unit)

    module_function

    # Return whether `value` is a CNJ number with correct check digits (legalProcess.R1 to R5). Never raises because of
    # the value; a non-string value gives false.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && check_ok?(s)
    end

    # Return the mask `NNNNNNN-DD.AAAA.J.TR.OOOO`. Checks the shape only, not the check digits (legalProcess.R8).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("legalProcess.format", value, SHAPE))
    end

    # Return the 20 canonical digits. Checks the shape only, not the check digits (legalProcess.R10).
    def parse(value)
      Normalise.canonical!("legalProcess.parse", value, SHAPE)
    end

    # Return the parts of a valid number (legalProcess.R11). Raises invalid_input for the wrong shape, and
    # invalid_check_digit (legalProcess.R4) when the mod 97 check fails.
    def get_info(value)
      s = Normalise.canonical!("legalProcess.getInfo", value, SHAPE)
      raise Error.new(:invalid_check_digit, "legalProcess.getInfo", "legalProcess.R4", "legalProcess.getInfo: check digits do not match") unless check_ok?(s)

      LegalProcessInfo.new(sequence: s[0, 7].to_s, check_digits: s[7, 2].to_s, year: s[9, 4].to_s,
        branch: s[13, 1].to_s, court: s[14, 2].to_s, unit: s[16, 4].to_s)
    end

    # Return a number with correct check digits. The 18 base digits are uniform random and DD is 98 minus the
    # remainder. Test data only.
    def generate(formatted: false)
      Options.check_bool("legalProcess.generate", "formatted", formatted)
      base = Digits.random_chars(18, Digits::DIGITS)
      dd = (98 - mod97("#{base}00")).to_s.rjust(2, "0")
      s = "#{base[0, 7]}#{dd}#{base[7..]}"
      formatted ? Digits.mask(MASK, s) : s
    end

    # The check (legalProcess.R4): the digits as NNNNNNN AAAA J TR OOOO DD, one number, whose mod 97 is 1.
    def check_ok?(s)
      mod97(rotated(s)) == 1
    end

    # The digits as NNNNNNN AAAA J TR OOOO DD, one number.
    def rotated(s)
      "#{s[0, 7]}#{s[9..]}#{s[7, 2]}"
    end

    # Ruby integers are exact, so the remainder needs no digit-by-digit reduction.
    def mod97(digits)
      digits.to_i % 97
    end

    private_class_method :check_ok?, :rotated, :mod97
    private_constant :SHAPE, :MASK
  end
end
