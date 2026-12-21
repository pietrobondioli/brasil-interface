# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.IsoDate do
  @moduledoc false
  # Calendar days as integers: days since 1970-01-01, Gregorian, no time or time zone (C-SIG-10).

  @epoch ~D[1970-01-01]

  @doc "The day of a value that is the ISO date of a real day from 0001-01-01 on, else nil."
  @spec parse_day(term()) :: integer() | nil
  def parse_day(value) when is_binary(value) do
    with true <- Regex.match?(~r/\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/, value),
         [y, m, d] =
           value
           |> String.split("-")
           |> Enum.map(&String.to_integer/1),
         true <- y >= 1,
         {:ok, date} <- Date.new(y, m, d) do
      Date.diff(date, @epoch)
    else
      _other -> nil
    end
  end

  def parse_day(_value), do: nil

  @doc "The ISO date of a day."
  @spec iso(integer()) :: String.t()
  def iso(day) do
    day
    |> from_day()
    |> Date.to_iso8601()
  end

  @doc "The same day ten years later; 29 February gives 1 March."
  @spec ten_years_later(integer()) :: integer()
  def ten_years_later(day) do
    %Date{year: y, month: m, day: d} = from_day(day)

    case Date.new(y + 10, m, d) do
      {:ok, date} ->
        Date.diff(date, @epoch)

      {:error, _reason} ->
        march = Date.new!(y + 10, 3, 1)
        Date.diff(march, @epoch)
    end
  end

  defp from_day(day), do: Date.add(@epoch, day)
end
