# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Pis do
  @moduledoc """
  PIS: social integration number of a worker (pis.R1 to pis.R9).

  All-same digits are rejected (pis.R6). Only 00000000000 passes the check digit among them,
  so this is the same as rejecting that one value.
  """

  alias BrasilInterface.{Digits, Error, Normalise, Options}

  @separators " .-"
  @mask "ddd.ddddd.dd-d"
  @w [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @doc "Whether `value` is a valid PIS (pis.R1 to pis.R6). A bad value gives `false`."
  def valid?(value) do
    case canonical("pis.isValid", value) do
      {:ok, s} -> check_digit?(s) and not Digits.all_same?(s)
      {:error, _} -> false
    end
  end

  @doc "Return the mask `ddd.ddddd.dd-d`."
  def format(value) do
    with {:ok, s} <- canonical("pis.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  def format!(value), do: value |> format() |> Error.unwrap!()

  @doc "Return the 11-digit canonical form."
  def parse(value), do: canonical("pis.parse", value)

  @doc "Like `parse/1`, raising on error."
  def parse!(value), do: value |> parse() |> Error.unwrap!()

  @doc "Return a random valid PIS in canonical form, or masked with `formatted: true`. Test data only."
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("pis.generate", opts, formatted: {:boolean, false})
    s = random_valid()
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, ~r/\A[0-9]{11}\z/)

  defp check_digit?(s) do
    <<base::binary-size(10), dv::binary-size(1)>> = s
    Digits.mod11(Digits.weighted_sum(base, @w)) == Digits.digit_value(dv)
  end

  defp random_valid do
    s = build()
    if Digits.all_same?(s), do: random_valid(), else: s
  end

  defp build do
    base = Digits.random(10, Digits.digits())
    base <> Integer.to_string(Digits.mod11(Digits.weighted_sum(base, @w)))
  end
end
