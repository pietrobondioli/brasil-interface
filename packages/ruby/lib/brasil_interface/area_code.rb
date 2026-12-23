# frozen_string_literal: true

require_relative "area_code_area_codes"

module BrasilInterface
  # AreaCode: the DDD of each municipality, the UFs of each DDD and the DDDs of each UF (areaCode.R1 to R4).
  module AreaCode
    # A DDD and the UFs it covers, as get_info gives it (areaCode.R4). states is sorted, with no repeats.
    AreaCodeInfo = Data.define(:ddd, :states)

    CODE = Normalise::Shape.new(rule: "areaCode.R3", separators: " ", pattern: /\A[0-9]{7}\z/, upper: false)
    DDD = Normalise::Shape.new(rule: "areaCode.R4", separators: " ", pattern: /\A[0-9]{2}\z/, upper: false)

    module_function

    # Return the DDD of the municipality with this IBGE code, or nil (areaCode.R2, R3, C-NULL-1).
    def get_by_municipality_code(code)
      key = Normalise.canonical(code, CODE)
      row = key && Tables::AREA_CODE_AREA_CODES.find { |known, *| known == key }
      row && row[1]
    end

    # Return the DDD with its UFs (areaCode.R1, R4). A value that is not one of the 67 DDDs raises (areaCode.R1).
    def get_info(ddd)
      key = Normalise.canonical!("areaCode.getInfo", ddd, DDD)
      states = Tables::AREA_CODE_AREA_CODES.filter_map { |_code, known, uf| uf if known == key }.uniq.sort
      if states.empty?
        raise Error.new(:invalid_input, "areaCode.getInfo", "areaCode.R1", "areaCode.getInfo: not one of the 67 DDDs")
      end

      AreaCodeInfo.new(ddd: key, states:)
    end

    # Return the DDDs with a current municipality in the UF, sorted (areaCode.R2).
    def list_by_state(uf)
      state = Normalise.uf("areaCode.listByState", uf)
      Tables::AREA_CODE_AREA_CODES.filter_map { |_code, ddd, row_uf| ddd if row_uf == state }.uniq.sort
    end

    private_constant :CODE, :DDD
  end
end
