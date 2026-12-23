# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.AreaCode do
  @moduledoc """
  Area codes (DDD): the DDD of each current municipality, and the UFs and DDDs of the Anatel table
  (areaCode.R1 to areaCode.R6).

  `get_by_municipality_code/1` never raises (C-NULL-1): an unknown or malformed code gives `nil`.
  """

  alias BrasilInterface.Data.AreaCodeAreaCodes
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Uf

  defmodule Info do
    @moduledoc "A DDD and its UFs, sorted: one UF, or two for 42, 47, 49 and 61 (areaCode.R6)."
    @enforce_keys [:ddd, :states]
    defstruct [:ddd, :states]

    @type t :: %__MODULE__{ddd: String.t(), states: [String.t()]}
  end

  @doc "The DDD of the current municipality with this 7-digit code, or nil (areaCode.R3)."
  @spec get_by_municipality_code(term()) :: String.t() | nil
  def get_by_municipality_code(code) do
    case Normalise.canonical(
           "areaCode.getByMunicipalityCode",
           code,
           " ",
           ~r/\A[0-9]{7}\z/,
           "areaCode.R3"
         ) do
      {:ok, s} -> ddd_of(s)
      _other -> nil
    end
  end

  @doc "The DDD with its UFs. A bad shape is invalid_input (areaCode.R4); an unknown DDD too (areaCode.R1)."
  @spec get_info(term()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(ddd) do
    with {:ok, code} <-
           Normalise.canonical("areaCode.getInfo", ddd, " ", ~r/\A[0-9]{2}\z/, "areaCode.R4") do
      case states_of(code) do
        [] ->
          {:error,
           Error.new(
             :invalid_input,
             "areaCode.getInfo",
             "areaCode.getInfo: not one of the 67 DDDs",
             "areaCode.R1"
           )}

        states ->
          {:ok, %Info{ddd: code, states: states}}
      end
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(term()) :: Info.t()
  def get_info!(ddd) do
    ddd
    |> get_info()
    |> Error.unwrap!()
  end

  @doc "The DDDs with a current municipality in the UF, sorted (areaCode.R5). An unknown UF is invalid_argument."
  @spec list_by_state(term()) :: {:ok, [String.t()]} | {:error, Error.t()}
  def list_by_state(uf) do
    with {:ok, state} <- Uf.of("areaCode.listByState", uf) do
      {:ok, ddds_in(state)}
    end
  end

  @doc "Like `list_by_state/1`, raising on error."
  @spec list_by_state!(term()) :: [String.t()]
  def list_by_state!(uf) do
    uf
    |> list_by_state()
    |> Error.unwrap!()
  end

  defp ddd_of(code),
    do: Enum.find_value(rows(), fn [known, ddd, _uf] -> if known == code, do: ddd end)

  defp ddds_in(state) do
    for([_known, ddd, row_uf] <- rows(), row_uf == state, do: ddd)
    |> Enum.uniq()
    |> Enum.sort()
  end

  defp states_of(code) do
    for([_known, row_ddd, uf] <- rows(), row_ddd == code, do: uf)
    |> Enum.uniq()
    |> Enum.sort()
  end

  defp rows, do: AreaCodeAreaCodes.rows()
end
