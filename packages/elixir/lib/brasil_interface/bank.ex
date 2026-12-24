# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Bank do
  @moduledoc """
  The STR participants: lookups by clearing code or ISPB, and the list in ISPB order (bank.R1 to bank.R8).

  Lookups never raise for their key: an unknown or malformed key gives `nil`.
  """

  alias BrasilInterface.Data.BankBanks
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "One participant of the STR (bank.R8). `code` is nil when the participant has none."
    @enforce_keys [
      :ispb,
      :short_name,
      :code,
      :participates_in_compe,
      :main_access,
      :full_name,
      :start_date
    ]
    defstruct @enforce_keys

    @type t :: %__MODULE__{
            ispb: String.t(),
            short_name: String.t(),
            code: String.t() | nil,
            participates_in_compe: boolean(),
            main_access: String.t(),
            full_name: String.t(),
            start_date: String.t()
          }
  end

  @code ~r/\A[0-9]{3}\z/
  @ispb ~r/\A[0-9]{8}\z/

  @doc "The participant with this 3-digit clearing code, or nil (bank.R2)."
  @spec get_by_code(term()) :: Info.t() | nil
  def get_by_code(code) do
    case Normalise.canonical("bank.getByCode", code, " ", @code, "bank.R2") do
      {:ok, key} -> find(&(Enum.at(&1, 2) == key))
      {:error, _error} -> nil
    end
  end

  @doc "The participant with this 8-digit ISPB, or nil (bank.R2)."
  @spec get_by_ispb(term()) :: Info.t() | nil
  def get_by_ispb(ispb) do
    case Normalise.canonical("bank.getByIspb", ispb, " ", @ispb, "bank.R2") do
      {:ok, key} -> find(&(hd(&1) == key))
      {:error, _error} -> nil
    end
  end

  @doc "All 474 participants, in ascending ISPB order (bank.R7)."
  @spec list() :: [Info.t()]
  def list, do: Enum.map(BankBanks.rows(), &info/1)

  defp find(match), do: Enum.find_value(BankBanks.rows(), &if(match.(&1), do: info(&1)))

  # `Sim` is true; every other value, such as `Não`, is false (DEC-110).
  defp info([ispb, short_name, code, compe, main_access, full_name, start_date]) do
    %Info{
      ispb: ispb,
      short_name: short_name,
      code: code,
      participates_in_compe: compe == "Sim",
      main_access: main_access,
      full_name: full_name,
      start_date: start_date
    }
  end
end
