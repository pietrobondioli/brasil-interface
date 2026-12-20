# frozen_string_literal: true

module BrasilInterface
  # Input normalisation shared by every domain (C-NORM-2 to C-NORM-8).
  module Normalise
    # One identifier's shape: the separators to drop, the pattern the result must match,
    # and whether ASCII letters fold to upper case first.
    Shape = Data.define(:separators, :pattern, :upper)

    MAX_CODE_POINTS = 256 # C-NORM-8

    # Unicode White_Space (C-NORM-2), spelled out. Ruby's strip also removes NUL, and U+FEFF is not in this list.
    WHITE_SPACE = /[\u0009-\u000D \u0085   -     　]/
    TRIM = /\A#{WHITE_SPACE}+|#{WHITE_SPACE}+\z/

    module_function

    # Return the canonical form of `value`, or nil when it is not a string of that shape.
    def canonical(value, shape)
      return nil unless value.is_a?(String)

      text = value.dup.force_encoding(Encoding::UTF_8)
      return nil unless text.valid_encoding? && text.length <= MAX_CODE_POINTS

      bare = text.gsub(TRIM, "").delete(shape.separators)
      folded = shape.upper ? bare.tr("a-z", "A-Z") : bare
      folded.match?(shape.pattern) ? folded : nil
    end

    # Like canonical, but raise invalid_input naming `fn`.
    def canonical!(fn, value, shape)
      canonical(value, shape) || raise(Error.new(:invalid_input, fn, "#{fn}: value has the wrong shape"))
    end
  end
end
