# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Digits do
  @moduledoc false
  # Check digits, masks and random test data shared by the domains.

  @digits "0123456789"
  @alnum_upper "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

  @doc "Digit alphabet (C-NORM-4)."
  def digits, do: @digits

  @doc "Digit and upper-case alphabet, for CNPJ positions 1-12 (DEC-44)."
  def alnum_upper, do: @alnum_upper

  @doc """
  Sum of character values times weights. A character's value is its code point minus 48,
  so digits give 0-9 and CNPJ letters 17-42.
  """
  def weighted_sum(chars, weights) do
    chars
    |> String.to_charlist()
    |> Enum.zip(weights)
    |> Enum.map(fn {c, w} -> (c - 48) * w end)
    |> Enum.sum()
  end

  @doc "Check digit of a weighted sum: 0 for remainder 0 or 1, else 11 minus the remainder."
  def mod11(total) do
    case rem(total, 11) do
      r when r in [0, 1] -> 0
      r -> 11 - r
    end
  end

  @doc "Value of a single digit character (`\"7\"` gives 7)."
  def digit_value(<<c>>), do: c - 48

  @doc "True when every character is the same (C-NORM-4 digits, cpf.R5, cnh.R6, pis.R6)."
  def all_same?(chars), do: chars |> String.to_charlist() |> Enum.uniq() |> length() == 1

  @doc "`n` characters, each uniform over `alphabet`. Test data only (C-SIG-5)."
  def random(n, alphabet) do
    chars = String.codepoints(alphabet)
    Stream.repeatedly(fn -> Enum.random(chars) end) |> Enum.take(n) |> Enum.join()
  end

  @doc "Write `chars` into `pattern`: each `d` takes the next character, other characters stay."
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
