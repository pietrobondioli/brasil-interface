using System.Globalization;
using System.Text.RegularExpressions;

namespace BrasilInterface;

/// <summary>Calendar days as whole numbers: days since 1970-01-01, Gregorian, with no time or time zone.</summary>
internal static class IsoDate
{
    private static readonly int Epoch = new DateOnly(1970, 1, 1).DayNumber;
    private static readonly Regex Shape = new(@"\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z", RegexOptions.CultureInvariant);

    /// <summary>The day of a year, month and day known to exist.</summary>
    internal static long DayOf(long year, int month, int day) => new DateOnly((int)year, month, day).DayNumber - Epoch;

    /// <summary>The ISO date of a day in years 0001 to 9999.</summary>
    internal static string Of(long day) =>
        DateOnly.FromDayNumber((int)(day + Epoch)).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);

    /// <summary>Whether a day has an ISO date (C-SIG-10).</summary>
    internal static bool InRange(long day) =>
        day + Epoch >= DateOnly.MinValue.DayNumber && day + Epoch <= DateOnly.MaxValue.DayNumber;

    /// <summary>The day of a value, or null when it is not the ISO date of a real day (C-SIG-10).</summary>
    internal static long? ParseDay(string? value)
    {
        if (value is null || !Shape.IsMatch(value))
        {
            return null;
        }

        int year = int.Parse(value[..4], CultureInfo.InvariantCulture);
        int month = int.Parse(value[5..7], CultureInfo.InvariantCulture);
        int day = int.Parse(value[8..], CultureInfo.InvariantCulture);
        if (year < 1 || month < 1 || month > 12 || day < 1 || day > DateTime.DaysInMonth(year, month))
        {
            return null;
        }

        return DayOf(year, month, day);
    }

    /// <summary>0 for Sunday to 6 for Saturday.</summary>
    internal static int Weekday(long day) => (int)DateOnly.FromDayNumber((int)(day + Epoch)).DayOfWeek;
}
