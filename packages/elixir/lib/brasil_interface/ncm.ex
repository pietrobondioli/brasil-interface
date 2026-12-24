# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Ncm do
  @moduledoc """
  NCM, the item of the Mercosur goods nomenclature: 8 digits, shown as `NNNN.NN.NN` (ncm.R1 to ncm.R3).

  `valid?/1` is membership in the 10,516 items of the Siscomex file. `format/1` and `parse/1` check the
  shape only. The space is a separator at any position; a dot counts only where it is printed (ncm.R3).
  """

  alias BrasilInterface.Data.NcmNcm
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators ". "
  @shape ~r/\A[0-9]{8}\z/
  @mask "dddd.dd.dd"
  @printed_dots [4, 7]
  @items Map.new(NcmNcm.rows(), fn [code] -> {code, true} end)

  @doc "Whether `value` is one of the 10,516 items of the table (ncm.R2, R3). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    with false <- dot_out_of_place?(value),
         {:ok, s} <- canonical("ncm.isValid", value) do
      Map.has_key?(@items, Digits.mask(@mask, s))
    else
      true -> false
      {:error, _error} -> false
    end
  end

  @doc "Return the display form `NNNN.NN.NN` (ncm.R3). Checks the shape only, not the table."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- checked("ncm.format", value), do: {:ok, Digits.mask(@mask, s)}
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
  def parse(value), do: checked("ncm.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, "ncm.R1")

  # The canonical form, or invalid_input under ncm.R3 when a dot is out of place (DEC-244).
  defp checked(function, value) do
    if dot_out_of_place?(value),
      do:
        {:error,
         Error.new(:invalid_input, function, "#{function}: a dot is not in NNNN.NN.NN", "ncm.R3")},
      else: canonical(function, value)
  end

  # A dot counts only in the printed form NNNN.NN.NN, and only on a complete code: 8 digits once the spaces
  # and dots are removed (DEC-244). Never raises.
  defp dot_out_of_place?(value) do
    case Normalise.bounded(value) do
      nil ->
        false

      text ->
        chars =
          text
          |> String.codepoints()
          |> Enum.reject(&(&1 == " "))

        dots = for {c, i} <- Enum.with_index(chars), c == ".", do: i
        match?({:ok, _s}, canonical("ncm", value)) and dots != [] and dots != @printed_dots
    end
  end
end
