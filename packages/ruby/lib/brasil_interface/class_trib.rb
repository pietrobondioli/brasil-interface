# frozen_string_literal: true

require_relative "class_trib_class_trib"

module BrasilInterface
  # classTrib: the cClassTrib code, six digits, with the 173 codes of the SVRS page (classTrib.R1 to R3).
  module ClassTrib
    # The record of a cClassTrib code (classTrib.R3): the code, the description on the page and the CST.
    ClassTribInfo = Data.define(:code, :description, :cst)

    # C-NORM-3: the ASCII space is the only separator. Any other character is invalid (R1).
    SHAPE = Normalise::Shape.new(rule: "classTrib.R1", separators: " ", pattern: /\A[0-9]{6}\z/, upper: false)
    BY_CODE = Tables::CLASS_TRIB_CLASS_TRIB.to_h do |code, description, cst|
      [code, ClassTribInfo.new(code: code, description: description, cst: cst)]
    end.freeze

    module_function

    # Return whether `value` is one of the 173 codes of the table, after R1 (R2).
    def valid?(value)
      !get(value).nil?
    end

    # Return the record of a code, or nil when the value is not one of the 173 codes (R3, C-NULL-1). Never raises.
    def get(value)
      BY_CODE[Normalise.canonical(value, SHAPE)]
    end

    private_constant :SHAPE, :BY_CODE
  end
end
