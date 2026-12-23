# frozen_string_literal: true

require_relative "cst_ibs_cbs_cst_ibs_cbs"

module BrasilInterface
  # cstIbsCbs: the CST IBS/CBS code, three digits, with the 18 codes of the SVRS page (cstIbsCbs.R1 to R3).
  module CstIbsCbs
    # The record of a CST IBS/CBS code (cstIbsCbs.R3): the code, the description on the page and the validity dates.
    # valid_until is nil while the code is in force (DEC-245).
    CstIbsCbsInfo = Data.define(:code, :description, :valid_from, :valid_until)

    # C-NORM-3: the ASCII space is the only separator. Any other character is invalid (R1).
    SHAPE = Normalise::Shape.new(rule: "cstIbsCbs.R1", separators: " ", pattern: /\A[0-9]{3}\z/, upper: false)
    BY_CODE = Tables::CST_IBS_CBS_CST_IBS_CBS.to_h do |code, description, valid_from, valid_until|
      [code, CstIbsCbsInfo.new(code: code, description: description, valid_from: valid_from,
        valid_until: valid_until)]
    end.freeze

    module_function

    # Return whether `value` is one of the 18 codes of the table, after R1 (R2).
    def valid?(value)
      !get(value).nil?
    end

    # Return the record of a code, or nil when the value is not one of the 18 codes (R3, C-NULL-1). Never raises.
    def get(value)
      BY_CODE[Normalise.canonical(value, SHAPE)]
    end

    private_constant :SHAPE, :BY_CODE
  end
end
