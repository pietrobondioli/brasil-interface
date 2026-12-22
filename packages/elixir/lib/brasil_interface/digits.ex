# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Digits do
  @moduledoc false
  # Check digits, masks and random test data shared by the domains.

  @digits "0123456789"
  @alnum_upper "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

  @doc "Digit alphabet (C-NORM-4)."
  @spec digits() :: String.t()
  def digits, do: @digits

  @doc "Digit and upper-case alphabet, for CNPJ positions 1-12 (DEC-44)."
  @spec alnum_upper() :: String.t()
  def alnum_upper, do: @alnum_upper

  @doc """
  Sum of character values times weights. A character's value is its code point minus 48,
  so digits give 0-9 and CNPJ letters 17-42.
  """
  @spec weighted_sum(String.t(), [integer()]) :: integer()
  def weighted_sum(chars, weights) do
    chars
    |> String.to_charlist()
    |> Enum.zip(weights)
    |> Enum.reduce(0, fn {c, w}, acc -> acc + (c - 48) * w end)
  end

  @doc "Check digit of the weighted sum of `chars` (see `mod11/1`)."
  @spec check_digit(String.t(), [integer()]) :: 0..10
  def check_digit(chars, weights) do
    chars
    |> weighted_sum(weights)
    |> mod11()
  end

  @doc """
  Check digit of a key body (nfeKey.R5, nfseKey.R8): mod 11 of the weighted sum, weights 2 to 9
  cycling from the right, so the last character weighs 2.
  """
  @spec key_check_digit(String.t()) :: 0..10
  def key_check_digit(body), do: check_digit(body, key_weights(String.length(body)))

  defp key_weights(n) do
    2..9
    |> Stream.cycle()
    |> Enum.take(n)
    |> Enum.reverse()
  end

  @cei_weights [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4]

  @doc "Check digit of the 11 digits of a CEI or CNO: t is tens plus units of the weighted sum (cei.R3)."
  @spec cei_digit(String.t()) :: 0..9
  def cei_digit(chars) do
    total = weighted_sum(chars, @cei_weights)

    tens =
      total
      |> rem(100)
      |> div(10)

    t = tens + rem(total, 10)
    rem(10 - rem(t, 10), 10)
  end

  @doc "0 for remainder 0 or 1, else 11 minus the remainder (CPF R3, CNPJ R5, PIS R4, boleto R4)."
  @spec mod11(integer()) :: 0..10
  def mod11(total) do
    case rem(total, 11) do
      r when r in [0, 1] -> 0
      r -> 11 - r
    end
  end

  @doc "Value of the character at byte `i` of an ASCII string (`\"7\"` gives 7)."
  @spec value_at(String.t(), non_neg_integer()) :: integer()
  def value_at(s, i), do: :binary.at(s, i) - 48

  @doc "Value of a single digit character (`\"7\"` gives 7)."
  @spec digit_value(String.t()) :: integer()
  def digit_value(<<c>>), do: c - 48

  @doc "True when every character is the same (C-NORM-4 digits, cpf.R5, cnh.R6, pis.R6)."
  @spec all_same?(String.t()) :: boolean()
  def all_same?(chars) do
    chars
    |> String.to_charlist()
    |> Enum.uniq()
    |> length()
    |> Kernel.==(1)
  end

  @doc """
  `n` characters, each uniform over `alphabet`. Test data only (C-SIG-5). `pick` draws one
  character from the list of alphabet characters; tests pass their own to script the draws.
  """
  @spec random(non_neg_integer(), String.t(), ([String.t()] -> String.t())) :: String.t()
  def random(n, alphabet, pick \\ &Enum.random/1) do
    chars = String.codepoints(alphabet)
    Enum.map_join(1..n//1, fn _draw -> pick.(chars) end)
  end

  @doc "Write `chars` into `pattern`: each `d` takes the next character, other characters stay."
  @spec mask(String.t(), String.t()) :: String.t()
  def mask(pattern, chars) do
    {out, _rest} =
      pattern
      |> String.codepoints()
      |> Enum.map_reduce(String.codepoints(chars), fn
        "d", [c | rest] -> {c, rest}
        literal, rest -> {literal, rest}
      end)

    Enum.join(out)
  end
end
