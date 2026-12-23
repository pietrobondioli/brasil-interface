# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Municipality do
  @moduledoc """
  Brazilian municipalities by their 7-digit IBGE code (municipality.R1 to municipality.R3).

  Lookups never raise for their key: an unknown or malformed key gives `nil`. A bad UF raises.
  """

  alias BrasilInterface.Data.MunicipalityAreaCodes
  alias BrasilInterface.Data.MunicipalityMunicipalities
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Uf

  defmodule Info do
    @moduledoc "A municipality: its IBGE code, name and UF (municipality.R1)."
    @enforce_keys [:code, :name, :uf]
    defstruct [:code, :name, :uf]

    @type t :: %__MODULE__{code: String.t(), name: String.t(), uf: String.t()}
  end

  @doc "The municipality with this code, or nil (municipality.R1, R2)."
  @spec get_by_code(String.t()) :: Info.t() | nil
  def get_by_code(code) do
    case Normalise.canonical(
           "municipality.getByCode",
           code,
           "",
           ~r/\A[0-9]{7}\z/,
           "municipality.R1"
         ) do
      {:ok, s} -> Enum.find_value(rows(), &info_of(&1, s))
      _other -> nil
    end
  end

  defp info_of([known, name, uf], code) when known == code,
    do: %Info{code: known, name: name, uf: uf}

  defp info_of(_row, _code), do: nil

  @doc "The IBGE code of the municipality called `name` in `uf`, or nil (municipality.R3)."
  @spec get_code_by_name(String.t(), String.t()) :: {:ok, String.t() | nil} | {:error, Error.t()}
  def get_code_by_name(name, uf) do
    with {:ok, state} <- Uf.of("municipality.getCodeByName", uf) do
      {:ok, find_code(Normalise.bounded(name), state)}
    end
  end

  @doc "Like `get_code_by_name/2`, raising on error."
  @spec get_code_by_name!(String.t(), String.t()) :: String.t() | nil
  def get_code_by_name!(name, uf) do
    name
    |> get_code_by_name(uf)
    |> Error.unwrap!()
  end

  defp find_code(wanted, _state) when wanted in [nil, ""], do: nil

  defp find_code(wanted, state) do
    key = Normalise.fold(wanted)

    Enum.find_value(rows(), fn [code, known, row_uf] ->
      if row_uf == state and Normalise.fold(known) == key, do: code
    end)
  end

  @doc "Every municipality, in code order (municipality.R10)."
  @spec list() :: [Info.t()]
  def list, do: Enum.map(rows(), &info_from_row/1)

  @doc "The current municipalities of one DDD, in code order (municipality.R11). A bad shape or an unknown DDD is invalid_input."
  @spec list_by_area_code(term()) :: {:ok, [Info.t()]} | {:error, Error.t()}
  def list_by_area_code(ddd) do
    with {:ok, code} <-
           Normalise.canonical(
             "municipality.listByAreaCode",
             ddd,
             "",
             ~r/\A[0-9]{2}\z/,
             "municipality.R11"
           ) do
      codes = area_codes_of(code)

      if MapSet.size(codes) == 0 do
        {:error,
         Error.new(
           :invalid_input,
           "municipality.listByAreaCode",
           "municipality.listByAreaCode: not one of the 67 DDDs",
           "municipality.R11"
         )}
      else
        {:ok,
         for(
           [known, _name, _uf] = row <- rows(),
           MapSet.member?(codes, known),
           do: info_from_row(row)
         )}
      end
    end
  end

  @doc "Like `list_by_area_code/1`, raising on error."
  @spec list_by_area_code!(term()) :: [Info.t()]
  def list_by_area_code!(ddd) do
    ddd
    |> list_by_area_code()
    |> Error.unwrap!()
  end

  defp area_codes_of(ddd) do
    for(
      [code, row_ddd, _uf] <- MunicipalityAreaCodes.rows(),
      row_ddd == ddd,
      into: MapSet.new(),
      do: code
    )
  end

  defp info_from_row([code, name, uf]), do: %Info{code: code, name: name, uf: uf}

  defp rows, do: MunicipalityMunicipalities.rows()
end
