# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cpf do
  @moduledoc """
  CPF: Receita Federal number of a natural person (cpf.R1 to cpf.R11).

  `valid?/1` checks the check digits. `format/2`, `parse/1` and `get_info/1` check shape
  only, except `get_info/1`, which needs a valid value.
  """

  alias BrasilInterface.{Data, Digits, Error, Normalise, Options}

  defmodule Info do
    @moduledoc "Fiscal region of a valid CPF (cpf.R6)."
    @enforce_keys [:fiscal_region, :states]
    defstruct [:fiscal_region, :states]
  end

  @separators " .-"
  @mask "ddd.ddd.ddd-dd"
  @w1 [10, 9, 8, 7, 6, 5, 4, 3, 2]
  @w2 [11, 10, 9, 8, 7, 6, 5, 4, 3, 2]

  @doc "Whether `value` is a valid CPF (cpf.R1 to cpf.R5). A bad value gives `false`."
  def valid?(value) do
    case canonical("cpf.isValid", value) do
      {:ok, s} -> check_digits?(s) and not Digits.all_same?(s)
      {:error, _} -> false
    end
  end

  @doc """
  Return the mask `ddd.ddd.ddd-dd`, or `***.ddd.ddd-**` with `obfuscate: true` (cpf.R8).
  """
  def format(value, opts \\ []) do
    with {:ok, %{obfuscate: obfuscate}} <-
           Options.take("cpf.format", opts, obfuscate: {:boolean, false}),
         {:ok, s} <- canonical("cpf.format", value) do
      shown = if obfuscate, do: "***" <> String.slice(s, 3, 6) <> "**", else: s
      {:ok, Digits.mask(@mask, shown)}
    end
  end

  @doc "Like `format/2`, raising on error."
  def format!(value, opts \\ []), do: value |> format(opts) |> Error.unwrap!()

  @doc "Return the 11-digit canonical form."
  def parse(value), do: canonical("cpf.parse", value)

  @doc "Like `parse/1`, raising on error."
  def parse!(value), do: value |> parse() |> Error.unwrap!()

  @doc "Return a random valid CPF in canonical form, or masked with `formatted: true`. Test data only."
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("cpf.generate", opts, formatted: {:boolean, false})
    s = random_valid()
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  @doc "Return the fiscal region and its UFs of a valid CPF (cpf.R6)."
  def get_info(value) do
    with {:ok, s} <- canonical("cpf.getInfo", value),
         :ok <- not_all_same("cpf.getInfo", s),
         :ok <- check_digits("cpf.getInfo", s) do
      region = String.at(s, 8)
      {:ok, %Info{fiscal_region: region, states: Map.get(Data.cpf_regions(), region, [])}}
    end
  end

  @doc "Like `get_info/1`, raising on error."
  def get_info!(value), do: value |> get_info() |> Error.unwrap!()

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, ~r/\A[0-9]{11}\z/)

  defp not_all_same(function, s) do
    if Digits.all_same?(s),
      do:
        {:error, Error.new(:invalid_input, function, "#{function}: all 11 digits are the same")},
      else: :ok
  end

  defp check_digits(function, s) do
    if check_digits?(s),
      do: :ok,
      else:
        {:error,
         Error.new(:invalid_check_digit, function, "#{function}: check digits do not match")}
  end

  defp check_digits?(s) do
    <<base::binary-size(9), dv1::binary-size(1), dv2::binary-size(1)>> = s

    Digits.mod11(Digits.weighted_sum(base, @w1)) == Digits.digit_value(dv1) and
      Digits.mod11(Digits.weighted_sum(base <> dv1, @w2)) == Digits.digit_value(dv2)
  end

  defp random_valid do
    s = build()
    if Digits.all_same?(s), do: random_valid(), else: s
  end

  defp build do
    base = Digits.random(9, Digits.digits())
    dv1 = Digits.mod11(Digits.weighted_sum(base, @w1))
    dv2 = Digits.mod11(Digits.weighted_sum(base <> Integer.to_string(dv1), @w2))
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end
end
