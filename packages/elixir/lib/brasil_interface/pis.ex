# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Pis do
  @moduledoc """
  PIS: social integration number of a worker (pis.R1 to pis.R9).

  All-same digits are rejected (pis.R6). Only 00000000000 passes the check digit among them,
  so this is the same as rejecting that one value.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  @separators " .-"
  @mask "ddd.ddddd.dd-d"
  @w [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` is a valid PIS (pis.R1 to pis.R6). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("pis.isValid", value) do
      {:ok, s} -> check_digit?(s) and not Digits.all_same?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the mask `ddd.ddddd.dd-d`."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("pis.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 11-digit canonical form."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("pis.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Return a random valid PIS in canonical form, or masked with `formatted: true`. Test data only."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []), do: generate(opts, &Enum.random/1)

  @doc false
  @spec generate([generate_option()], ([String.t()] -> String.t())) :: String.t()
  def generate(opts, pick) do
    %{formatted: formatted} = Options.take!("pis.generate", opts, formatted: {:boolean, false})
    s = random_valid(pick)
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do:
      Normalise.canonical(function, value, @separators, ~r/\A[0-9]{11}\z/, "pis.R1",
        symbol: "pis.R2",
        alphabet: "pis.R1",
        length: "pis.R1",
        chars: "0-9"
      )

  defp check_digit?(s) do
    <<base::binary-size(10), dv::binary-size(1)>> = s
    Digits.check_digit(base, @w) == Digits.digit_value(dv)
  end

  defp random_valid(pick) do
    s = build(pick)
    if Digits.all_same?(s), do: random_valid(pick), else: s
  end

  defp build(pick) do
    base = Digits.random(10, Digits.digits(), pick)
    dv = Digits.check_digit(base, @w)
    base <> Integer.to_string(dv)
  end
end
