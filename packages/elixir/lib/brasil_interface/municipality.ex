# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Municipality do
  @moduledoc """
  Brazilian municipalities by their 7-digit IBGE code (municipality.R1 to municipality.R3).

  Lookups never raise for their key: an unknown or malformed key gives `nil`. A bad UF raises.
  """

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

  # The accented letters that fold, by base letter (C-NORM-10).
  @accents %{
    "a" => "áàâãäÁÀÂÃÄ",
    "c" => "çÇ",
    "e" => "éêÉÊ",
    "i" => "íÍ",
    "o" => "óôõÓÔÕ",
    "u" => "úüÚÜ"
  }
  @base for {base, letters} <- @accents,
            <<c::utf8 <- letters>>,
            into: %{},
            do: {<<c::utf8>>, base}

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
    key = fold(wanted)

    Enum.find_value(rows(), fn [code, known, row_uf] ->
      if row_uf == state and fold(known) == key, do: code
    end)
  end

  defp rows, do: MunicipalityMunicipalities.rows()

  # The form two names are compared in: one space between words, no accents, ASCII lower case (R3).
  defp fold(name) do
    name
    |> Normalise.collapse()
    |> String.replace(~r/[A-Z]/, &String.downcase/1)
    |> String.to_charlist()
    |> Enum.map_join(&Map.get(@base, <<&1::utf8>>, <<&1::utf8>>))
  end
end
