# frozen_string_literal: true

require_relative "cest_cest"
require_relative "cest_segments"

module BrasilInterface
  # CEST: the tax substitution code of a product, seven digits, shown as SS.III.SS (cest.R1 to R9).
  module Cest
    CestItem = Data.define(:annex, :item, :ncm, :description)
    CestInfo = Data.define(:cest, :segment, :items)

    SHAPE = Normalise::Shape.new(rule: "cest.R1", separators: ". ", pattern: /\A[0-9]{7}\z/, upper: false,
      steps: Normalise::Steps.new(symbol: "cest.R3", alphabet: "cest.R1", length: "cest.R1", chars: /[0-9]/))
    MASK = "dd.ddd.dd"
    # The rows of each code, built once: the table is already in annex and item order (cest_data.py).
    ROWS_BY_CODE = Tables::CEST_CEST.group_by { |cest, *| cest.delete(".") }.freeze

    module_function

    # Return whether the value is an item in force in the table of 22/12/2026 (cest.R5). Never raises.
    def valid?(value)
      !get(value).nil?
    end

    # Return the record of a code, or nil when it is not an item in force (cest.R4, cest.R5, C-NULL-1). Never raises.
    def get(value)
      key = Normalise.canonical(value, SHAPE)
      return nil if key.nil?

      segment = Tables::CEST_SEGMENTS.to_h[key[0, 2]]
      rows = ROWS_BY_CODE[key]
      return nil if segment.nil? || rows.nil?

      items = rows.map { |_cest, annex, item, ncm, description| CestItem.new(annex: annex, item: item, ncm: ncm.dup, description: description) }
      CestInfo.new(cest: key, segment: segment, items: items)
    end

    # Return the 7 digits as SS.III.SS (cest.R7). Does not check the segment list or the items in force (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cest.format", value, SHAPE))
    end

    # Return the 7-digit canonical form (cest.R8). Does not check the segment list or the items in force (C-SIG-2).
    def parse(value)
      Normalise.canonical!("cest.parse", value, SHAPE)
    end

    private_constant :SHAPE, :MASK, :ROWS_BY_CODE
  end
end
