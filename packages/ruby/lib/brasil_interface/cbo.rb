# frozen_string_literal: true

require_relative "cbo_cbo"

module BrasilInterface
  # Cbo: an occupation code of the CBO 2002 list, six digits or NNNN-NN (cbo.R1 to cbo.R3).
  module Cbo
    # One occupation, as `get` returns it (C-NULL-2).
    CboInfo = Data.define(:code, :title)

    HYPHEN_AT = 4 # the printed form NNNN-NN has its hyphen here (cbo.R2, DEC-122)
    ASCII_ALNUM = /\A[0-9A-Za-z]\z/
    SIX_DIGITS = /\A[0-9]{6}\z/

    module_function

    # Return whether `value` is one of the 2,694 codes of the CBO 2002 list (cbo.R1 to R3). Never raises for the value.
    def valid?(value)
      key, = check(value)
      !find_row(key).nil?
    end

    # Return `NNNN-NN`. No list check (cbo.R1, R2).
    def format(value)
      key = canonical!("cbo.format", value)
      "#{key[0, HYPHEN_AT]}-#{key[HYPHEN_AT..]}"
    end

    # Return the six digits, with no hyphen. No list check (cbo.R1, R2).
    def parse(value) = canonical!("cbo.parse", value)

    # Return the record of a code in the list, or nil (C-NULL-1).
    def get(value)
      key, = check(value)
      row = find_row(key)
      row && CboInfo.new(code: row[0], title: row[1])
    end

    def find_row(key)
      key && Tables::CBO_CBO.find { |code, _title| code == key }
    end

    def canonical!(fn, value)
      key, rule = check(value)
      key || raise(Error.new(:invalid_input, fn, rule.to_s, "#{fn}: value has the wrong shape"))
    end

    # The six digits of `value`, or nil and the rule it breaks. The cap and the type give cbo.R1 first (C-NORM-8).
    # A symbol is cbo.R2 (any character but an ASCII letter or digit): the hyphen counts only at index 4. Then a letter
    # or a wrong length is cbo.R1. The ASCII space is a separator anywhere (C-NORM-3).
    def check(value)
      text = Normalise.bounded(value)
      return [nil, "cbo.R1"] if text.nil?

      spaced = text.delete(" ")
      symbol = spaced.each_char.with_index.any? { |c, i| (c == "-") ? i != HYPHEN_AT : !c.match?(ASCII_ALNUM) }
      return [nil, "cbo.R2"] if symbol

      bare = spaced.delete("-")
      bare.match?(SIX_DIGITS) ? [bare, nil] : [nil, "cbo.R1"]
    end

    private_class_method :find_row, :canonical!, :check
    private_constant :HYPHEN_AT, :ASCII_ALNUM, :SIX_DIGITS
  end
end
