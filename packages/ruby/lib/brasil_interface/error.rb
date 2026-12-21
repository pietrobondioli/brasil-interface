# frozen_string_literal: true

module BrasilInterface
  # The one error type of the gem (C-ERR-3, C-ERR-4). `kind` is a symbol from C-ERR-1, `function` is the spec id,
  # e.g. "cpf.format". `rule` is nil: nothing fills it yet. `field` names the argument, option or record field
  # that is wrong on invalid_argument, and is nil for the other kinds.
  class Error < ArgumentError
    attr_reader :kind, :function, :rule, :field

    def initialize(kind, function, message, field: nil)
      super(message)
      @kind = kind
      @function = function
      @rule = nil
      @field = field
    end

    # The error for a bad argument, option or record field. Every call names the field (C-ERR-3).
    def self.bad_argument(function, field, message)
      new(:invalid_argument, function, "#{function}: #{message}", field:)
    end
  end
end
