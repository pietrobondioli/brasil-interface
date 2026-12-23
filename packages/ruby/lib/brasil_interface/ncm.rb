# frozen_string_literal: true

require_relative "ncm_ncm"

module BrasilInterface
  # NCM: the goods nomenclature item, eight digits shown as NNNN.NN.NN, with the 10,516 items of the Siscomex file
  # (ncm.R1 to R3).
  module Ncm
    # C-NORM-3: the dot and the space are removed, at any position. Every value of the wrong shape breaks R1 (DEC-242).
    SHAPE = Normalise::Shape.new(rule: "ncm.R1", separators: ". ", pattern: /\A[0-9]{8}\z/, upper: false)
    MASK = "dddd.dd.dd"
    ITEMS = Tables::NCM_NCM.to_h { |(code)| [code.delete("."), true] }.freeze

    module_function

    # Return whether `value` is one of the 10,516 items of the table, after R1 (R2).
    def valid?(value)
      ITEMS.key?(Normalise.canonical(value, SHAPE))
    end

    # Return the item as NNNN.NN.NN (R3). Raises invalid_input for a value of the wrong shape. Does not check the table.
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("ncm.format", value, SHAPE))
    end

    # Return the 8-digit form (R3). Raises invalid_input for a wrong shape. The table is not checked.
    def parse(value)
      Normalise.canonical!("ncm.parse", value, SHAPE)
    end

    private_constant :SHAPE, :MASK, :ITEMS
  end
end
