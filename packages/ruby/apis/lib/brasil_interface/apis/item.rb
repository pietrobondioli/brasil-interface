# frozen_string_literal: true

module BrasilInterface
  module Apis
    # One object of a reply (C-ERR-2). A field that is missing or has the wrong type is upstream, so no reader
    # returns a value the reply did not give. Text and numbers are read as the rules of each reader say.
    class Item
      # The largest integer a JSON number can carry and still be exact (2^53 - 1).
      MAX_SAFE = (2**53) - 1
      # A JSON number in short decimal form, with no exponent: `13.75`.
      DECIMAL = /\A-?[0-9]+(?:\.[0-9]+)?\z/

      # Each item of a list reply. A body that is not a list is upstream.
      def self.list(fn, body)
        array_of(fn, body).map { |value| new(fn, value) }
      end

      def self.array_of(fn, value)
        raise Http.mismatch(fn) unless value.is_a?(Array)

        value
      end

      def initialize(fn, value)
        raise Http.mismatch(fn) unless value.is_a?(Hash)

        @fn = fn
        @fields = value
      end

      def item(name)
        Item.new(@fn, @fields[name])
      end

      def list(name)
        Item.list(@fn, @fields[name])
      end

      def text(name)
        text_of(@fields[name])
      end

      # A text, or nil when the reply sends null.
      def opt_text(name)
        value = @fields[name]
        value.nil? ? nil : text_of(value)
      end

      def texts(name)
        Item.array_of(@fn, @fields[name]).map { |value| text_of(value) }
      end

      # A whole number, or nil when the reply sends null.
      def opt_int(name)
        value = @fields[name]
        value.nil? ? nil : int_of(value)
      end

      # A text of exactly `count` digits once the characters of `drop` are removed; otherwise upstream (brasilApi.R4, R12, R14).
      def digits(name, count, drop: "")
        value = text(name).gsub(drop, "")
        raise Http.mismatch(@fn) unless /\A[0-9]{#{count}}\z/.match?(value)

        value
      end

      # A JSON number in its short decimal form: `13.75`, and `13` for `13.0`. Anything else is upstream.
      def decimal(name)
        text = number_text(@fields[name])
        raise Http.mismatch(@fn) unless text && DECIMAL.match?(text)

        return text unless text.include?(".")

        trimmed = text.dup
        trimmed.chop! while trimmed.end_with?("0")
        trimmed.chomp(".")
      end

      # The text of a number that keeps its text (Http.numbers_as_text), or nil for any other value.
      def number_text(value)
        return nil unless value.is_a?(Hash) && value.size == 1

        text = value["\u0001"]
        text if text.is_a?(String)
      end

      # The `id`, as text. The API writes it as a number or as text.
      def id
        value = @fields["id"]
        text_of((value.is_a?(Integer) && value.abs <= MAX_SAFE) ? value.to_s : value)
      end

      private

      def text_of(value)
        raise Http.mismatch(@fn) unless value.is_a?(String)

        value
      end

      def int_of(value)
        raise Http.mismatch(@fn) unless value.is_a?(Integer) && value.abs <= MAX_SAFE

        value
      end
    end
  end
end
