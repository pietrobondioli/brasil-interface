# frozen_string_literal: true

require_relative "cid10_cid10"

module BrasilInterface
  # Cid10: a code of the CID-10 list, 3 or 4 characters (cid10.R1 to cid10.R6).
  module Cid10
    # One code, as `get` returns it (C-NULL-2). A flag is nil when the source leaves it empty.
    Cid10Info = Data.define(:code, :description, :classif, :restr_sexo, :causa_obito)

    SHAPE = Normalise::Shape.new(rule: "cid10.R1", separators: ". ", pattern: /\A[A-Z][0-9]{2}[0-9]?\z/, upper: true)
    FULL_LENGTH = 4 # a subcategory, with its subdivision digit

    module_function

    # Return whether `value` is a code of the CID-10 list (cid10.R1 to R3).
    def valid?(value) = !find_row(value).nil?

    # Return `AAA.D` for four characters and `AAA` for three. No list check (cid10.R1, R2).
    def format(value)
      s = canonical!("cid10.format", value)
      (s.length == FULL_LENGTH) ? "#{s[0, 3]}.#{s[3..]}" : s
    end

    # Return the canonical form, `AAA` or `AAAD`, with no dot. No list check.
    def parse(value) = canonical!("cid10.parse", value)

    # Return the record of a code in the list, or nil (C-NULL-1).
    def get(value)
      row = find_row(value)
      row && Cid10Info.new(code: row[0], description: row[1], classif: row[2], restr_sexo: row[3], causa_obito: row[4])
    end

    def find_row(value)
      key = Normalise.canonical(value, SHAPE)
      key && Tables::CID10_CID10.find { |known, *| known == key }
    end

    def canonical!(fn, value) = Normalise.canonical!(fn, value, SHAPE, broken_rule(value))

    # cid10.R2 for a character that is neither a letter nor a number (a separator aside), else cid10.R1.
    def broken_rule(value)
      rest = Normalise.bounded(value).to_s.delete(SHAPE.separators)
      rest.match?(/[^\p{L}\p{N}]/) ? "cid10.R2" : "cid10.R1"
    end

    private_class_method :find_row, :canonical!, :broken_rule
    private_constant :SHAPE, :FULL_LENGTH
  end
end
