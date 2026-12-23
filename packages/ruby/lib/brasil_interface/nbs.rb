# frozen_string_literal: true

require_relative "nbs_codes"

module BrasilInterface
  # NBS: the national services nomenclature code, N.NNNN.NN.NN, with the 915 codes of the table (nbs.R1 to R4).
  module Nbs
    # A NBS code, as get gives it (C-NULL-1). The title is the one printed on the code's row (nbs.R3).
    NbsInfo = Data.define(:code, :title)

    # C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1 (R1, R4).
    SHAPE = Normalise::Shape.new(rule: "nbs.R4", separators: ". ", pattern: /\A1[0-9]{8}\z/, upper: false)
    MASK = "d.dddd.dd.dd"

    module_function

    # Return whether `value` is one of the 915 codes of the table (nbs.R2).
    def valid?(value)
      !get(value).nil?
    end

    # Return the code in the N.NNNN.NN.NN form (nbs.R4). Raises invalid_input for a value of the wrong shape.
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("nbs.format", value, SHAPE))
    end

    # Return the nine-digit canonical form (nbs.R4). Does not check the table.
    def parse(value)
      Normalise.canonical!("nbs.parse", value, SHAPE)
    end

    # Return the record of a code, or nil when the value is not one of the 915 codes (C-NULL-1). Never raises.
    def get(value)
      key = Normalise.canonical(value, SHAPE)
      row = Tables::NBS_CODES.find { |code, _title| code == key }
      row && NbsInfo.new(code: row[0], title: row[1])
    end

    private_constant :SHAPE, :MASK
  end
end
