# frozen_string_literal: true

module BrasilInterface
  # E-mail address by syntax only: the WHATWG "valid e-mail address" (email.R1 to email.R12).
  module Email
    # One domain label: 1 to 63 ASCII letters, digits and hyphens, no hyphen at either end (email.R4).
    LABEL = "[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    # Local part, one `@`, then labels joined by dots (email.R3, R5, R6, R8, R9). `\A` and `\z`, not `^` and `$`.
    PATTERN = /\A[a-zA-Z0-9.!\#\$%&'*+\/=?^_`{|}~-]+@#{LABEL}(?:\.#{LABEL})*\z/

    module_function

    # Return whether `value` is an e-mail address by syntax (email.R1 to email.R9).
    def valid?(value)
      s = Normalise.bounded(value)
      !s.nil? && PATTERN.match?(s)
    end

    private_constant :LABEL, :PATTERN
  end
end
