# frozen_string_literal: true

require "securerandom"

module BrasilInterface
  # Voter ID (titulo de eleitor): 12 digits with UF code and two check digits (voterId.R1 to R14).
  module VoterId
    # UF of issue of a valid voter ID (voterId.R10).
    VoterIdInfo = Data.define(:uf)

    SHAPE = Normalise::Shape.new(rule: "voterId.R1", separators: " ", pattern: /\A[0-9]{12}\z/, upper: false)
    UF_CODES = Tables::VOTER_ID_UF_CODES
    SP_MG = %w[01 02].freeze
    W1 = [2, 3, 4, 5, 6, 7, 8, 9].freeze
    W2 = [7, 8, 9].freeze

    module_function

    # Return whether `value` is a valid voter ID. `strict` removes the SP/MG remainder-0 case.
    def valid?(value, mode: :permissive)
      checked = Options.check_mode("voterId.isValid", mode)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && UF_CODES.key?(s[8, 2].to_s) && checks_ok?(s, checked)
    end

    # Return the 12-digit canonical form.
    def parse(value)
      Normalise.canonical!("voterId.parse", value, SHAPE)
    end

    # Return a random valid voter ID in strict mode, UF 01-28. Test data only.
    def generate
      uf = UF_CODES.keys[SecureRandom.random_number(UF_CODES.size)].to_s
      head = "#{Digits.random_chars(8, Digits::DIGITS)}#{uf}"
      dv1 = accepted(Digits.weighted_sum(head[0, 8].to_s, W1), uf, :strict).first
      dv2 = accepted(Digits.weighted_sum("#{head[8, 2]}#{dv1}", W2), uf, :strict).first
      "#{head}#{dv1}#{dv2}"
    end

    # Return the UF of issue of a valid voter ID. Checked in permissive mode (voterId.R11).
    def get_info(value)
      s = Normalise.canonical!("voterId.getInfo", value, SHAPE)
      raise Error.new(:invalid_input, "voterId.getInfo", "voterId.R4", "voterId.getInfo: UF code is outside 01-28") unless UF_CODES.key?(s[8, 2].to_s)

      unless checks_ok?(s, :permissive)
        raise Error.new(:invalid_check_digit, "voterId.getInfo", "voterId.R8", "voterId.getInfo: check digits do not match")
      end

      VoterIdInfo.new(uf: UF_CODES.fetch(s[8, 2].to_s))
    end

    # Digits accepted for a remainder of `total` (R7): remainder 10 gives 0; remainder 0 gives 0 or 1
    # for SP and MG (1 only in strict mode); any other remainder gives itself.
    def accepted(total, uf, mode)
      r = total % Digits::MODULUS
      if r == Digits::MODULUS - 1
        [0]
      elsif r.zero? && SP_MG.include?(uf)
        (mode == :strict) ? [1] : [0, 1]
      else
        [r]
      end
    end

    # DV1 and DV2 match in `mode` (R5, R6). DV2 uses DV1 as written.
    def checks_ok?(s, mode)
      uf = s[8, 2].to_s
      accepted(Digits.weighted_sum(s[0, 8].to_s, W1), uf, mode).include?(Digits.char_value(s[10].to_s)) &&
        accepted(Digits.weighted_sum(s[8, 3].to_s, W2), uf, mode).include?(Digits.char_value(s[11].to_s))
    end

    private_class_method :accepted, :checks_ok?
    private_constant :SHAPE, :UF_CODES, :SP_MG, :W1, :W2
  end
end
