# frozen_string_literal: true

require "securerandom"

module BrasilInterface
  # Phone: Brazilian phone number under the Anatel plan, DDD and subscriber (phone.R1 to phone.R12).
  module Phone
    # Separators (C-NORM-3): hyphen, parentheses and space. `+` is never a separator (phone.R2).
    SHAPE = Normalise::Shape.new(rule: "phone.R1", separators: "-() ", pattern: /\A[0-9]{10,11}\z/, upper: false)
    DDDS = Tables::PHONE_AREA_CODES.keys.freeze
    FIXED_MASK = "dd dddd-dddd"
    MOBILE_MASK = "dd ddddd-dddd"

    module_function

    # Return whether `value` is a valid phone number: a DDD from the table and a subscriber of the right shape
    # (phone.R1 to R6, R8). Never raises because of the value; a non-string value gives false.
    def valid?(value)
      s = Normalise.canonical(value, SHAPE)
      !s.nil? && DDDS.include?(s[0, 2]) && subscriber_ok?(s)
    end

    # Return `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile). Checks the shape and the subscriber rule, not the DDD (phone.R10).
    def format(value)
      s = canonical!("phone.format", value)
      raise Error.new(:invalid_input, "phone.format", (s.length == 11) ? "phone.R4" : "phone.R5", "phone.format: subscriber shape is wrong") unless subscriber_ok?(s)

      Digits.mask((s.length == 11) ? MOBILE_MASK : FIXED_MASK, s)
    end

    # Return a mobile number: a random DDD from the table and a subscriber starting with 9. Test data only.
    def generate(formatted: false)
      Options.check_bool("phone.generate", "formatted", formatted)
      s = "#{DDDS[SecureRandom.random_number(DDDS.length)]}9#{Digits.random_chars(8, Digits::DIGITS)}"
      formatted ? Digits.mask(MOBILE_MASK, s) : s
    end

    # Remove a leading `+55` and the blanks after it (phone.R9). Any other value comes back trimmed and unchanged.
    # Raises invalid_input for an empty value, or one with nothing left after `+55`.
    def remove_international_dialing_code(value)
      t = Normalise.bounded(value).to_s
      rest = t.start_with?("+55") ? Normalise.trim(t[3..]).to_s : t
      raise Error.new(:invalid_input, "phone.removeInternationalDialingCode", "phone.R9", "phone.removeInternationalDialingCode: value is empty or nothing is left after +55") if rest.empty?

      rest
    end

    # The canonical form, or invalid_input naming phone.R2 for a `+` and phone.R1 for any other shape error.
    def canonical!(fn, value)
      s = Normalise.canonical(value, SHAPE)
      return s unless s.nil?

      rule = Normalise.text(value)&.include?("+") ? "phone.R2" : "phone.R1"
      raise Error.new(:invalid_input, fn, rule, "#{fn}: value has the wrong shape")
    end

    # The subscriber rule of the canonical form: 9 digits starting 7-9 (phone.R4), or 8 digits starting 2-6 (phone.R5).
    def subscriber_ok?(s)
      (s.length == 11) ? %w[7 8 9].include?(s[2]) : %w[2 3 4 5 6].include?(s[2])
    end

    private_class_method :canonical!, :subscriber_ok?
    private_constant :SHAPE, :DDDS, :FIXED_MASK, :MOBILE_MASK
  end
end
