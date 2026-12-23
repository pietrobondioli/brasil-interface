# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrDate do
  @moduledoc """
  Brazilian national and state holidays (date.R1 to date.R14). Dates are ISO strings (C-SIG-10).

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
