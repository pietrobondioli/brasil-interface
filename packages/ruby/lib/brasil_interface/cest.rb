# frozen_string_literal: true

require_relative "cest_cest"
require_relative "cest_segments"

module BrasilInterface
  # CEST: the tax substitution code of a product, seven digits, shown as SS.III.SS (cest.R1 to R9).
  module Cest
    CestItem = Data.define(:annex, :item, :ncm, :description)
    CestInfo = Data.define(:cest, :segment, :items)

    SHAPE = Normalise::Shape.new(rule: "cest.R1", separators: ". ", pattern: /\A[0-9]{7}\z/, upper: false)
    MASK = "dd.ddd.dd"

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
      rows = Tables::CEST_CEST.select { |cest, *| cest.delete(SHAPE.separators) == key }
      return nil if segment.nil? || rows.empty?

      items = rows.group_by { |row| row[1, 2] }.map do |_key, group|
        first = group.first
        CestItem.new(annex: first[1], item: first[2], ncm: group.filter_map { |row| row[3] }, description: first[4])
      end
      CestInfo.new(cest: key, segment: segment, items: items)
    end

    # Return the 7 digits as SS.III.SS (cest.R7). Does not check the segment list or the items in force (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("cest.format", value, SHAPE, broken_rule(value)))
    end

    # Return the 7-digit canonical form (cest.R8). Does not check the segment list or the items in force (C-SIG-2).
    def parse(value)
      Normalise.canonical!("cest.parse", value, SHAPE, broken_rule(value))
    end

    # The rule a value that is not a CEST breaks: cest.R1 for the length, a letter or a value that is not text (C-NORM-8),
    # cest.R3 for another symbol.
    def broken_rule(value)
      s = Normalise.bounded(value)
      return "cest.R1" if s.nil?

      s.delete(SHAPE.separators).match?(/[^\p{L}\p{N}]/) ? "cest.R3" : "cest.R1"
    end

    private_class_method :broken_rule
    private_constant :SHAPE, :MASK
  end
end
