# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Ncm do
  @moduledoc """
  NCM, the item of the Mercosur goods nomenclature: 8 digits, shown as `NNNN.NN.NN` (ncm.R1 to ncm.R3).

  `valid?/1` is membership in the 10,516 items of the Siscomex file. `format/1` and `parse/1` check the
  shape only. The dot and the space are separators, at any position.
  """

  alias BrasilInterface.Data.NcmNcm
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators ". "
  @shape ~r/\A[0-9]{8}\z/
  @mask "dddd.dd.dd"

  @doc "Whether `value` is one of the 10,516 items of the table (ncm.R2). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("ncm.isValid", value) do
      {:ok, s} ->
        item = Digits.mask(@mask, s)
        Enum.any?(NcmNcm.rows(), fn [code] -> code == item end)

      {:error, _error} ->
        false
    end
  end

  @doc "Return the display form `NNNN.NN.NN` (ncm.R3). Checks the shape only, not the table."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("ncm.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the eight-digit canonical form (ncm.R3). Checks the shape only, not the table."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("ncm.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, "ncm.R1")
end
