# frozen_string_literal: true

module BrasilInterface
  # The one error type of the gem (C-ERR-3, C-ERR-4). `kind` is a symbol from C-ERR-1, `function` is the spec id,
  # e.g. "cpf.format". `rule` is the rule that failed, e.g. "cpf.R3", or the convention id of an option or network
  # error, e.g. "C-OPT-2". `field` names the argument, option or record field that is wrong on invalid_argument, and
  # is nil for the other kinds.
  class Error < ArgumentError
    attr_reader :kind, :function, :rule, :field

    def initialize(kind, function, rule, message, field: nil)
      super(message)
      @kind = kind
      @function = function
      @rule = rule
      @field = field
    end

    # The error for a bad argument, option or record field. Every call names the field and the rule (C-ERR-3).
    def self.bad_argument(function, field, rule, message)
      new(:invalid_argument, function, rule, "#{function}: #{message}", field:)
    end
  end
end
