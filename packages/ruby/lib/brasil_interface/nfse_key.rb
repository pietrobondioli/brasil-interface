# frozen_string_literal: true

module BrasilInterface
  # NFS-e access key: 50 characters, a federal identifier (nfseKey.R5) and the check digit of nfseKey.R8 (nfseKey.R1 to nfseKey.R11).
  module NfseKey
    # The fields of a valid NFS-e access key (nfseKey.R9, nfseKey.R10).
    NfseKeyInfo = Data.define(:municipality_code, :environment, :federal_id_kind, :federal_id, :number, :year_month, :series,
      :random_code, :check_digit)

    SHAPE = Normalise::Shape.new(rule: "nfseKey.R4", separators: " ", upper: true,
      pattern: /\A[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]\z/)

    module_function

    # Return whether `value` is a valid NFS-e access key: the shape, the federal identifier and the check digit.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && federal_id_ok?(s) && check_digit_ok?(s)
    end

    # Return the 50-character canonical form (nfseKey.R11). Checks the shape, not the check digit (C-SIG-2).
    def parse(value)
      canonical_key!("nfseKey.parse", value)
    end

    # Return the fields of a valid NFS-e access key (nfseKey.R9, nfseKey.R10). Raises invalid_check_digit when the check digit is wrong.
    def get_info(value)
      s = canonical_key!("nfseKey.getInfo", value)
      raise Error.new(:invalid_check_digit, "nfseKey.getInfo", "nfseKey.R8", "nfseKey.getInfo: check digit does not match") unless check_digit_ok?(s)

      NfseKeyInfo.new(municipality_code: s[0, 7].to_s, environment: s[7].to_s, federal_id_kind: s[8].to_s, federal_id: s[9, 14].to_s,
        number: s[23, 13].to_s, year_month: "20#{s[36, 2]}-#{s[38, 2]}", series: s[40, 5].to_s, random_code: s[45, 4].to_s,
        check_digit: s[49].to_s)
    end

    # The canonical form, or invalid_input naming the rule the value breaks: the shape (nfseKey.R1 to R4), else the federal
    # identifier (nfseKey.R5).
    def canonical_key!(fn, value)
      s = Normalise.canonical!(fn, value, SHAPE, broken_rule(value))
      raise Error.new(:invalid_input, fn, "nfseKey.R5", "#{fn}: the federal identifier has the wrong shape") unless federal_id_ok?(s)

      s
    end

    # The rule a value that is not an NFS-e key breaks first: nfseKey.R1 for the length (and for a value that is not text or
    # is over 256 code points, C-NORM-8), nfseKey.R2 for a symbol, nfseKey.R4 for a letter or digit in the wrong place.
    def broken_rule(value)
      s = Normalise.bounded(value)
      return "nfseKey.R1" if s.nil?

      bare = s.delete(SHAPE.separators).tr("a-z", "A-Z")
      return "nfseKey.R2" if bare.match?(/[^\p{L}\p{N}]/)
      return "nfseKey.R4" if bare.match?(/[^0-9A-Z]/)

      (bare.length == 50) ? "nfseKey.R4" : "nfseKey.R1"
    end

    # The federal identifier (nfseKey.R5): position 9 is 1 (CPF), then 000 and eleven digits; 2 (CNPJ) needs nothing more.
    def federal_id_ok?(s)
      case s[8]
      when "1" then s.match?(/\A[0-9]{9}000[0-9]{11}/)
      when "2" then true
      else false
      end
    end

    # The check digit (nfseKey.R8): the first 49 characters weighted from the right, then the 50th must match.
    def check_digit_ok?(s)
      Digits.key_check_digit(s[0, 49].to_s) == s[49].to_s
    end

    private_class_method :broken_rule, :federal_id_ok?, :check_digit_ok?, :canonical_key!
    private_constant :SHAPE
  end
end
