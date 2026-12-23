# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrDate.Words do
  @moduledoc false
  # The date in words (date.convertToWords). BrasilInterface.BrDate delegates its public functions here.

  alias BrasilInterface.Error
  alias BrasilInterface.IsoDate
  alias BrasilInterface.Number

  @months ~w(janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro)

  @doc "The date written out in words, in lower case: `2024-03-02` is `dois de março de dois mil e vinte e quatro` (date.R22)."
  @spec convert_to_words(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def convert_to_words(value) do
    case IsoDate.parse_day(value) do
      nil ->
        {:error,
         Error.new(
           :invalid_input,
           "date.convertToWords",
           "date.convertToWords: value is not an ISO date",
           "date.R21"
         )}

      _day ->
        {:ok, words(value)}
    end
  end

  @doc "Like `convert_to_words/1`, raising on error."
  @spec convert_to_words!(term()) :: String.t()
  def convert_to_words!(value) do
    value
    |> convert_to_words()
    |> Error.unwrap!()
  end

  defp words(<<year::binary-size(4), "-", month::binary-size(2), "-", day::binary-size(2)>>) do
    day_words =
      if String.to_integer(day) == 1, do: "primeiro", else: Number.convert_to_words!(day)

    month_name = Enum.at(@months, String.to_integer(month) - 1)
    year_words = Number.convert_to_words!(year)
    "#{day_words} de #{month_name} de #{year_words}"
  end
end
