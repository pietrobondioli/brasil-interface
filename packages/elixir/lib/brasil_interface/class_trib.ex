# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.ClassTrib do
  @moduledoc """
  cClassTrib, the tax classification of an item under IBS and CBS: 6 digits (classTrib.R1 to classTrib.R3).

  `valid?/1` and `get/1` answer for the 173 codes of the SVRS table. The space is the only separator.
  """

  alias BrasilInterface.Data.ClassTribClassTrib
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of a cClassTrib code: its description as printed, its CST and its validity (classTrib.R3, DEC-245)."
    defstruct [:code, :description, :cst, :valid_from, :valid_until]

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            cst: String.t(),
            valid_from: String.t(),
            valid_until: String.t() | nil
          }
  end

  @separators " "
  @shape ~r/\A[0-9]{6}\z/

  @doc "Whether `value` is one of the 173 codes of the table (classTrib.R2). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when the value is not one of the 173 codes. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case Normalise.canonical("classTrib.get", value, @separators, @shape, "classTrib.R1") do
      {:ok, s} -> Enum.find_value(ClassTribClassTrib.rows(), &info_of(&1, s))
      {:error, _error} -> nil
    end
  end

  defp info_of([code, description, cst, valid_from, valid_until], s) do
    if code == s,
      do: %Info{
        code: code,
        description: description,
        cst: cst,
        valid_from: valid_from,
        valid_until: valid_until
      }
  end
end
