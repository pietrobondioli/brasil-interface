# frozen_string_literal: true

module BrasilInterface
  # The one error type of the apis package (C-ERR-2, C-ERR-4). `function` is the spec id, e.g. "ibge.listStates".
  # `rule` is the rule that failed, e.g. "bcbSgs.R7", or the convention id of an option or network error, e.g.
  # "C-ERR-2". `field` names the argument, option or record field that is wrong on invalid_argument, and is nil for
  # the other kinds. `retry_after` is the seconds a rate_limited reply asked to wait.
  class ApiError < StandardError
    attr_reader :kind, :function, :rule, :field, :retry_after

    def initialize(kind, function, rule, message, field: nil, retry_after: nil)
      super(message)
      @kind = kind
      @function = function
      @rule = rule
      @field = field
      @retry_after = retry_after
    end

    # The error for a bad argument or option, found before any request (C-ERR-4). Every call names the field and rule.
    def self.bad_argument(function, field, rule, message)
      new(:invalid_argument, function, rule, "#{function}: #{message}", field:)
    end
  end
end
