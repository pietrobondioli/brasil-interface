# frozen_string_literal: true

require_relative "municipality_area_codes"
require_relative "municipality_municipalities"

module BrasilInterface
  # Municipality: the IBGE code, name and UF of each Brazilian municipality (municipality.R1 to R11).
  module Municipality
    # A municipality, as getByCode gives it (C-NULL-1).
    MunicipalityInfo = Data.define(:code, :name, :uf)

    CODE = Normalise::Shape.new(rule: "municipality.R1", separators: "", pattern: /\A[0-9]{7}\z/, upper: false)
    DDD = Normalise::Shape.new(rule: "municipality.R11", separators: "", pattern: /\A[0-9]{2}\z/, upper: false)

    module_function

    # Return the municipality with this code, or nil (municipality.R1, R2).
    def get_by_code(code)
      key = Normalise.canonical(code, CODE)
      row = Tables::MUNICIPALITY_MUNICIPALITIES.find { |known, _name, _uf| known == key }
      row && MunicipalityInfo.new(code: row[0], name: row[1], uf: row[2])
    end

    # Return the code of the municipality named `name` in `uf`, or nil (municipality.R3 to R8).
    def get_code_by_name(name, uf)
      state = Normalise.uf("municipality.getCodeByName", uf)
      wanted = Normalise.bounded(name)
      return nil if wanted.nil? || wanted.empty?

      key = Normalise.fold(wanted)
      row = Tables::MUNICIPALITY_MUNICIPALITIES.find do |_code, known, row_uf|
        row_uf == state && Normalise.fold(known) == key
      end
      row&.first
    end

    # Return every municipality, in code order (municipality.R10).
    def list
      Tables::MUNICIPALITY_MUNICIPALITIES.map { |code, name, uf| MunicipalityInfo.new(code:, name:, uf:) }
    end

    # Return the current municipalities of one DDD, in code order (municipality.R11). A value that is not one of the
    # 67 DDDs raises invalid_input (municipality.R11).
    def list_by_area_code(ddd)
      key = Normalise.canonical!("municipality.listByAreaCode", ddd, DDD)
      codes = Tables::MUNICIPALITY_AREA_CODES.filter_map { |code, known| code if known == key }.to_set
      if codes.empty?
        raise Error.new(:invalid_input, "municipality.listByAreaCode", "municipality.R11",
          "municipality.listByAreaCode: not one of the 67 DDDs")
      end

      list.select { |row| codes.include?(row.code) }
    end

    private_constant :CODE, :DDD
  end
end
