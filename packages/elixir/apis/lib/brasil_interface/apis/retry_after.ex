# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.RetryAfter do
  @moduledoc false
  # The HTTP-date form of Retry-After (C-NET-3). The three forms of RFC 9110 section 5.6.7 are read as
  # UTC, with no locale or time zone. The weekday is one of the seven names (DEC-344).

  @months ~w(Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec)
  @short_days "Mon|Tue|Wed|Thu|Fri|Sat|Sun"
  @long_days "Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday"
  # DEC-343: a wait longer than this is no wait.
  @max_seconds 2_147_483_647

  @doc """
  Seconds from now until an HTTP date, 0 when it is past. Nil for text in none of the forms, for
  a date that does not exist, or for a wait over 2147483647 seconds.
  """
  @spec seconds(String.t(), integer()) :: non_neg_integer() | nil
  def seconds(text, now \\ now()) do
    forms = [
      ~r/\A(?:#{@short_days}), (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4}) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) GMT\z/,
      ~r/\A(?:#{@long_days}), (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2}) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) GMT\z/,
      ~r/\A(?:#{@short_days}) (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>[0-9]{2}:[0-9]{2}:[0-9]{2}) (?<year>[0-9]{4})\z/
    ]

    case Enum.find_value(forms, &Regex.named_captures(&1, text)) do
      nil -> nil
      parts -> until(parts, now)
    end
  end

  @doc "The seconds as they are when they are at most 2147483647, else nil (DEC-343)."
  @spec within(non_neg_integer()) :: non_neg_integer() | nil
  def within(seconds) when seconds <= @max_seconds, do: seconds
  def within(_seconds), do: nil

  # `now/0` counts whole seconds, so the difference is the wait rounded up to a whole second (C-NET-3).
  defp until(parts, now) do
    case moment(parts) do
      nil -> nil
      moment -> within(max(0, :calendar.datetime_to_gregorian_seconds(moment) - now))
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

  # Year 0000 is no date a reply can name (C-NET-3). The calendar counts it, so it is refused here.
  defp in_range?({year, _month, _day} = date, {hour, minute, second}),
    do: year > 0 and :calendar.valid_date(date) and hour < 24 and minute < 60 and second < 60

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

  @doc false
  @spec now() :: non_neg_integer()
  def now, do: :calendar.datetime_to_gregorian_seconds(:calendar.universal_time())
end
