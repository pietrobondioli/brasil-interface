# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cnpj do
  @moduledoc """
  CNPJ: company number, numeric or alphanumeric since 07/2026 (cnpj.R1 to cnpj.R14).

  Letters are allowed in positions 1-12 and are upper-cased before the check.
  """

  alias BrasilInterface.{Digits, Error, Normalise, Options}

  @separators " ./-"
  @mask "dd.ddd.ddd/dddd-dd"
  @w1 [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
  @w2 [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @doc "Whether `value` is a valid CNPJ (cnpj.R1 to cnpj.R7). A bad value gives `false`."
  def valid?(value) do
    case canonical("cnpj.isValid", value) do
      {:ok, s} -> check_digits?(s)
      {:error, _} -> false
    end
  end

  @doc "Return the mask `dd.ddd.ddd/dddd-dd`."
  def format(value) do
    with {:ok, s} <- canonical("cnpj.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  def format!(value), do: value |> format() |> Error.unwrap!()

  @doc "Return the 14-character canonical form."
  def parse(value), do: canonical("cnpj.parse", value)

  @doc "Like `parse/1`, raising on error."
  def parse!(value), do: value |> parse() |> Error.unwrap!()

  @doc "Return a random valid CNPJ in canonical form, or masked with `formatted: true`. Test data only."
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("cnpj.generate", opts, formatted: {:boolean, false})
    s = build()
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, ~r/\A[0-9A-Z]{12}[0-9]{2}\z/)

  defp check_digits?(s) do
    <<base::binary-size(12), dv1::binary-size(1), dv2::binary-size(1)>> = s

    Digits.mod11(Digits.weighted_sum(base, @w1)) == Digits.digit_value(dv1) and
      Digits.mod11(Digits.weighted_sum(base <> dv1, @w2)) == Digits.digit_value(dv2)
  end

  defp build do
    base = Digits.random(12, Digits.alnum_upper())
    dv1 = Digits.mod11(Digits.weighted_sum(base, @w1))
    dv2 = Digits.mod11(Digits.weighted_sum(base <> Integer.to_string(dv1), @w2))
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end
end
