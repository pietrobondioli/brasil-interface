# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrDate do
  @moduledoc """
  Brazilian national and state holidays (date.R1 to date.R14) and business days (date.R17 to date.R20).
  Dates are ISO strings (C-SIG-10).

  A row of the holiday table counts for a date when its law was in force then (C-SIG-11). A UF
  whose rows are on hold raises `unsupported` for every date.
  """

  alias BrasilInterface.Data
  alias BrasilInterface.Error
  alias BrasilInterface.IsoDate
  alias BrasilInterface.Number
  alias BrasilInterface.Options
  alias BrasilInterface.Uf

  defmodule Holiday do
    @moduledoc "A holiday of a year: its ISO date, name and scope (`BR` or a UF)."
    @enforce_keys [:date, :name, :scope]
    defstruct [:date, :name, :scope]

    @type t :: %__MODULE__{date: String.t(), name: String.t(), scope: String.t()}
  end

  @typedoc "An option: `uf` adds that state's holidays to the national ones."
  @type option :: {:uf, String.t() | nil}

  @doc """
  Whether `date` is a holiday in the national scope, or in `uf` when given (date.R1 to R5).
  A bad option or UF, or a UF on hold, raises. A value that is not a date is false.
  """
  @spec holiday?(String.t(), [option()]) :: boolean()
  def holiday?(date, opts \\ []) do
    rows =
      "date.isHoliday"
      |> rows_for(opts)
      |> Error.unwrap!()

    holiday_on?(rows, date)
  end

  @doc "The holidays of a year, by date then scope (date.R6 to R14)."
  @spec get_holidays(term(), [option()]) :: {:ok, [Holiday.t()]} | {:error, Error.t()}
  def get_holidays(year, opts \\ []) do
    with {:ok, rows} <- rows_for("date.getHolidays", opts),
         :ok <- check_year(year) do
      holidays = Enum.flat_map(rows, &holiday_in(&1, year))
      {:ok, Enum.sort_by(holidays, &{&1.date, &1.scope, &1.name})}
    end
  end

  @doc "Like `get_holidays/2`, raising on error."
  @spec get_holidays!(term(), [option()]) :: [Holiday.t()]
  def get_holidays!(year, opts \\ []) do
    year
    |> get_holidays(opts)
    |> Error.unwrap!()
  end

  @doc """
  Whether `date` is a business day: Monday to Friday and not a holiday of the scope (date.R17).
  A value that is not a date is false (DEC-260). A bad option or UF raises, as `holiday?/2` does.
  """
  @spec business_day?(term(), [option()]) :: boolean()
  def business_day?(date, opts \\ []) do
    rows =
      "date.isBusinessDay"
      |> rows_for(opts)
      |> Error.unwrap!()

    case IsoDate.parse_day(date) do
      nil -> false
      day -> elem(business?(rows, day, %{}), 0)
    end
  end

  @doc "The n-th business day after `date`. With n = 0 it returns `date` (date.R18)."
  @spec add_business_days(term(), term(), [option()]) :: {:ok, String.t()} | {:error, Error.t()}
  def add_business_days(date, n, opts \\ []), do: walk("date.addBusinessDays", date, n, opts, 1)

  @doc "The n-th business day before `date`. With n = 0 it returns `date` (date.R19)."
  @spec sub_business_days(term(), term(), [option()]) :: {:ok, String.t()} | {:error, Error.t()}
  def sub_business_days(date, n, opts \\ []), do: walk("date.subBusinessDays", date, n, opts, -1)

  @doc """
  The business days d with `start_date` < d <= `end_date`. Negative when `end_date` is before
  `start_date` (date.R20).
  """
  @spec difference_in_business_days(term(), term(), [option()]) ::
          {:ok, integer()} | {:error, Error.t()}
  def difference_in_business_days(start_date, end_date, opts \\ []) do
    function = "date.differenceInBusinessDays"

    with {:ok, rows} <- rows_for(function, opts),
         {:ok, start} <- check_date(function, start_date),
         {:ok, finish} <- check_date(function, end_date) do
      forward? = start <= finish
      {lo, hi} = if forward?, do: {start, finish}, else: {finish, start}
      count = count_between(rows, lo, hi)
      {:ok, if(forward?, do: count, else: -count)}
    end
  end

  # The business days in (lo, hi]. Holidays of each year are read once, as in `count_business/6`.
  defp count_between(rows, lo, hi) do
    {count, _years} =
      Enum.reduce((lo + 1)..hi//1, {0, %{}}, fn day, {count, years} ->
        {open?, years} = business?(rows, day, years)
        {if(open?, do: count + 1, else: count), years}
      end)

    count
  end

  defp walk(function, date, n, opts, step) do
    rule = if step > 0, do: "date.R18", else: "date.R19"

    with {:ok, rows} <- rows_for(function, opts),
         :ok <- check_count(function, n, rule),
         {:ok, day} <- check_date(function, date),
         :ok <- check_room(function, day, n, step, rule),
         {:ok, found} <- count_business(day, n, step, rows, %{}, out_of_range(function, rule)) do
      {:ok, IsoDate.iso(found)}
    end
  end

  defp check_count(_function, n, _rule) when is_integer(n) and n >= 0, do: :ok

  defp check_count(function, _n, rule) do
    message = "#{function}: n must be a whole number, 0 or more"
    {:error, Error.bad_argument(function, "n", rule, message)}
  end

  defp check_date(function, date) do
    case IsoDate.parse_day(date) do
      nil ->
        message = "#{function}: the date is not a real day"
        {:error, Error.new(:invalid_input, function, message, "date.R2")}

      day ->
        {:ok, day}
    end
  end

  # Each business day is at least one day away, so more days than are left can never be reached (DEC-261).
  defp check_room(function, day, n, step, rule) do
    room =
      if step > 0,
        do: IsoDate.day_in(9999, 12, 31) - day,
        else: day - IsoDate.day_in(1, 1, 1)

    if n <= room, do: :ok, else: {:error, out_of_range(function, rule)}
  end

  defp out_of_range(function, rule) do
    message = "#{function}: the result is outside 0001-01-01 to 9999-12-31"
    Error.new(:out_of_range, function, message, rule)
  end

  # Counts `left` business days from `day`, one calendar day at a time, forward for step 1 and back for -1.
  # `years` holds each year's holidays, read once when the walk first reaches that year (DEC-261).
  defp count_business(day, 0, _step, _rows, _years, _error), do: {:ok, day}

  defp count_business(day, left, step, rows, years, error) do
    cur = day + step

    if IsoDate.in_range?(cur) do
      {open?, years} = business?(rows, cur, years)
      count_business(cur, if(open?, do: left - 1, else: left), step, rows, years, error)
    else
      {:error, error}
    end
  end

  # Monday to Friday, and not a holiday of the scope. Returns the year cache with the answer.
  defp business?(rows, day, years) do
    if IsoDate.weekday(day) in [0, 6] do
      {false, years}
    else
      {holidays, years} = holidays_of(rows, IsoDate.from_day(day).year, years)
      {not MapSet.member?(holidays, IsoDate.iso(day)), years}
    end
  end

  defp holidays_of(rows, year, years) do
    case Map.fetch(years, year) do
      {:ok, holidays} ->
        {holidays, years}

      :error ->
        holidays =
          rows
          |> Enum.map(&date_of(&1, year))
          |> Enum.reject(&is_nil/1)
          |> MapSet.new()

        {holidays, Map.put(years, year, holidays)}
    end
  end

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

  defp holiday_in([uf, _rule, _from, _until, _answer, name] = row, year) do
    case date_of(row, year) do
      nil -> []
      date -> [%Holiday{date: date, name: name, scope: uf}]
    end
  end

  defp check_year(year) when is_integer(year) and year in 1..9999, do: :ok

  defp check_year(_year) do
    message = "date.getHolidays: year must be 1 to 9999"
    {:error, Error.bad_argument("date.getHolidays", "year", "date.R16", message)}
  end

  # National rows, plus the UF's. A UF with a row on hold is `unsupported` for every date (R7).
  defp rows_for(function, opts) do
    with {:ok, %{uf: uf}} <- Options.take(function, opts, uf: {:any, nil}),
         {:ok, scope} <- scope(function, uf) do
      rows = Enum.filter(Data.date_holidays(), fn [row_uf | _rest] -> row_uf in ["BR", scope] end)
      on_hold? = Enum.any?(rows, &(answer(&1) == "unsupported"))

      if on_hold?,
        do: {:error, on_hold_error(function, scope)},
        else: {:ok, Enum.filter(rows, &(answer(&1) == "holiday"))}
    end
  end

  defp on_hold_error(function, scope) do
    Error.new(
      :unsupported,
      function,
      "#{function}: the holidays of #{scope} are on hold",
      "date.R7"
    )
  end

  defp scope(_function, nil), do: {:ok, "BR"}
  defp scope(function, uf), do: Uf.of(function, uf)

  defp answer([_uf, _rule, _from, _until, answer, _name]), do: answer

  defp holiday_on?(rows, date) do
    case IsoDate.parse_day(date) do
      nil -> false
      day -> Enum.any?(rows, &(date_of(&1, year_of(date)) == IsoDate.iso(day)))
    end
  end

  defp year_of(date) do
    date
    |> String.slice(0, 4)
    |> String.to_integer()
  end

  # The date a row gives in a year, when its law is in force on that date (R5).
  defp date_of([_uf, rule, from, until, _answer, _name], year) do
    day = day_of_rule(rule, year)
    date = IsoDate.iso(day)
    if (from || date) <= date and date <= (until || date), do: date
  end

  # The day a row's rule gives in a year: `MM-DD`, `easter+n`, `easter-n` or the SC rule (R13, R14).
  defp day_of_rule("easter" <> offset, year), do: easter(year) + String.to_integer(offset)

  defp day_of_rule("date.R13", year) do
    day = IsoDate.day_in(year, 11, 25)
    weekday = IsoDate.weekday(day)
    if weekday in [0, 6], do: day, else: day + 7 - weekday
  end

  defp day_of_rule(<<mm::binary-size(2), "-", dd::binary-size(2)>>, year),
    do: IsoDate.day_in(year, String.to_integer(mm), String.to_integer(dd))

  # Easter Sunday of a year, as a day (date.R11: Meeus, Jones and Butcher).
  defp easter(year) do
    a = rem(year, 19)
    b = div(year, 100)
    c = rem(year, 100)
    h = epact(a, b)
    l = rem(32 + 2 * rem(b, 4) + 2 * div(c, 4) - h - rem(c, 4), 7)
    day_of_easter(year, h + l - 7 * div(a + 11 * h + 22 * l, 451) + 114)
  end

  # Day `n` of the year counts from March 1 to the 31st, then April (Meeus: month n/31, day n mod 31 + 1).
  defp day_of_easter(year, n), do: IsoDate.day_in(year, div(n, 31), rem(n, 31) + 1)

  defp epact(a, b), do: rem(19 * a + b - div(b, 4) - golden_shift(b) + 15, 30)

  defp golden_shift(b), do: div(b - div(b + 8, 25) + 1, 3)
end
