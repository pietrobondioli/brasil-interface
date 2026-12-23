# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cnh do
  @moduledoc """
  CNH: national driving licence number (cnh.R1 to cnh.R11).

  The second check digit uses the `dsc` step from the first one (cnh.R4, cnh.R5).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators " "
  @w_dv1 [9, 8, 7, 6, 5, 4, 3, 2, 1]
  @w_dv2 [1, 2, 3, 4, 5, 6, 7, 8, 9]

  @doc "Whether `value` is a valid CNH (cnh.R1 to cnh.R6). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("cnh.isValid", value) do
      {:ok, s} -> check_digits?(s) and not Digits.all_same?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the 11-digit canonical form."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cnh.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Return a random valid CNH. Test data only."
  @spec generate() :: String.t()
  def generate, do: generate(&Enum.random/1)

  @doc false
  @spec generate(([String.t()] -> String.t())) :: String.t()
  def generate(pick) do
    s = build(pick)
    if Digits.all_same?(s), do: generate(pick), else: s
  end

  defp canonical(function, value),
    do:
      Normalise.canonical(function, value, @separators, ~r/\A[0-9]{11}\z/, "cnh.R1",
        symbol: "cnh.R3",
        alphabet: "cnh.R2",
        length: "cnh.R1",
        chars: "0-9"
      )

  defp check_digits?(s) do
    <<base::binary-size(9), c1::binary-size(1), c2::binary-size(1)>> = s
    {dv1, dsc} = dv1_and_dsc(base)
    dv1 == Digits.digit_value(c1) and dv2_for(base, dsc) == Digits.digit_value(c2)
  end

  defp build(pick) do
    base = Digits.random(9, Digits.digits(), pick)
    {dv1, dsc} = dv1_and_dsc(base)
    dv2 = dv2_for(base, dsc)
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end

  # cnh.R4: r1 = s1 mod 11; remainder 10 gives dv1 0 and dsc 2, else dv1 = r1 and dsc 0.
  defp dv1_and_dsc(base) do
    case rem(Digits.weighted_sum(base, @w_dv1), 11) do
      10 -> {0, 2}
      r1 -> {r1, 0}
    end
  end

  # cnh.R5: x2 = (s2 mod 11) - dsc, taken mod 11; dv2 is 0 when x2 >= 10, else x2.
  defp dv2_for(base, dsc) do
    s2 = rem(Digits.weighted_sum(base, @w_dv2), 11)
    x2 = Integer.mod(s2 - dsc, 11)
    if x2 >= 10, do: 0, else: x2
  end
end
