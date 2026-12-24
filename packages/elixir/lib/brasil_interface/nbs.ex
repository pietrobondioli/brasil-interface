# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Nbs do
  @moduledoc """
  NBS, the national services code: 9 digits, the first 1, shown as `N.NNNN.NN.NN` (nbs.R1 to nbs.R4).

  `valid?/1` and `get/1` answer for the 915 codes of the table. `format/1` and `parse/1` check the
  shape only.
  """

  alias BrasilInterface.Data.NbsCodes
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of an NBS code: the code and the title printed on its row (nbs.R3)."
    defstruct [:code, :title]

    @type t :: %__MODULE__{code: String.t(), title: String.t()}
  end

  # C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1 (R1, R4).
  @separators ". "
  @shape ~r/\A1[0-9]{8}\z/
  @rule "nbs.R1"
  @mask "d.dddd.dd.dd"

  @doc "Whether `value` is one of the 915 codes of the table (nbs.R2). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when the value is not one of the 915 codes. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case canonical("nbs.get", value) do
      {:ok, s} -> Enum.find_value(NbsCodes.rows(), &info_of(&1, s))
      {:error, _error} -> nil
    end
  end

  defp info_of([code, title], s) do
    if code == s, do: %Info{code: code, title: title}
  end

  @doc "Return the display form `N.NNNN.NN.NN` (nbs.R4). Checks the shape only, not the table."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("nbs.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 9-digit canonical form (nbs.R4). Checks the shape only, not the table."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("nbs.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, @rule)
end
