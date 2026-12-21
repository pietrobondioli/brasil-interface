# frozen_string_literal: true

module BrasilInterface
  # The one error type of the apis package (C-ERR-2, C-ERR-4). `function` is the spec id, e.g. "ibge.listStates".
  class ApiError < ArgumentError
    attr_reader :kind, :function, :retry_after

    # `retry_after` is the seconds a rate_limited reply asked to wait, when it said so.
    def initialize(kind, function, message, retry_after: nil)
      super(message)
      @kind = kind
      @function = function
      @retry_after = retry_after
    end
  end
end
