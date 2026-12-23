# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.CreditCard do
  @moduledoc """
  Payment card number (PAN): 12 to 19 digits, the last one a Luhn check digit (creditCard.R1 to R7).

  `valid?/1` checks the length and the Luhn sum. It does not check the brand, the BIN or the
  issuer (creditCard.R6). A bad value gives `false`, and nothing raises.
  """

  alias BrasilInterface.Normalise

  @separators " "
  @shape ~r/\A[0-9]{12,19}\z/

  @doc "Whether `value` is 12 to 19 digits whose Luhn sum is a multiple of 10 (creditCard.R1 to R4, R7)."
  @spec valid?(term()) :: boolean()
  def valid?(value) do
    case Normalise.canonical("creditCard.isValid", value, @separators, @shape, "creditCard.R1") do
      {:ok, digits} -> luhn?(digits)
      {:error, _error} -> false
    end
  end

  # creditCard.R4: counting from the right, every second digit is doubled, and a double above 9 loses 9.
  defp luhn?(digits) do
    sum =
      digits
      |> String.reverse()
      |> String.to_charlist()
      |> Enum.with_index()
      |> Enum.map(fn {char, index} -> luhn_value(char - ?0, rem(index, 2)) end)
      |> Enum.sum()

    rem(sum, 10) == 0
  end

  defp luhn_value(digit, 0), do: digit

  defp luhn_value(digit, 1) do
    doubled = digit * 2
    if doubled > 9, do: doubled - 9, else: doubled
  end
end
