# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cep do
  @moduledoc """
  CEP: Correios postal code, 8 digits shown as `00000-000` (cep.R1 to cep.R7).

  Only the shape is checked offline (cep.R4, cep.R5): a CEP has no check digit of its own.
  `generate/1` is test data only.
  """

  alias BrasilInterface.Data.CepCepRanges
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  @separators ".- "
  @mask "ddddd-ddd"

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` has the shape of a CEP (cep.R1 to cep.R5). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: match?({:ok, _s}, canonical("cep.isValid", value))

  @doc "Return the mask `00000-000` (cep.R6)."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cep.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  defmodule State do
    @moduledoc "The UF that owns a CEP's range (cep.R19)."
    @enforce_keys [:uf]
    defstruct [:uf]

    @type t :: %__MODULE__{uf: String.t()}
  end

  @doc "The canonical form, 8 digits with no mask. A bad shape is invalid_input (cep.R1 to R3)."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cep.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(term()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc """
  The UF that owns the CEP's range (cep.R19). A bad shape is invalid_input (cep.R1 to R3);
  00000000 to 00999999 is out_of_range (cep.R21); a CEP in a range with no UF is unsupported (cep.R20).
  """
  @spec get_state(term()) :: {:ok, State.t()} | {:error, Error.t()}
  def get_state(value) do
    with {:ok, s} <- canonical("cep.getState", value) do
      if s < "01000000" do
        {:error,
         Error.new(
           :out_of_range,
           "cep.getState",
           "cep.getState: 00000000 to 00999999 is out of range",
           "cep.R21"
         )}
      else
        state_of(s)
      end
    end
  end

  @doc "Like `get_state/1`, raising on error."
  @spec get_state!(term()) :: State.t()
  def get_state!(value) do
    value
    |> get_state()
    |> Error.unwrap!()
  end

  # The table covers 01000000 to 99999999 with no gap (cep.R22): the first range that ends at or after s holds it.
  defp state_of(s) do
    [_start, _end, uf, _note] =
      Enum.find(CepCepRanges.rows(), fn [_start, finish, _uf, _note] -> s <= finish end)

    if uf == "" do
      {:error,
       Error.new(
         :unsupported,
         "cep.getState",
         "cep.getState: no UF for this CEP range",
         "cep.R20"
       )}
    else
      {:ok, %State{uf: uf}}
    end
  end

  @doc "Return a random 8-digit CEP in canonical form, or masked with `formatted: true`. Test data only (cep.R7)."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("cep.generate", opts, formatted: {:boolean, false})
    s = Digits.random(8, Digits.digits())
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, ~r/\A[0-9]{8}\z/, &rule/1)

  # C-ERR-3: the rule that failed. Not text is R1. A character that is neither a separator nor a
  # letter or digit is R2. A letter, or a digit that is not ASCII 0-9, is R3. Anything else is the
  # length, R1.
  defp rule(nil), do: "cep.R1"

  defp rule(shape) do
    cond do
      shape =~ ~r/[^\p{L}\p{N}]/u -> "cep.R2"
      shape =~ ~r/[^0-9]/ -> "cep.R3"
      true -> "cep.R1"
    end
  end
end
