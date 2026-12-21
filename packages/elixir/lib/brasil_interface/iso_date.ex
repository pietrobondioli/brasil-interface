# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.IsoDate do
  @moduledoc false
  # Calendar days as integers: days since 1970-01-01, Gregorian, with no time or time zone (C-SIG-10).

  @epoch ~D[1970-01-01]
  @first Date.diff(~D[0001-01-01], @epoch)
  @last Date.diff(~D[9999-12-31], @epoch)

  @doc "The day of a value that is the ISO date of a real day from 0001-01-01 on, else nil."
  @spec parse_day(term()) :: integer() | nil
  def parse_day(value) when is_binary(value) do
    with true <- Regex.match?(~r/\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/, value),
         [y, m, d] <- numbers(value),
         true <- y >= 1,
         {:ok, date} <- Date.new(y, m, d) do
      Date.diff(date, @epoch)
    else
      _other -> nil
    end
  end

  def parse_day(_value), do: nil

  @doc "Whether a day lies from 0001-01-01 to 9999-12-31."
  @spec in_range?(integer()) :: boolean()
  def in_range?(day), do: day >= @first and day <= @last

  @doc "The ISO date of a day."
  @spec iso(integer()) :: String.t()
  def iso(day) do
    day
    |> from_day()
    |> Date.to_iso8601()
  end

  @doc "The day of a year, month and day that exist."
  @spec day_in(integer(), pos_integer(), pos_integer()) :: integer()
  def day_in(y, m, d) do
    date = Date.new!(y, m, d)
    Date.diff(date, @epoch)
  end

  @doc "0 for Sunday to 6 for Saturday."
  @spec weekday(integer()) :: 0..6
  def weekday(day) do
    day
    |> from_day()
    |> Date.day_of_week()
    |> rem(7)
  end

  @doc "The date of a day."
  @spec from_day(integer()) :: Date.t()
  def from_day(day), do: Date.add(@epoch, day)

  defp numbers(value) do
    value
    |> String.split("-")
    |> Enum.map(&String.to_integer/1)
  end
end
