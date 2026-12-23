# frozen_string_literal: true

module BrasilInterface
  # Option values shared by the domains (C-MODE-1, C-OPT-2). A nil option is not given.
  module Options
    MODES = %i[permissive strict].freeze

    module_function

    # Return `value` when it is one of `allowed`, the first one when it is nil (DEC-334), or raise invalid_argument.
    def check_choice(fn, field, value, allowed)
      return allowed.first if value.nil?

      allowed.find { |a| a == value } || raise(Error.bad_argument(fn, field, "C-OPT-2", "#{field} must be one of #{allowed.join(", ")}"))
    end

    # Return the mode, or raise invalid_argument for any other value.
    def check_mode(fn, mode)
      check_choice(fn, "mode", mode, MODES)
    end

    # Return the flag, false when it is nil (DEC-334), or raise invalid_argument unless it is true or false.
    def check_bool(fn, field, flag)
      return false if flag.nil?
      return flag == true if [true, false].include?(flag)

      raise Error.bad_argument(fn, field, "C-OPT-2", "#{field} must be true or false")
    end
  end
end
