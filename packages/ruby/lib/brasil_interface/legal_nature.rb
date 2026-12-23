# frozen_string_literal: true

require "securerandom"
require_relative "legal_nature_legal_nature"

module BrasilInterface
  # LegalNature: the natureza jurídica code, NNN-D, with the 92 codes of the TNJ 2021 table (legalNature.R1 to R14).
  module LegalNature
    # A legal nature code, as get gives it (C-NULL-1). The category is the first digit, 1 to 5 (legalNature.R10).
    LegalNatureInfo = Data.define(:code, :description, :category)

    # Every shape failure, a value over the cap or not text included, breaks legalNature.R8 (DEC-223, DEC-225).
    SHAPE = Normalise::Shape.new(rule: "legalNature.R8", separators: "- ", pattern: /\A[0-9]{4}\z/, upper: false)
    MASK = "ddd-d"

    module_function

    # Return whether `value` is one of the 92 codes of the table (legalNature.R3, R9). Never raises.
    def valid?(value)
      !get(value).nil?
    end

    # Return the record of a code, or nil when the value is not one of the 92 codes (C-NULL-1). Never raises.
    def get(value)
      key = Normalise.canonical(value, SHAPE)
      row = key && Tables::LEGAL_NATURE_LEGAL_NATURE.find { |code, _description, _category| code == key }
      row && info(row)
    end

    # Return the name of a code, or nil when the value is not one of the 92 codes (C-NULL-1). Never raises.
    def get_description(value)
      get(value)&.description
    end

    # Return the code in the NNN-D form (legalNature.R12). Checks the shape only (C-SIG-2).
    def format(value)
      Digits.mask(MASK, Normalise.canonical!("legalNature.format", value, SHAPE))
    end

    # Return the 4-digit canonical form (legalNature.R13). Checks the shape only (C-SIG-2).
    def parse(value)
      Normalise.canonical!("legalNature.parse", value, SHAPE)
    end

    # Return one code of the table in the canonical form. Test data only (C-SIG-5).
    def generate
      Tables::LEGAL_NATURE_LEGAL_NATURE[SecureRandom.random_number(Tables::LEGAL_NATURE_LEGAL_NATURE.length)].first
    end

    # Return the 92 records in ascending code order (legalNature.R5, R14).
    def list
      Tables::LEGAL_NATURE_LEGAL_NATURE.map { |row| info(row) }
    end

    # Return the records of one category, in ascending code order (legalNature.R10, R14). The category is trimmed (R6).
    # Raises invalid_argument, field category, for anything that is not 1 to 5.
    def list_by_category(category)
      digit = Normalise.trim(category)
      unless Tables::LEGAL_NATURE_CATEGORIES.key?(digit)
        raise Error.bad_argument("legalNature.listByCategory", "category", "legalNature.R10",
          "category must be 1, 2, 3, 4 or 5")
      end

      Tables::LEGAL_NATURE_LEGAL_NATURE.select { |_code, _description, cat| cat == digit }.map { |row| info(row) }
    end

    def info(row)
      code, description, category = row
      LegalNatureInfo.new(code:, description:, category:)
    end

    private_class_method :info
    private_constant :SHAPE, :MASK
  end
end
