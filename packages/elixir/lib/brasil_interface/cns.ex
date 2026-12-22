# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cns do
  @moduledoc """
  The Brazilian health card number (CNS): 15 digits, definitive (first digit 1 or 2) or provisional
  (7, 8 or 9) (cns.R1 to cns.R7).

  `valid?/1` checks the shape and the check digits. `format/1` and `parse/1` check the shape only.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators " "
  @shape ~r/\A[0-9]{15}\z/
  @weights [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]

  @doc "Whether `value` is a CNS with the right shape and check digits (cns.R1 to R7). A bad value gives `false`."
  @spec valid?(term()) :: boolean()
  def valid?(value) do
    case canonical("cns.isValid", value) do
      {:ok, s} -> checks_ok?(s)
      {:error, _error} -> false
    end
  end

  @doc "The 15 canonical digits, with no mask (DEC-105). Checks the shape only."
  @spec format(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value), do: canonical("cns.format", value)

  @doc "Like `format/1`, raising on error."
  @spec format!(term()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The 15-digit canonical form. Checks the shape only."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cns.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(term()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # C-ERR-3: a character that is not a digit is cns.R2. Otherwise the length is wrong: cns.R1.
  defp rule(shape) do
    if is_binary(shape) and shape =~ ~r/[^0-9]/, do: "cns.R2", else: "cns.R1"
  end

  # The first digit names the type (DEC-104): 1 or 2 is definitive, 7, 8 or 9 provisional.
  defp checks_ok?(s) do
    case binary_part(s, 0, 1) do
      first when first in ["1", "2"] -> definitive_ok?(s)
      first when first in ["7", "8", "9"] -> rem(Digits.weighted_sum(s, @weights), 11) == 0
      _other -> false
    end
  end

  # A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6).
  defp definitive_ok?(s) do
    head = binary_part(s, 0, 11)
    total = Digits.weighted_sum(head, Enum.take(@weights, 11))
    prefix = binary_part(s, 11, 3)
    last = binary_part(s, 14, 1)
    check = Digits.digit_value(last)

    if rem(total, 11) == 1 do
      prefix == "001" and check == 11 - rem(total + 2, 11)
    else
      prefix == "000" and check == Digits.mod11(total)
    end
  end
end
