using System.Globalization;
using System.Text.RegularExpressions;

namespace BrasilInterface.Apis;

/// <summary>Calendar days as day numbers (DateOnly.DayNumber), with no time or time zone.</summary>
internal static class IsoDate
{
    private static readonly Regex Shape = new(@"\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z", RegexOptions.CultureInvariant);

    /// <summary>The day of an ISO date known to exist, or null (C-SIG-10).</summary>
    internal static int? ParseDay(string? value) =>
        value is not null
            && Shape.IsMatch(value)
            && DateOnly.TryParseExact(value, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out DateOnly day)
                ? day.DayNumber
                : null;

    /// <summary>The dd/MM/yyyy form the BCB reads (R4).</summary>
    internal static string Brazilian(int day) => DateOnly.FromDayNumber(day).ToString("dd/MM/yyyy", CultureInfo.InvariantCulture);

    /// <summary>The same day ten years later; 29 February gives 1 March. Past year 9999 it is far away.</summary>
    internal static int TenYearsLater(int day)
    {
        DateOnly date = DateOnly.FromDayNumber(day);
        if (date.Year + 10 > 9999)
        {
            return int.MaxValue;
        }

        return date is { Month: 2, Day: 29 } ? new DateOnly(date.Year + 10, 3, 1).DayNumber : date.AddYears(10).DayNumber;
    }
}
