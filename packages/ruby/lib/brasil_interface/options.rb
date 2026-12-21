# frozen_string_literal: true

module BrasilInterface
  # Option values shared by the domains (C-MODE-1, C-OPT-2).
  module Options
    MODES = %i[permissive strict].freeze

    module_function

    # Return `value` when it is one of `allowed`, or raise invalid_argument for any other value.
    def check_choice(fn, name, value, allowed)
      allowed.find { |a| a == value } || raise(Error.new(:invalid_argument, fn, "#{fn}: #{name} must be one of #{allowed.join(", ")}"))
    end

    # Return the mode, or raise invalid_argument for any other value.
    def check_mode(fn, mode)
      check_choice(fn, :mode, mode, MODES)
    end

    # Return the flag, or raise invalid_argument unless it is true or false.
    def check_bool(fn, name, flag)
      return flag == true if [true, false].include?(flag)

      raise Error.new(:invalid_argument, fn, "#{fn}: #{name} must be true or false")
    end
  end
end
