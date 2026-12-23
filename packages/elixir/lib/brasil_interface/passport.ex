# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Passport do
  @moduledoc """
  The Brazilian passport number printed in the booklet: two letters, then six digits, no check
  digit (passport.R1 to passport.R7).

  `valid?/1` gives `false` for any bad value. `format/1` and `parse/1` give the 8-character form
  or `invalid_input`.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators " "
  @shape ~r/\A[A-Z]{2}[0-9]{6}\z/
  @letters "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

  @doc "Whether `value` is a passport number: two letters and six digits (passport.R6)."
  @spec valid?(term()) :: boolean()
  def valid?(value), do: match?({:ok, _canonical}, canonical("passport.isValid", value))

  @doc "The 8-character canonical form, in upper case with no spaces (passport.R5)."
  @spec format(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value), do: canonical("passport.format", value)

  @doc "Like `format/1`, raising on error."
  @spec format!(term()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The 8-character canonical form of a passport number (passport.R5)."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("passport.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(term()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "A random passport number: two letters A to Z, then six digits. Test data only (passport.R7)."
  @spec generate() :: String.t()
  def generate, do: Digits.random(2, @letters) <> Digits.random(6, Digits.digits())

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # C-ERR-3: a wrong character in the two letter places is passport.R2. Any other wrong shape is passport.R1.
  defp rule(shape) do
    if is_binary(shape) and shape =~ ~r/\A..[0-9]{6}\z/us, do: "passport.R2", else: "passport.R1"
  end
end
