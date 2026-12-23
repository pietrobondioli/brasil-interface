# frozen_string_literal: true

require_relative "ncm_ncm"

module BrasilInterface
  # NCM: the goods nomenclature item, eight digits shown as NNNN.NN.NN, with the 10,516 items of the Siscomex file
  # (ncm.R1 to R3).
  module Ncm
    # C-NORM-3: the dot and the space are removed, at any position. Every value of the wrong shape breaks R1 (DEC-242).
    SHAPE = Normalise::Shape.new(rule: "ncm.R1", separators: ". ", pattern: /\A[0-9]{8}\z/, upper: false)
    MASK = "dddd.dd.dd"
    CODE_LENGTH = 8
    PRINTED_DOTS = [4, 7].freeze
    ITEMS = Tables::NCM_NCM.to_h { |row| [row[0].delete("."), true] }.freeze

    module_function

    # Return whether `value` is one of the 10,516 items of the table, after R1 and R3 (R2).
    def valid?(value)
      return false if dot_out_of_place?(value)

      ITEMS.key?(Normalise.canonical(value, SHAPE))
    end

    # Return the item as NNNN.NN.NN (R3). Raises invalid_input for a value of the wrong shape. Does not check the table.
    def format(value)
      Digits.mask(MASK, checked("ncm.format", value))
    end

    # Return the 8-digit form (R3). Raises invalid_input for a wrong shape. The table is not checked.
    def parse(value)
      checked("ncm.parse", value)
    end

    # The canonical form, or invalid_input under ncm.R3 when a dot is out of place (DEC-244), else under ncm.R1.
    def checked(fn, value)
      raise Error.new(:invalid_input, fn, "ncm.R3", "#{fn}: a dot is not in NNNN.NN.NN") if dot_out_of_place?(value)

      Normalise.canonical!(fn, value, SHAPE)
    end

    # A dot counts only in the printed form NNNN.NN.NN, and only on a complete code: 8 characters once the spaces and
    # dots are removed (DEC-244). Never raises.
    def dot_out_of_place?(value)
      text = Normalise.bounded(value)
      return false if text.nil?

      chars = text.delete(" ").chars
      dots = chars.each_index.select { |i| chars[i] == "." }
      chars.size - dots.size == CODE_LENGTH && !dots.empty? && dots != PRINTED_DOTS
    end

    private_class_method :checked, :dot_out_of_place?
    private_constant :SHAPE, :MASK, :CODE_LENGTH, :PRINTED_DOTS, :ITEMS
  end
end
