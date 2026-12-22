# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Caepf do
  @moduledoc """
  CAEPF: 14 digits, shown as `XXX.XXX.XXX/XXX-XX` (caepf.R1 to caepf.R6).

  `valid?/1` checks the shape and the two check digits. The CPF base in positions 1-9 is not
  checked against any register (caepf.R3).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators "./- "
  @shape ~r/\A[0-9]{14}\z/
  @mask "ddd.ddd.ddd/ddd-dd"
  @w1 [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9]
  @w2 [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9]

  @doc "Whether `value` is a CAEPF with valid check digits (caepf.R1 to caepf.R6). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("caepf.isValid", value) do
      {:ok, s} -> check_digits?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the mask `XXX.XXX.XXX/XXX-XX`. The check digits are not checked."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("caepf.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 14 digits without separators. The check digits are not checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("caepf.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # C-ERR-3: the rule that failed. Not text, or over 256 code points, is R1. A character that is
  # not an ASCII digit (a letter, a full-width digit) is R2. Otherwise the length is wrong: R1.
  defp rule(nil), do: "caepf.R1"

  defp rule(shape) do
    if shape =~ ~r/[^0-9]/, do: "caepf.R2", else: "caepf.R1"
  end

  defp check_digits?(s) do
    body = binary_part(s, 0, 12)
    dv1 = dv(body, @w1)
    dv2 = dv(body <> Integer.to_string(dv1), @w2)
    binary_part(s, 12, 2) == two_digits(rem(dv1 * 10 + dv2 + 12, 100))
  end

  # The weighted sum mod 11, with remainder 10 written as 0 (caepf.R4, caepf.R5).
  defp dv(chars, weights), do: rem(rem(Digits.weighted_sum(chars, weights), 11), 10)

  defp two_digits(n) do
    n
    |> Integer.to_string()
    |> String.pad_leading(2, "0")
  end
end
