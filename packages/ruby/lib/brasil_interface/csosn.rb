# frozen_string_literal: true

module BrasilInterface
  # CSOSN: the tax situation code of the Simples Nacional, one of the 10 codes of Annex III-A (csosn.R1 to R5).
  module Csosn
    SHAPE = Normalise::Shape.new(rule: "csosn.R3", separators: " ", pattern: /\A(?:101|102|103|201|202|203|300|400|500|900)\z/, upper: false)

    module_function

    # Return whether `value` is one of the 10 CSOSN codes of Annex III-A (csosn.R5). Never raises because of the value (C-SIG-1).
    def valid?(value)
      !Normalise.canonical(value, SHAPE).nil?
    end

    private_constant :SHAPE
  end
end
