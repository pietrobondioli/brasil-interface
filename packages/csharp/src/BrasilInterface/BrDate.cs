using System.Globalization;

namespace BrasilInterface;

/// <summary>One national or state holiday on a date. <see cref="Scope"/> is BR or a UF.</summary>
public sealed record Holiday(string Date, string Name, string Scope);

/// <summary>Brazilian holidays by rule, the calendar that gives them, and business days (date.R1 to R20).</summary>
public static class BrDate
{
    /// <summary>Options of <see cref="IsHoliday(string?, IsHolidayOptions?)"/>.</summary>
    public sealed record IsHolidayOptions
    {
        /// <summary>The UF whose holidays count too; null for the national holidays only.</summary>
        public string? Uf { get; init; }
    }

    /// <summary>Options of <see cref="GetHolidays(long, GetHolidaysOptions?)"/>.</summary>
    public sealed record GetHolidaysOptions
    {
        /// <summary>The UF whose holidays count too; null for the national holidays only.</summary>
        public string? Uf { get; init; }
    }

    /// <summary>Options of <see cref="IsBusinessDay(string?, IsBusinessDayOptions?)"/>.</summary>
    public sealed record IsBusinessDayOptions
    {
        /// <summary>The UF whose holidays count too; null for the national holidays only.</summary>
        public string? Uf { get; init; }
    }

    /// <summary>Options of <see cref="AddBusinessDays(string?, long, AddBusinessDaysOptions?)"/>.</summary>
    public sealed record AddBusinessDaysOptions
    {
        /// <summary>The UF whose holidays count too; null for the national holidays only.</summary>
        public string? Uf { get; init; }
    }

    /// <summary>Options of <see cref="SubBusinessDays(string?, long, SubBusinessDaysOptions?)"/>.</summary>
    public sealed record SubBusinessDaysOptions
    {
        /// <summary>The UF whose holidays count too; null for the national holidays only.</summary>
        public string? Uf { get; init; }
    }

    /// <summary>Options of <see cref="DifferenceInBusinessDays(string?, string?, DifferenceInBusinessDaysOptions?)"/>.</summary>
    public sealed record DifferenceInBusinessDaysOptions
    {
        /// <summary>The UF whose holidays count too; null for the national holidays only.</summary>
        public string? Uf { get; init; }
    }

    /// <summary>National rows and the UF's. A UF with a row on hold is unsupported for every date (R7).</summary>
    private static List<DateHolidaysRow> RowsFor(string function, string? uf)
    {
        string scope = uf is null ? "BR" : Uf.Of(function, uf);
        List<DateHolidaysRow> rows = Data.DateHolidays.Where(row => row.Uf == "BR" || row.Uf == scope).ToList();
        if (rows.Any(row => row.Answer == "unsupported"))
        {
            throw new BrasilInterfaceException(
                ErrorKind.Unsupported,
                function,
                "date.R7",
                $"{function}: the holidays of {scope} are on hold");
        }

        return rows.Where(row => row.Answer == "holiday").ToList();
    }

    /// <summary>Easter Sunday of a year, as a day (date.R11: Meeus, Jones and Butcher).</summary>
    private static long Easter(long year)
    {
        long a = year % 19;
        long b = year / 100;
        long c = year % 100;
        long g = (b - (b + 8) / 25 + 1) / 3;
        long h = (19 * a + b - b / 4 - g + 15) % 30;
        long l = (32 + 2 * (b % 4) + 2 * (c / 4) - h - c % 4) % 7;
        long m = (a + 11 * h + 22 * l) / 451;
        long n = h + l - 7 * m + 114;
        return IsoDate.DayOf(year, (int)(n / 31), (int)(n % 31) + 1);
    }

    /// <summary>The day a row's rule gives in a year: MM-DD, easter+n, easter-n or date.R13.</summary>
    private static long DayOfRule(string rule, long year)
    {
        if (rule.StartsWith("easter", StringComparison.Ordinal))
        {
            return Easter(year) + long.Parse(rule["easter".Length..], CultureInfo.InvariantCulture);
        }

        if (rule == "date.R13")
        {
            // SC, 25 November: a weekday moves to the next Sunday.
            long day = IsoDate.DayOf(year, 11, 25);
            int w = IsoDate.Weekday(day);
            return w is 0 or 6 ? day : day + 7 - w;
        }

        return IsoDate.DayOf(year, int.Parse(rule[..2], CultureInfo.InvariantCulture), int.Parse(rule[3..], CultureInfo.InvariantCulture));
    }

    /// <summary>The day a row gives in a year, or null when its law is not in force on that day (R5).</summary>
    private static long? DayOfRow(DateHolidaysRow row, long year)
    {
        long day = DayOfRule(row.Rule, year);
        string date = IsoDate.Of(day);
        string from = row.ValidFrom ?? date;
        string until = row.ValidUntil ?? date;
        return string.CompareOrdinal(from, date) <= 0 && string.CompareOrdinal(date, until) <= 0 ? day : null;
    }

    /// <summary>The date a row gives in a year, or null when its law is not in force on that date (R5).</summary>
    internal static string? DateOf(DateHolidaysRow row, long year) =>
        DayOfRow(row, year) is { } day ? IsoDate.Of(day) : null;

    /// <summary>True when the date is a holiday in the national calendar, with the default options.</summary>
    public static bool IsHoliday(string? date) => IsHoliday(date, new IsHolidayOptions());

    /// <summary>The holidays of a year, national ones only, with the default options.</summary>
    public static IReadOnlyList<Holiday> GetHolidays(long year) => GetHolidays(year, new GetHolidaysOptions());

    /// <summary>True when the date is a holiday under the options: national, or the UF's too.</summary>
    public static bool IsHoliday(string? date, IsHolidayOptions? options)
    {
        Options.Require(options, "date.isHoliday");
        List<DateHolidaysRow> rows = RowsFor("date.isHoliday", options.Uf);
        if (IsoDate.ParseDay(date) is not { } day)
        {
            return false;
        }

        string iso = IsoDate.Of(day);
        long year = int.Parse(iso[..4], CultureInfo.InvariantCulture);
        return rows.Any(row => DateOf(row, year) == iso);
    }

    /// <summary>The holidays of a year, by date, under the options.</summary>
    public static IReadOnlyList<Holiday> GetHolidays(long year, GetHolidaysOptions? options)
    {
        const string fn = "date.getHolidays";
        Options.Require(options, fn);
        List<DateHolidaysRow> rows = RowsFor(fn, options.Uf);
        if (year < 1 || year > 9999)
        {
            throw BrasilInterfaceException.BadArgument(fn, "year", "date.R16", "year must be 1 to 9999");
        }

        var found = new List<Holiday>();
        foreach (DateHolidaysRow row in rows)
        {
            if (DateOf(row, year) is { } date)
            {
                found.Add(new Holiday(date, row.Name!, row.Uf)); // holiday rows always have a name
            }
        }

        return found
            .OrderBy(h => h.Date, StringComparer.Ordinal)
            .ThenBy(h => h.Scope, StringComparer.Ordinal)
            .ThenBy(h => h.Name, StringComparer.Ordinal)
            .ToList();
    }

    /// <summary>True when the date is a business day in the national calendar, with the default options.</summary>
    public static bool IsBusinessDay(string? date) => IsBusinessDay(date, new IsBusinessDayOptions());

    /// <summary>
    /// True when the date is a business day under the options: Monday to Friday and not a holiday of the scope
    /// (date.R17). A date that is not real is false (DEC-260).
    /// </summary>
    public static bool IsBusinessDay(string? date, IsBusinessDayOptions? options)
    {
        Options.Require(options, "date.isBusinessDay");
        var days = new BusinessDays(RowsFor("date.isBusinessDay", options.Uf));
        return IsoDate.ParseDay(date) is { } day && days.IsBusiness(day);
    }

    /// <summary>The n-th business day after a date, with the default options. Zero gives the date unchanged.</summary>
    public static string AddBusinessDays(string? date, long n) => AddBusinessDays(date, n, new AddBusinessDaysOptions());

    /// <summary>The n-th business day after a date under the options (date.R18).</summary>
    public static string AddBusinessDays(string? date, long n, AddBusinessDaysOptions? options)
    {
        Options.Require(options, "date.addBusinessDays");
        return Walk("date.addBusinessDays", "date.R18", date, n, options.Uf, 1);
    }

    /// <summary>The n-th business day before a date, with the default options. Zero gives the date unchanged.</summary>
    public static string SubBusinessDays(string? date, long n) => SubBusinessDays(date, n, new SubBusinessDaysOptions());

    /// <summary>The n-th business day before a date under the options (date.R19).</summary>
    public static string SubBusinessDays(string? date, long n, SubBusinessDaysOptions? options)
    {
        Options.Require(options, "date.subBusinessDays");
        return Walk("date.subBusinessDays", "date.R19", date, n, options.Uf, -1);
    }

    /// <summary>The business days after the start date up to and including the end date, with the default options.</summary>
    public static long DifferenceInBusinessDays(string? startDate, string? endDate) =>
        DifferenceInBusinessDays(startDate, endDate, new DifferenceInBusinessDaysOptions());

    /// <summary>
    /// The business days after the start date up to and including the end date (date.R20). The count is negative
    /// when the end date comes first.
    /// </summary>
    public static long DifferenceInBusinessDays(string? startDate, string? endDate, DifferenceInBusinessDaysOptions? options)
    {
        const string fn = "date.differenceInBusinessDays";
        Options.Require(options, fn);
        var days = new BusinessDays(RowsFor(fn, options.Uf));
        long start = IsoDate.ParseDay(startDate) ?? throw InvalidDate(fn);
        long end = IsoDate.ParseDay(endDate) ?? throw InvalidDate(fn);
        long count = 0;
        for (long day = Math.Min(start, end) + 1; day <= Math.Max(start, end); day++)
        {
            if (days.IsBusiness(day))
            {
                count++;
            }
        }

        return start <= end ? count : -count;
    }

    /// <summary>
    /// Steps n business days from a date: forward for step 1, back for step -1. The UF, then n, then the date are
    /// checked (C-SIG-12). The walk stops at the first day outside the calendar, which is out of range.
    /// </summary>
    private static string Walk(string function, string rule, string? date, long n, string? uf, int step)
    {
        var days = new BusinessDays(RowsFor(function, uf));
        if (n < 0)
        {
            throw BrasilInterfaceException.BadArgument(function, "n", rule, $"{function}: n must be a whole number, 0 or more");
        }

        long cur = IsoDate.ParseDay(date) ?? throw InvalidDate(function);
        long left = n;
        while (left > 0)
        {
            cur += step;
            if (!IsoDate.InRange(cur))
            {
                throw new BrasilInterfaceException(
                    ErrorKind.OutOfRange,
                    function,
                    rule,
                    $"{function}: the result is outside 0001-01-01 to 9999-12-31");
            }

            if (days.IsBusiness(cur))
            {
                left--;
            }
        }

        return IsoDate.Of(cur);
    }

    private static BrasilInterfaceException InvalidDate(string function) =>
        new(ErrorKind.InvalidInput, function, "date.R2", $"{function}: the date is not a real day");

    /// <summary>
    /// The business days of one scope (date.R17). Each year's holidays are read once per call, when the walk first
    /// reaches that year (DEC-261).
    /// </summary>
    private sealed class BusinessDays
    {
        private readonly List<DateHolidaysRow> _rows;
        private readonly Dictionary<long, HashSet<long>> _years = new();

        public BusinessDays(List<DateHolidaysRow> rows) => _rows = rows;

        /// <summary>Monday to Friday, and not a holiday of the scope.</summary>
        public bool IsBusiness(long day)
        {
            if (IsoDate.Weekday(day) is 0 or 6)
            {
                return false;
            }

            long year = int.Parse(IsoDate.Of(day)[..4], CultureInfo.InvariantCulture);
            if (!_years.TryGetValue(year, out HashSet<long>? holidays))
            {
                holidays = _rows.Select(row => DayOfRow(row, year)).OfType<long>().ToHashSet();
                _years[year] = holidays;
            }

            return !holidays.Contains(day);
        }
    }

    private static readonly string[] Months = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];

    /// <summary>The date in words, in lower case: 2024-03-02 is "dois de março de dois mil e vinte e quatro" (date.R22).</summary>
    public static string ConvertToWords(string? value)
    {
        const string fn = "date.convertToWords";
        if (value is null || IsoDate.ParseDay(value) is null)
        {
            throw new BrasilInterfaceException(ErrorKind.InvalidInput, fn, "date.R21", $"{fn}: value is not an ISO date");
        }
        var day = int.Parse(value[8..], CultureInfo.InvariantCulture) == 1
            ? "primeiro"
            : Number.ConvertToWords(value[8..]);
        var month = Months[int.Parse(value[5..7], CultureInfo.InvariantCulture) - 1];
        return $"{day} de {month} de {Number.ConvertToWords(value[..4])}";
    }
}
