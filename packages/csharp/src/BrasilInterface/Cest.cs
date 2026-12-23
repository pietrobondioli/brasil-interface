using System.Text;

namespace BrasilInterface;

/// <summary>One item in force of a CEST code (cest.R6): annex, item, NCM entries as printed, description.</summary>
public sealed record CestItem(string Annex, string Item, IReadOnlyList<string> Ncm, string Description);

/// <summary>Result of <see cref="Cest.Get"/>: the code, its segment name and its items in force (cest.R6).</summary>
public sealed record CestInfo(string Cest, string Segment, IReadOnlyList<CestItem> Items);

/// <summary>CEST codes: seven digits, shown as SS.III.SS (cest.R1 to R3), with the items in force of the table.</summary>
public static class Cest
{
    private static readonly Shape ShapeOf = new(". ", false, Digits.Decimal, [7], "cest.R1");

    /// <summary>One row of the table: the code as printed, annex, item, one NCM entry (or empty) and description.</summary>
    private sealed record Row(string Cest, string Annex, string Item, string Ncm, string Description);

    private static readonly Lazy<IReadOnlyList<Row>> Rows = new(() =>
        CestCestData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => new Row(cells[0], cells[1], cells[2], cells[3], cells[4]))
            .ToList());

    private static readonly Lazy<IReadOnlyList<(string Code, string Name)>> Segments = new(() =>
        CestSegmentsData.Rows
            .Split('\n', StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('|'))
            .Select(cells => (Code: cells[0], Name: cells[1]))
            .ToList());

    /// <summary>True when the value is an item in force in the table of 22/12/2026 (cest.R5). Never throws.</summary>
    public static bool IsValid(string? value) => Get(value) is not null;

    /// <summary>The record of a code, or null when it is not an item in force (cest.R4, R5, C-NULL-1). Never throws.</summary>
    public static CestInfo? Get(string? value)
    {
        if (Normalise.Canonical(value, ShapeOf) is not { } s)
        {
            return null;
        }

        string printed = Digits.Mask("dd.ddd.dd", s);
        string? segment = Segments.Value.FirstOrDefault(x => x.Code == s[..2]).Name;
        if (segment is null)
        {
            return null;
        }

        // The rows of an item are adjacent in the table: one group per annex and item, NCM entries in order.
        IReadOnlyList<CestItem> items = Rows.Value
            .Where(row => row.Cest == printed)
            .GroupBy(row => (row.Annex, row.Item))
            .Select(group => new CestItem(
                group.Key.Annex,
                group.Key.Item,
                group.Where(row => row.Ncm.Length > 0).Select(row => row.Ncm).ToList(),
                group.First().Description))
            .ToList();
        return items.Count == 0 ? null : new CestInfo(s, segment, items);
    }

    /// <summary>The code as SS.III.SS (cest.R7). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Format(string? value) => Digits.Mask("dd.ddd.dd", Require("cest.format", value));

    /// <summary>The 7-digit canonical form (cest.R8). Raises invalid_input for a value of the wrong shape.</summary>
    public static string Parse(string? value) => Require("cest.parse", value);

    private static string Require(string function, string? value) =>
        Normalise.Canonical(value, ShapeOf) ?? throw new BrasilInterfaceException(ErrorKind.InvalidInput, function, RuleOf(value), $"{function}: value has the wrong shape");

    /// <summary>The rule a wrong value breaks: a symbol gives R3, a letter, a wrong length or a missing value gives R1.</summary>
    private static string RuleOf(string? value) =>
        Normalise.Bounded(value) is { } t
        && t.EnumerateRunes().Any(r => r.Value is not ('.' or ' ') && !Rune.IsLetter(r) && !Rune.IsNumber(r))
            ? "cest.R3"
            : "cest.R1";
}
