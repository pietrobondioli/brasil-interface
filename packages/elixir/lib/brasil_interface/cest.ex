# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cest do
  @moduledoc """
  CEST, the tax substitution code: 7 digits, shown as `SS.III.SS` (cest.R1 to cest.R8).

  `format/1` and `parse/1` check the shape only. The segment list and the items in force are not
  checked, because the item table is not built yet.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators ". "
  @shape ~r/\A[0-9]{7}\z/
  @mask "dd.ddd.dd"

  @doc "Return the display form `SS.III.SS` (cest.R7). Checks the shape only (C-SIG-2)."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cest.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 7-digit canonical form (cest.R8). Checks the shape only (C-SIG-2)."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cest.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # cest.R3 for a character that is neither a letter nor a digit; cest.R1 for every other wrong shape.
  defp rule(nil), do: "cest.R1"

  defp rule(shape) do
    if shape =~ ~r/[^\p{L}\p{N}]/u, do: "cest.R3", else: "cest.R1"
  end
end
