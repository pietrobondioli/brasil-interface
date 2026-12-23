using System.Globalization;

namespace BrasilInterface;

/// <summary>One national or state holiday on a date. <see cref="Scope"/> is BR or a UF.</summary>
public sealed record Holiday(string Date, string Name, string Scope);

/// <summary>Brazilian holidays by rule, and the calendar that gives them (date.R1 to R14).</summary>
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

    /// <summary>The date a row gives in a year, or null when its law is not in force on that date (R5).</summary>
    internal static string? DateOf(DateHolidaysRow row, long year)
    {
        string date = IsoDate.Of(DayOfRule(row.Rule, year));
        string from = row.ValidFrom ?? date;
        string until = row.ValidUntil ?? date;
        return string.CompareOrdinal(from, date) <= 0 && string.CompareOrdinal(date, until) <= 0 ? date : null;
    }

    /// <summary>True when the date is a holiday in the national calendar, with the default options.</summary>
    public static bool IsHoliday(string? date) => IsHoliday(date, new IsHolidayOptions());

    /// <summary>The holidays of a year, national ones only, with the default options.</summary>
    public static IReadOnlyList<Holiday> GetHolidays(long year) => GetHolidays(year, new GetHolidaysOptions());

    /// <summary>True when the date is a holiday under the options: national, or the UF's too.</summary>
    public static bool IsHoliday(string? date, IsHolidayOptions? options)
    {
        options ??= new IsHolidayOptions();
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
        options ??= new GetHolidaysOptions();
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
