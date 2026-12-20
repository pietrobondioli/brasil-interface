# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cnh do
  @moduledoc """
  CNH: national driving licence number (cnh.R1 to cnh.R11).

  The second check digit uses the `dsc` step from the first one (cnh.R4, cnh.R5).
  """

  alias BrasilInterface.{Digits, Error, Normalise}

  @separators " "
  @w_dv1 [9, 8, 7, 6, 5, 4, 3, 2, 1]
  @w_dv2 [1, 2, 3, 4, 5, 6, 7, 8, 9]

  @doc "Whether `value` is a valid CNH (cnh.R1 to cnh.R6). A bad value gives `false`."
  def valid?(value) do
    case canonical("cnh.isValid", value) do
      {:ok, s} -> check_digits?(s) and not Digits.all_same?(s)
      {:error, _} -> false
    end
  end

  @doc "Return the 11-digit canonical form."
  def parse(value), do: canonical("cnh.parse", value)

  @doc "Like `parse/1`, raising on error."
  def parse!(value), do: value |> parse() |> Error.unwrap!()

  @doc "Return a random valid CNH. Test data only."
  def generate do
    s = build()
    if Digits.all_same?(s), do: generate(), else: s
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, ~r/\A[0-9]{11}\z/)

  defp check_digits?(s) do
    <<base::binary-size(9), c1::binary-size(1), c2::binary-size(1)>> = s
    {dv1, dsc} = dv1_and_dsc(base)
    dv1 == Digits.digit_value(c1) and dv2_for(base, dsc) == Digits.digit_value(c2)
  end

  defp build do
    base = Digits.random(9, Digits.digits())
    {dv1, dsc} = dv1_and_dsc(base)
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2_for(base, dsc))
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
    x2 = Integer.mod(rem(Digits.weighted_sum(base, @w_dv2), 11) - dsc, 11)
    if x2 >= 10, do: 0, else: x2
  end
end
