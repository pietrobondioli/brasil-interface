# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cei do
  @moduledoc """
  CEI: 12 digits, shown as `XX.XXX.XXXXX/XX` (cei.R1 to cei.R5).

  `valid?/1` checks the shape and the check digit (cei.R3).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators "./- "
  @shape ~r/\A[0-9]{12}\z/
  @mask "dd.ddd.ddddd/dd"

  @doc "Whether `value` is a CEI with a valid check digit (cei.R1 to cei.R3). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("cei.isValid", value) do
      {:ok, s} -> check_digit?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the mask `XX.XXX.XXXXX/XX`. The check digit is not checked."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cei.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 12 digits without separators. The check digit is not checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cei.parse", value)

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
  # not an ASCII digit is R2. Otherwise the length is wrong: R1.
  defp rule(nil), do: "cei.R1"

  defp rule(shape) do
    if shape =~ ~r/[^0-9]/, do: "cei.R2", else: "cei.R1"
  end

  defp check_digit?(s) do
    body = binary_part(s, 0, 11)
    Digits.cei_digit(body) == Digits.value_at(s, 11)
  end
end
