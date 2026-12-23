# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cbo do
  @moduledoc """
  An occupation code of the CBO 2002 list, six digits or NNNN-NN (cbo.R1 to cbo.R3).

  `valid?/1` and `get/1` check the list. `format/1` and `parse/1` check the shape only.
  """

  alias BrasilInterface.Data.CboCbo
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "One occupation of the list (C-NULL-2)."
    @enforce_keys [:code, :title]
    defstruct @enforce_keys

    @type t :: %__MODULE__{code: String.t(), title: String.t()}
  end

  # The printed form NNNN-NN has its hyphen at index 4 (cbo.R2, DEC-122).
  @hyphen_at 4
  @six_digits ~r/\A[0-9]{6}\z/

  @doc "Whether `value` is one of the 2,694 codes of the CBO 2002 list (cbo.R1 to R3). A bad value gives `false`."
  @spec valid?(term()) :: boolean()
  def valid?(value), do: find_row(value) != nil

  @doc "`NNNN-NN`. No list check (cbo.R1, R2)."
  @spec format(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cbo.format", value), do: {:ok, dashed(s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(term()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The six digits, with no hyphen. No list check (cbo.R1, R2)."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cbo.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(term()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The record of a code in the list, or nil (C-NULL-1)."
  @spec get(term()) :: Info.t() | nil
  def get(value) do
    case find_row(value) do
      [code, title] -> %Info{code: code, title: title}
      nil -> nil
    end
  end

  defp find_row(value) do
    case canonical("cbo.get", value) do
      {:ok, key} -> Enum.find(CboCbo.rows(), &(hd(&1) == key))
      {:error, _error} -> nil
    end
  end

  # The cap and the type give cbo.R1 first (C-NORM-8). The ASCII space is a separator anywhere (C-NORM-3).
  defp canonical(function, value) do
    case Normalise.bounded(value) do
      nil -> error(function, "cbo.R1")
      text -> from_text(function, String.replace(text, " ", ""))
    end
  end

  defp from_text(function, spaced) do
    bare = String.replace(spaced, "-", "")

    cond do
      symbol?(spaced) -> error(function, "cbo.R2")
      Regex.match?(@six_digits, bare) -> {:ok, bare}
      true -> error(function, "cbo.R1")
    end
  end

  # A character that is neither a letter nor a number, or a hyphen off index 4 (cbo.R2).
  defp symbol?(spaced) do
    spaced
    |> String.codepoints()
    |> Enum.with_index()
    |> Enum.any?(fn {c, i} ->
      if c == "-", do: i != @hyphen_at, else: not Regex.match?(~r/\A[\p{L}\p{N}]\z/u, c)
    end)
  end

  defp error(function, rule),
    do:
      {:error,
       Error.new(:invalid_input, function, "#{function}: value has the wrong shape", rule)}

  defp dashed(<<head::binary-size(@hyphen_at), last::binary>>), do: head <> "-" <> last
end
