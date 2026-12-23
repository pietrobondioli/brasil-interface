# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.CstIbsCbs do
  @moduledoc """
  CST IBS/CBS, the tax situation of an operation under IBS and CBS: 3 digits (cstIbsCbs.R1 to cstIbsCbs.R3).

  `valid?/1` and `get/1` answer for the 18 codes of the SVRS table. The space is the only separator.
  """

  alias BrasilInterface.Data.CstIbsCbsCstIbsCbs
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of a CST IBS/CBS code: its description as printed (cstIbsCbs.R3)."
    defstruct [:code, :description, :valid_from, :valid_until]

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            valid_from: String.t(),
            valid_until: String.t() | nil
          }
  end

  @separators " "
  @shape ~r/\A[0-9]{3}\z/

  @doc "Whether `value` is one of the 18 codes of the table (cstIbsCbs.R2). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when the value is not one of the 18 codes. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case Normalise.canonical("cstIbsCbs.get", value, @separators, @shape, "cstIbsCbs.R1") do
      {:ok, s} -> Enum.find_value(CstIbsCbsCstIbsCbs.rows(), &info_of(&1, s))
      {:error, _error} -> nil
    end
  end

  defp info_of([code, description, valid_from, valid_until], s) do
    if code == s,
      do: %Info{
        code: code,
        description: description,
        valid_from: valid_from,
        valid_until: valid_until
      }
  end
end
