# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.State do
  @moduledoc """
  The 27 federative units: lookups by IBGE code and name, the UTC offset, the capital, and the
  lists (state.R1 to state.R13).

  Lookups never raise for their key: an unknown or malformed key gives `nil`. A bad UF or region
  is `invalid_argument`, and the time zone of AM is `unsupported`.
  """

  alias BrasilInterface.Data
  alias BrasilInterface.Data.StateStates
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Uf

  defmodule Info do
    @moduledoc "A UF: its IBGE code, abbreviation, name and region (state.R1 to state.R3)."
    @enforce_keys [:ibge_code, :uf, :name, :region]
    defstruct @enforce_keys

    @type t :: %__MODULE__{
            ibge_code: String.t(),
            uf: String.t(),
            name: String.t(),
            region: String.t()
          }
  end

  defmodule Region do
    @moduledoc "A region of the country: its code (N, NE, SE, S, CO) and name (state.R3)."
    @enforce_keys [:code, :name]
    defstruct @enforce_keys

    @type t :: %__MODULE__{code: String.t(), name: String.t()}
  end

  @code ~r/\A[0-9]{2}\z/
  @region ~r/\A(?:N|NE|SE|S|CO)\z/

  @doc "The UF with this 2-digit IBGE code, or nil (state.R4)."
  @spec get_by_ibge_code(term()) :: Info.t() | nil
  def get_by_ibge_code(code) do
    case key("state.getByIbgeCode", code, @code) do
      nil -> nil
      key -> Enum.find_value(rows(), &if(hd(&1) == key, do: info(&1)))
    end
  end

  @doc "The name of the UF with this 2-digit IBGE code, or nil (state.R2, R4)."
  @spec get_name_by_code(term()) :: String.t() | nil
  def get_name_by_code(code) do
    case get_by_ibge_code(code) do
      nil -> nil
      %Info{name: name} -> name
    end
  end

  @doc "The IBGE code of the UF called `name`, accents and case ignored, or nil (state.R7)."
  @spec get_code_by_name(term()) :: String.t() | nil
  def get_code_by_name(name) do
    case Normalise.bounded(name) do
      nil ->
        nil

      text ->
        wanted = Normalise.fold(text)
        Enum.find_value(rows(), &if(Normalise.fold(Enum.at(&1, 2)) == wanted, do: hd(&1)))
    end
  end

  @doc "The UTC offset of the UF as `-HH:MM` (state.R5, R8 to R12)."
  @spec get_timezone(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def get_timezone(uf) do
    with {:ok, code} <- state_uf("state.getTimezone", uf) do
      case Enum.find(rows(), &(Enum.at(&1, 1) == code)) do
        [_ibge, _uf, _name, _region, nil, _capital] ->
          {:error,
           Error.new(
             :unsupported,
             "state.getTimezone",
             "state.getTimezone: the time zone of AM is on hold (DEC-118)",
             "state.R11"
           )}

        [_ibge, _uf, _name, _region, timezone, _capital] ->
          {:ok, timezone}
      end
    end
  end

  @doc "Like `get_timezone/1`, raising on error."
  @spec get_timezone!(term()) :: String.t()
  def get_timezone!(uf) do
    uf
    |> get_timezone()
    |> Error.unwrap!()
  end

  @doc "The capital of the UF, as a municipality name (state.R5, R13)."
  @spec get_capital(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def get_capital(uf) do
    with {:ok, code} <- state_uf("state.getCapital", uf) do
      [_ibge, _uf, _name, _region, _timezone, capital] =
        Enum.find(rows(), &(Enum.at(&1, 1) == code))

      {:ok, capital}
    end
  end

  @doc "Like `get_capital/1`, raising on error."
  @spec get_capital!(term()) :: String.t()
  def get_capital!(uf) do
    uf
    |> get_capital()
    |> Error.unwrap!()
  end

  @doc "All 27 UFs, in IBGE code order (state.R1 to R3)."
  @spec list() :: [Info.t()]
  def list, do: Enum.map(rows(), &info/1)

  @doc "The UFs of one region, in IBGE code order. The region is trimmed and upper-cased (state.R6)."
  @spec list_by_region(term()) :: {:ok, [Info.t()]} | {:error, Error.t()}
  def list_by_region(region) do
    code = ascii_upcase(Normalise.trimmed(region))

    if code && Regex.match?(@region, code) do
      {:ok, for(row <- rows(), region_of(row) == code, do: info(row))}
    else
      {:error,
       Error.bad_argument(
         "state.listByRegion",
         "region",
         "state.R6",
         "state.listByRegion: region is not one of N, NE, SE, S, CO"
       )}
    end
  end

  @doc "Like `list_by_region/1`, raising on error."
  @spec list_by_region!(term()) :: [Info.t()]
  def list_by_region!(region) do
    region
    |> list_by_region()
    |> Error.unwrap!()
  end

  @doc "The five regions, ordered by code (state.R3)."
  @spec get_regions() :: [Region.t()]
  def get_regions do
    for {code, name} <- Enum.sort(Data.state_regions()), do: %Region{code: code, name: name}
  end

  defp rows, do: StateStates.rows()

  # A bad UF is named by the state domain's own rule (state.R5), not the shared C-NORM-9.
  defp state_uf(function, value) do
    case Uf.of(function, value) do
      {:ok, code} -> {:ok, code}
      {:error, error} -> {:error, %{error | rule: "state.R5"}}
    end
  end

  # The canonical key of `value`, or nil when it is not a key of that shape (state.R4).
  defp key(function, value, pattern) do
    case Normalise.canonical(function, value, "", pattern, "state.R4") do
      {:ok, key} -> key
      {:error, _error} -> nil
    end
  end

  defp info([ibge_code, uf, name, region, _timezone, _capital]),
    do: %Info{ibge_code: ibge_code, uf: uf, name: name, region: region}

  defp region_of([_ibge_code, _uf, _name, region, _timezone, _capital]), do: region

  defp ascii_upcase(nil), do: nil
  defp ascii_upcase(text), do: String.replace(text, ~r/[a-z]/, &String.upcase/1)
end
