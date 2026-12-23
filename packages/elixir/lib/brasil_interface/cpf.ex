# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cpf do
  @moduledoc """
  CPF: Receita Federal number of a natural person (cpf.R1 to cpf.R11).

  `valid?/1` checks the check digits. `format/2`, `parse/1` and `get_info/1` check shape
  only, except `get_info/1`, which needs a valid value.
  """

  alias BrasilInterface.Data
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  defmodule Info do
    @moduledoc "Fiscal region of a valid CPF (cpf.R6)."
    @enforce_keys [:fiscal_region, :states]
    defstruct [:fiscal_region, :states]

    @type t :: %__MODULE__{fiscal_region: String.t(), states: [String.t()]}
  end

  @separators " .-"
  @mask "ddd.ddd.ddd-dd"
  @w1 [10, 9, 8, 7, 6, 5, 4, 3, 2]
  @w2 [11, 10, 9, 8, 7, 6, 5, 4, 3, 2]

  @typedoc "An option of format: `obfuscate: true` hides the first digits (cpf.R8)."
  @type format_option :: {:obfuscate, boolean()}

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` is a valid CPF (cpf.R1 to cpf.R5). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("cpf.isValid", value) do
      {:ok, s} -> check_digits?(s) and not Digits.all_same?(s)
      {:error, _error} -> false
    end
  end

  @doc """
  Return the mask `ddd.ddd.ddd-dd`, or `***.ddd.ddd-**` with `obfuscate: true` (cpf.R8).
  """
  @spec format(String.t(), [format_option()]) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value, opts \\ []) do
    with {:ok, %{obfuscate: obfuscate}} <-
           Options.take("cpf.format", opts, obfuscate: {:boolean, false}),
         {:ok, s} <- canonical("cpf.format", value) do
      shown = if obfuscate, do: "***" <> String.slice(s, 3, 6) <> "**", else: s
      {:ok, Digits.mask(@mask, shown)}
    end
  end

  @doc "Like `format/2`, raising on error."
  @spec format!(String.t(), [format_option()]) :: String.t()
  def format!(value, opts \\ []) do
    value
    |> format(opts)
    |> Error.unwrap!()
  end

  @doc "Return the 11-digit canonical form."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cpf.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Return a random valid CPF in canonical form, or masked with `formatted: true`. Test data only."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []), do: generate(opts, &Enum.random/1)

  @doc false
  @spec generate([generate_option()], ([String.t()] -> String.t())) :: String.t()
  def generate(opts, pick) do
    %{formatted: formatted} = Options.take!("cpf.generate", opts, formatted: {:boolean, false})
    s = random_valid(pick)
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  @doc "Return the fiscal region and its UFs of a valid CPF (cpf.R6)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("cpf.getInfo", value),
         :ok <- not_all_same("cpf.getInfo", s),
         :ok <- check_digits("cpf.getInfo", s) do
      region = String.at(s, 8)
      {:ok, %Info{fiscal_region: region, states: Map.fetch!(Data.cpf_regions(), region)}}
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do:
      Normalise.canonical(function, value, @separators, ~r/\A[0-9]{11}\z/, "cpf.R1",
        symbol: "cpf.R2",
        alphabet: "cpf.R1",
        length: "cpf.R1",
        chars: "0-9"
      )

  defp not_all_same(function, s) do
    if Digits.all_same?(s),
      do:
        {:error,
         Error.new(:invalid_input, function, "#{function}: all 11 digits are the same", "cpf.R5")},
      else: :ok
  end

  defp check_digits(function, s) do
    case wrong_digit_rule(s) do
      nil ->
        :ok

      rule ->
        {:error,
         Error.new(:invalid_check_digit, function, "#{function}: check digits do not match", rule)}
    end
  end

  defp check_digits?(s), do: wrong_digit_rule(s) == nil

  # The rule of the first check digit that is wrong (R3, R4), or nil when both match.
  defp wrong_digit_rule(s) do
    <<base::binary-size(9), dv1::binary-size(1), dv2::binary-size(1)>> = s

    cond do
      Digits.check_digit(base, @w1) != Digits.digit_value(dv1) -> "cpf.R3"
      Digits.check_digit(base <> dv1, @w2) != Digits.digit_value(dv2) -> "cpf.R4"
      true -> nil
    end
  end

  defp random_valid(pick) do
    s = build(pick)
    if Digits.all_same?(s), do: random_valid(pick), else: s
  end

  defp build(pick) do
    base = Digits.random(9, Digits.digits(), pick)
    dv1 = Digits.check_digit(base, @w1)
    dv2 = Digits.check_digit(base <> Integer.to_string(dv1), @w2)
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end
end
