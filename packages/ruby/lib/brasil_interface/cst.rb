# frozen_string_literal: true

module BrasilInterface
  # CST: the ICMS tax situation code, an origin digit (0 to 8) and a code of Table B in force (cst.R1 to R5).
  module Cst
    SHAPE = Normalise::Shape.new(rule: "cst.R5", separators: " ", pattern: /\A[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)\z/, upper: false)

    module_function

    # Return whether `value` is an ICMS CST in force (cst.R5). Never raises because of the value (C-SIG-1).
    def valid?(value)
      !Normalise.canonical(value, SHAPE).nil?
    end

    private_constant :SHAPE
  end
end
