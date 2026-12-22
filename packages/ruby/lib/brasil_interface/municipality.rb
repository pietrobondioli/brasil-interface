# frozen_string_literal: true

require_relative "municipality_municipalities"

module BrasilInterface
  # Municipality: the IBGE code, name and UF of each Brazilian municipality (municipality.R1 to R8).
  module Municipality
    # A municipality, as getByCode gives it (C-NULL-1).
    MunicipalityInfo = Data.define(:code, :name, :uf)

    CODE = Normalise::Shape.new(rule: "municipality.R1", separators: "", pattern: /\A[0-9]{7}\z/, upper: false)
    # The accented letters that fold, by base letter (C-NORM-10).
    ACCENTS = {"a" => "áàâãäÁÀÂÃÄ", "c" => "çÇ", "e" => "éêÉÊ", "i" => "íÍ", "o" => "óôõÓÔÕ", "u" => "úüÚÜ"}.freeze
    BASE = ACCENTS.flat_map { |base, letters| letters.each_char.map { |c| [c, base] } }.to_h.freeze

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

      key = fold(wanted)
      row = Tables::MUNICIPALITY_MUNICIPALITIES.find { |_code, known, row_uf| row_uf == state && fold(known) == key }
      row&.first
    end

    # The form two names are compared in: one space between words, no accents, ASCII lower case (R3).
    def fold(name)
      Normalise.collapse(name).to_s.tr("A-Z", "a-z").each_char.map { |c| BASE.fetch(c, c) }.join
    end

    private_class_method :fold
    private_constant :CODE, :ACCENTS, :BASE
  end
end
