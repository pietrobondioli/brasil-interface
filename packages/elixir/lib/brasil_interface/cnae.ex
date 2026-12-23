# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cnae do
  @moduledoc """
  CNAE, the economic activity subclass: seven digits, shown as `NNNN-N/NN` (cnae.R1 to cnae.R6).

  `valid?/1` and `get/1` answer for the 1,332 codes of the table. `format/1` and `parse/1` check the
  shape only.
  """

  alias BrasilInterface.Data.CnaeCnae
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of a CNAE subclass: the code and the description as the source serves it (cnae.R4)."
    defstruct [:code, :description]

    @type t :: %__MODULE__{code: String.t(), description: String.t()}
  end

  @separators " "
  @shape ~r/\A(?:[0-9]{7}|[0-9]{4}-[0-9]\/[0-9]{2})\z/
  @mask "dddd-d/dd"

  @doc "Whether `value` is one of the 1,332 codes of the table (cnae.R1 to cnae.R3). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when the value is not one of the 1,332 codes. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case canonical("cnae.get", value) do
      {:ok, s} -> Enum.find_value(CnaeCnae.rows(), &info_of(&1, s))
      {:error, _error} -> nil
    end
  end

  defp info_of([code, description], s) do
    if code == s, do: %Info{code: code, description: description}
  end

  @doc "Return the display form `NNNN-N/NN` (cnae.R5). Checks the shape only, not the table."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cnae.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 7-digit canonical form (cnae.R3). Checks the shape only, not the table."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cnae.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value) do
    with {:ok, s} <- Normalise.canonical(function, value, @separators, @shape, &rule/1),
         do: {:ok, String.replace(s, ["-", "/"], "")}
  end

  # cnae.R3 for an ASCII symbol other than - and /; cnae.R1 for any other character but a digit, - or /;
  # cnae.R3 for - or / outside the printed form; cnae.R1 for the count and for a value that is not text (R6).
  defp rule(nil), do: "cnae.R1"

  defp rule(shape) do
    cond do
      shape =~ ~r/[!-,.:-@\[-`{-~]/ -> "cnae.R3"
      shape =~ ~r/[^0-9\/-]/ -> "cnae.R1"
      shape =~ ~r/[\/-]/ -> "cnae.R3"
      true -> "cnae.R1"
    end
  end
end
