# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Renavam do
  @moduledoc """
  RENAVAM: national vehicle registry number (renavam.R1 to renavam.R8).

  A 9-digit historical code is padded with `00` on the left (renavam.R3).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Normalise

  @separators " "
  @w [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @doc "Whether `value` is a valid RENAVAM (renavam.R1 to renavam.R6). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("renavam.isValid", value) do
      {:ok, s} -> check_digit?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return a random valid RENAVAM as 11 digits. Test data only."
  @spec generate() :: String.t()
  def generate do
    base = Digits.random(10, Digits.digits())
    dv = check_digit(base)
    base <> Integer.to_string(dv)
  end

  defp canonical(function, value) do
    with {:ok, s} <-
           Normalise.canonical(
             function,
             value,
             @separators,
             ~r/\A(?:[0-9]{9}|[0-9]{11})\z/,
             "renavam.R1"
           ),
         do: {:ok, String.pad_leading(s, 11, "0")}
  end

  defp check_digit?(s) do
    <<base::binary-size(10), dv::binary-size(1)>> = s
    check_digit(base) == Digits.digit_value(dv)
  end

  # renavam.R6: (s * 10) mod 11, with remainder 10 giving 0.
  defp check_digit(base) do
    total = Digits.weighted_sum(base, @w) * 10

    case rem(total, 11) do
      10 -> 0
      r -> r
    end
  end
end
