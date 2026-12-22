# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cnpj do
  @moduledoc """
  CNPJ: company number, numeric or alphanumeric since 07/2026 (cnpj.R1 to cnpj.R14).

  Letters are allowed in positions 1-12 and are upper-cased before the check.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  @separators " ./-"
  @mask "dd.ddd.ddd/dddd-dd"
  @w1 [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
  @w2 [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` is a valid CNPJ (cnpj.R1 to cnpj.R7). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("cnpj.isValid", value) do
      {:ok, s} -> check_digits?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the mask `dd.ddd.ddd/dddd-dd`."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cnpj.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 14-character canonical form."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cnpj.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Return a random valid CNPJ in canonical form, or masked with `formatted: true`. Test data only."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("cnpj.generate", opts, formatted: {:boolean, false})
    s = build()
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, ~r/\A[0-9A-Z]{12}[0-9]{2}\z/, "cnpj.R1")

  defp check_digits?(s) do
    <<base::binary-size(12), dv1::binary-size(1), dv2::binary-size(1)>> = s

    Digits.check_digit(base, @w1) == Digits.digit_value(dv1) and
      Digits.check_digit(base <> dv1, @w2) == Digits.digit_value(dv2)
  end

  defp build do
    base = Digits.random(12, Digits.alnum_upper())
    dv1 = Digits.check_digit(base, @w1)
    dv2 = Digits.check_digit(base <> Integer.to_string(dv1), @w2)
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end
end
