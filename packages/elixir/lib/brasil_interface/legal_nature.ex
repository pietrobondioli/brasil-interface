# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.LegalNature do
  @moduledoc """
  Legal nature (natureza jurídica): the 92 codes of the TNJ 2021 table, shown as `NNN-D`
  (legalNature.R1 to legalNature.R14).

  `valid?/1` and `get/1` answer for the table. `format/1` and `parse/1` check the shape only.
  """

  alias BrasilInterface.Data
  alias BrasilInterface.Data.LegalNatureLegalNature
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The record of a legal nature code: its name and its category, the first digit (legalNature.R9, R10)."
    defstruct [:code, :description, :category]

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            category: String.t()
          }
  end

  @separators "- "
  @shape ~r/\A[0-9]{4}\z/
  @mask "ddd-d"
  # Every shape failure, a value over the cap or not text included, breaks legalNature.R8 (DEC-223, DEC-225).
  @rule "legalNature.R8"

  @doc "Whether `value` is one of the 92 codes of the table (legalNature.R3). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when the value is not one of the 92 codes. Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    case canonical("legalNature.get", value) do
      {:ok, s} -> Enum.find_value(rows(), &(hd(&1) == s && info(&1)))
      {:error, _error} -> nil
    end
  end

  @doc "The name of a code, or nil when the value is not one of the 92 codes. Never raises for its key."
  @spec get_description(String.t()) :: String.t() | nil
  def get_description(value),
    do: with(%Info{description: description} <- get(value), do: description)

  @doc "Return the display form `NNN-D` (legalNature.R12). Checks the shape only, not the table."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("legalNature.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 4-digit canonical form (legalNature.R13). Checks the shape only, not the table."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("legalNature.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "A code of the table, for test data only (C-SIG-5). Never use it as a real code."
  @spec generate() :: String.t()
  def generate, do: hd(Enum.random(rows()))

  @doc "The 92 records, in ascending code order (legalNature.R5, R14)."
  @spec list() :: [Info.t()]
  def list, do: Enum.map(rows(), &info/1)

  @doc """
  The records of one category, in ascending code order (legalNature.R10, R14). The category is
  trimmed (legalNature.R6). An `invalid_argument` names `category` for anything that is not 1 to 5.
  """
  @spec list_by_category(String.t()) :: {:ok, [Info.t()]} | {:error, Error.t()}
  def list_by_category(category) do
    digit = Normalise.trimmed(category)

    if Map.has_key?(Data.legal_nature_categories(), digit) do
      {:ok, for(row <- rows(), List.last(row) == digit, do: info(row))}
    else
      {:error,
       Error.bad_argument(
         "legalNature.listByCategory",
         "category",
         "legalNature.R10",
         "legalNature.listByCategory: category must be 1, 2, 3, 4 or 5"
       )}
    end
  end

  @doc "Like `list_by_category/1`, raising on error."
  @spec list_by_category!(String.t()) :: [Info.t()]
  def list_by_category!(category) do
    category
    |> list_by_category()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, @rule)

  defp rows, do: LegalNatureLegalNature.rows()

  defp info([code, description, category]),
    do: %Info{code: code, description: description, category: category}
end
