# frozen_string_literal: true

require "securerandom"

module BrasilInterface
  # Check digits and masks shared by every domain.
  module Digits
    DIGITS = "0123456789"
    ALNUM_UPPER = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    MODULUS = 11

    module_function

    # Value of a character: its code point minus 48 (digits 0-9, letters A-Z 17-42 for CNPJ).
    def char_value(char)
      char.ord - 48
    end

    # Sum of character values times weights, left to right.
    def weighted_sum(chars, weights)
      chars.each_char.with_index.sum { |c, i| char_value(c) * weights.fetch(i) }
    end

    # Check digit of a weighted sum: 0 for remainder 0 or 1, else 11 minus the remainder.
    def mod11(total)
      r = total % MODULUS
      (r <= 1) ? 0 : MODULUS - r
    end

    # Weights 2 to 9 cycling from the right, as NF-e and NFS-e keys use (nfeKey.R5, nfseKey.R8): the last one is 2.
    def key_weights(count)
      Array.new(count) { |i| (count - 1 - i) % 8 + 2 }
    end

    # Check digit of a key body: mod 11 of its weighted sum, as one character (nfeKey.R5, nfseKey.R8).
    def key_check_digit(body)
      mod11(weighted_sum(body, key_weights(body.length))).to_s
    end

    def all_same?(text)
      text.chars.uniq.length == 1
    end

    # `count` characters, each uniform over `alphabet`.
    def random_chars(count, alphabet)
      Array.new(count) { alphabet[SecureRandom.random_number(alphabet.length)] }.join
    end

    # Write `chars` into `pattern`: each `d` takes the next character, other characters stay.
    def mask(pattern, chars)
      rest = chars.each_char
      pattern.gsub("d") { rest.next }
    end
  end
end
