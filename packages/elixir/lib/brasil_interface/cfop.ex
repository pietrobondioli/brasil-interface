# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cfop do
  @moduledoc """
  CFOP, the fiscal operation code: 4 digits, shown as `X.XXX` (cfop.R1 to cfop.R7).

  `valid?/1` and `get/1` answer for the 619 codes of the table. `format/1` and `parse/1` check the
  shape only.
  """

  alias BrasilInterface.Data.CfopCfop
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of a CFOP code: its wording in force, direction and destination (cfop.R4, cfop.R5)."
    defstruct [:code, :description, :direction, :destination]

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            direction: String.t(),
            destination: String.t()
          }
  end

  @separators ". "
  @shape ~r/\A[0-9]{4}\z/
  @mask "d.ddd"

  @doc "Whether `value` is one of the 619 codes of the table (cfop.R1 to cfop.R3). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when the value is not one of the 619 codes. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case canonical("cfop.get", value) do
      {:ok, s} -> Enum.find_value(CfopCfop.rows(), &info_of(&1, s))
      {:error, _error} -> nil
    end
  end

  defp info_of([code, description, direction, destination], s) do
    if String.replace(code, ".", "") == s,
      do: %Info{
        code: code,
        description: description,
        direction: direction,
        destination: destination
      }
  end

  @doc "Return the display form `X.XXX` (cfop.R6). Checks the shape only, not the table."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cfop.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 4-digit canonical form (cfop.R7). Checks the shape only, not the table."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cfop.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # cfop.R2 for a character that is neither a letter nor a digit; cfop.R1 for every other wrong shape.
  defp rule(nil), do: "cfop.R1"

  defp rule(shape) do
    if shape =~ ~r/[^\p{L}\p{N}]/u, do: "cfop.R2", else: "cfop.R1"
  end
end
