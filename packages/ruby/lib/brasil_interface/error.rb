# frozen_string_literal: true

module BrasilInterface
  # The one error type of the gem (C-ERR-3, C-ERR-4). `kind` is a symbol from C-ERR-1,
  # `function` is the spec id, e.g. "cpf.format".
  class Error < ArgumentError
    attr_reader :kind, :function

    def initialize(kind, function, message)
      super(message)
      @kind = kind
      @function = function
    end
  end
end
