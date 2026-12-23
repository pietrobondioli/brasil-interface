# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cest do
  @moduledoc """
  CEST, the tax substitution code: 7 digits, shown as `SS.III.SS`, with its items in force (cest.R1
  to cest.R9). `valid?/1` and `get/1` answer for the table of 22/12/2026. `format/1` and `parse/1`
  check the shape only.
  """

  alias BrasilInterface.Data.CestCest
  alias BrasilInterface.Data.CestSegments
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Item do
    @moduledoc "One item in force of a CEST code (cest.R6): annex, item, NCM entries as printed, description."
    defstruct [:annex, :item, :ncm, :description]

    @type t :: %__MODULE__{
            annex: String.t(),
            item: String.t(),
            ncm: [String.t()],
            description: String.t()
          }
  end

  defmodule Info do
    @moduledoc "The record of a CEST code (cest.R6): the code, its segment name and its items in force."
    defstruct [:cest, :segment, :items]

    @type t :: %__MODULE__{cest: String.t(), segment: String.t(), items: [Item.t()]}
  end

  @separators ". "
  @shape ~r/\A[0-9]{7}\z/
  @mask "dd.ddd.dd"

  @doc "Whether `value` is an item in force in the table of 22/12/2026 (cest.R1 to cest.R5). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: get(value) != nil

  @doc "The record of a code, or nil when it is not an item in force (cest.R4, cest.R5). Never raises for its key."
  @spec get(String.t()) :: Info.t() | nil
  def get(value) do
    with {:ok, s} <- canonical("cest.get", value),
         segment when segment != nil <- segment_name(s),
         [_first | _more] = rows <- rows_of(s) do
      %Info{cest: s, segment: segment, items: items(rows)}
    else
      _other -> nil
    end
  end

  @doc "Return the display form `SS.III.SS` (cest.R7). Checks the shape only (C-SIG-2)."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cest.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 7-digit canonical form (cest.R8). Checks the shape only (C-SIG-2)."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cest.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp segment_name(s),
    do:
      Enum.find_value(CestSegments.rows(), fn [code, name] ->
        if code == String.slice(s, 0, 2), do: name
      end)

  defp rows_of(s),
    do: Enum.filter(CestCest.rows(), fn [cest | _rest] -> String.replace(cest, ".", "") == s end)

  # The rows of an item are adjacent in the table: each run of rows with one annex and item is an item.
  defp items(rows) do
    rows
    |> Enum.chunk_by(fn [_cest, annex, item | _rest] -> {annex, item} end)
    |> Enum.map(fn [[_cest, annex, item, _ncm, description] | _rest] = group ->
      ncm = for [_cest, _annex, _item, ncm, _description] <- group, ncm != nil, do: ncm
      %Item{annex: annex, item: item, ncm: ncm, description: description}
    end)
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # cest.R3 for a character that is neither a letter nor a digit; cest.R1 for every other wrong shape.
  defp rule(nil), do: "cest.R1"

  defp rule(shape) do
    if shape =~ ~r/[^\p{L}\p{N}]/u, do: "cest.R3", else: "cest.R1"
  end
end
