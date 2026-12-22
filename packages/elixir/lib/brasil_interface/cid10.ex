# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cid10 do
  @moduledoc """
  A CID-10 code of the list, 3 or 4 characters (cid10.R1 to cid10.R6).

  `valid?/1` and `get/1` check the list. `format/1` and `parse/1` check the shape only.
  """

  alias BrasilInterface.Data.Cid10Cid10
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "One code of the list (C-NULL-2). A flag is nil when the source leaves it empty."
    @enforce_keys [:code, :description, :classif, :restr_sexo, :causa_obito]
    defstruct @enforce_keys

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            classif: String.t() | nil,
            restr_sexo: String.t() | nil,
            causa_obito: String.t() | nil
          }
  end

  @separators ". "
  @shape ~r/\A[A-Z][0-9]{2}[0-9]?\z/

  @doc "Whether `value` is a code of the CID-10 list (cid10.R1 to R3). A bad value gives `false`."
  @spec valid?(term()) :: boolean()
  def valid?(value), do: find_row(value) != nil

  @doc "`AAA.D` for four characters and `AAA` for three. No list check (cid10.R1, R2)."
  @spec format(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cid10.format", value), do: {:ok, dotted(s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(term()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The canonical form, `AAA` or `AAAD`, with no dot. No list check."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cid10.parse", value)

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
      [code, description, classif, restr_sexo, causa_obito] ->
        %Info{
          code: code,
          description: description,
          classif: classif,
          restr_sexo: restr_sexo,
          causa_obito: causa_obito
        }

      nil ->
        nil
    end
  end

  defp find_row(value) do
    case canonical("cid10.get", value) do
      {:ok, key} -> Enum.find(Cid10Cid10.rows(), &(hd(&1) == key))
      {:error, _error} -> nil
    end
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # C-ERR-3: a character that is neither a letter nor a number is cid10.R2. Otherwise the alphabet or
  # the length is wrong: cid10.R1.
  defp rule(shape) do
    if is_binary(shape) and shape =~ ~r/[^\p{L}\p{N}]/u, do: "cid10.R2", else: "cid10.R1"
  end

  defp dotted(<<head::binary-size(3), last::binary-size(1)>>), do: head <> "." <> last
  defp dotted(s), do: s
end
