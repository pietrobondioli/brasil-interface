# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Vin do
  @moduledoc """
  VIN (chassi): the 17-character number that identifies a vehicle (vin.R1 to vin.R9).

  Position 10 is a model year code (vin.R3, R4). `mode: :strict` also checks position 9 against
  the check digit from the weights and transliteration (vin.R6 to R8). The default is
  `:permissive`, which does not check position 9 (vin.R5, R9, DEC-65).

  `valid?/2` gives `false` for a bad value. A bad mode raises `invalid_argument`.
  """

  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  @separators " "
  # Position 10 is a model year code (vin.R4); the other positions use the alphabet (vin.R2).
  @shape ~r/\A[0-9A-HJ-NPR-Z]{9}[A-HJ-NPR-TV-Y1-9][0-9A-HJ-NPR-Z]{7}\z/
  @weights [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]
  @transliteration [1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9]
  @letter_values ~c"ABCDEFGHJKLMNPRSTUVWXYZ"
                 |> Enum.zip(@transliteration)
                 |> Map.new()

  @typedoc "An option of valid?: `mode` is `:permissive` (default) or `:strict`."
  @type option :: {:mode, :permissive | :strict}

  @doc """
  Whether `value` is a VIN: 17 characters, the alphabet and the model year code (vin.R1 to R4).
  In `:strict` mode position 9 must also match the check digit (vin.R6). Case and spaces are
  normalised. A bad value gives `false`. A bad mode raises `invalid_argument`.
  """
  @spec valid?(term(), [option()]) :: boolean()
  def valid?(value, opts \\ []) do
    %{mode: mode} =
      Options.take!("vin.isValid", opts, mode: {[:permissive, :strict], :permissive})

    case Normalise.canonical("vin.isValid", value, @separators, @shape, "vin.R1") do
      {:ok, vin} -> mode == :permissive or check_digit?(vin)
      {:error, _error} -> false
    end
  end

  # vin.R6 and R7: the weighted sum mod 11 is the digit of position 9, or X when it is 10.
  defp check_digit?(vin) do
    total =
      vin
      |> String.to_charlist()
      |> Enum.zip(@weights)
      |> Enum.map(fn {char, weight} -> value(char) * weight end)
      |> Enum.sum()

    expected =
      case rem(total, 11) do
        10 -> "X"
        digit -> Integer.to_string(digit)
      end

    String.at(vin, 8) == expected
  end

  # vin.R8: a digit is its own value, and a letter has the value of the transliteration table.
  defp value(char) when char in ?0..?9, do: char - ?0
  defp value(char), do: Map.fetch!(@letter_values, char)
end
