# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.RetryAfter do
  @moduledoc false
  # The HTTP-date form of Retry-After (C-NET-3). The three forms of RFC 9110 section 5.6.7 are read as
  # UTC, with no locale or time zone. A weekday name is not checked, as in the TS client.

  @months ~w(Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec)

  @doc """
  Seconds from now until an HTTP date, 0 when it is past. Nil for text in none of the forms, or for
  a date that does not exist.
  """
  @spec seconds(String.t()) :: non_neg_integer() | nil
  def seconds(text) do
    forms = [
      ~r/\A[A-Z][a-z]{2}, (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4}) (?<time>[0-9:]{8}) GMT\z/,
      ~r/\A[A-Z][a-z]{5,8}, (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2}) (?<time>[0-9:]{8}) GMT\z/,
      ~r/\A[A-Z][a-z]{2} (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>[0-9:]{8}) (?<year>[0-9]{4})\z/
    ]

    case Enum.find_value(forms, &Regex.named_captures(&1, text)) do
      nil -> nil
      parts -> until(parts)
    end
  end

  defp until(parts) do
    case moment(parts) do
      nil -> nil
      moment -> max(0, :calendar.datetime_to_gregorian_seconds(moment) - now())
    end
  end

  # The date and time a reply names, or nil for a date that does not exist or a time out of range.
  defp moment(parts) do
    %{"day" => day, "month" => month, "year" => year, "time" => time} = parts

    with index when is_integer(index) <- Enum.find_index(@months, &(&1 == month)),
         date = {full_year(year), index + 1, day_number(day)},
         clock = {_hour, _minute, _second} <- clock(time),
         true <- in_range?(date, clock) do
      {date, clock}
    else
      _other -> nil
    end
  end

  defp in_range?(date, {hour, minute, second}),
    do: :calendar.valid_date(date) and hour < 24 and minute < 60 and second < 60

  # The day of the month, which the asctime form writes with a leading space.
  defp day_number(day) do
    day
    |> String.trim()
    |> String.to_integer()
  end

  defp clock(time) do
    [hour, minute, second] =
      time
      |> String.split(":")
      |> Enum.map(&String.to_integer/1)

    {hour, minute, second}
  end

  # A four-digit year as it is. A two-digit one is in this century, or in the last one when that
  # would be more than 50 years ahead (C-NET-3).
  defp full_year(year) when byte_size(year) == 4, do: String.to_integer(year)

  defp full_year(year) do
    {{now_year, _month, _day}, _time} = :calendar.universal_time()
    near = now_year - rem(now_year, 100) + String.to_integer(year)
    if near > now_year + 50, do: near - 100, else: near
  end

  defp now, do: :calendar.datetime_to_gregorian_seconds(:calendar.universal_time())
end
